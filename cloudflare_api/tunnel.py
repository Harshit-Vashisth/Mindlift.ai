# -*- coding: utf-8 -*-
"""
tunnel.py — shared, cross-platform Cloudflare Tunnel helper for the MindLift
pipeline servers (main model, empathy model, orchestrator).

A single `CloudflareTunnel` instance:
  * locates or downloads the right `cloudflared` binary (linux/windows/mac),
  * starts a quick tunnel to a local port,
  * extracts the public https://*.trycloudflare.com URL,
  * keeps draining cloudflared's output so the process never blocks,
  * tears the tunnel down on shutdown.
"""

import os
import re
import platform
import threading
import subprocess
from typing import Optional, Tuple

# Match the real quick-tunnel host (random subdomain), but NOT api.trycloudflare.com
# which appears in cloudflared's INF/error log lines.
_URL_RE = re.compile(r'https://(?!api\.)[a-zA-Z0-9-]+\.trycloudflare\.com')


class CloudflareTunnel:
    def __init__(self, port: int):
        self.port = port
        self.process: Optional[subprocess.Popen] = None
        self.public_url: Optional[str] = None
        self.cloudflared_path: Optional[str] = None

    # ------------------------------------------------------------------ binary
    def _binary_url(self) -> Tuple[str, str]:
        system = platform.system().lower()
        machine = platform.machine().lower()
        base = ("https://github.com/cloudflare/cloudflared/releases/latest/"
                "download/")
        if system == "windows":
            return base + "cloudflared-windows-amd64.exe", "cloudflared.exe"
        if system == "darwin":
            return base + "cloudflared-darwin-amd64.tgz", "cloudflared.tgz"
        arch = "arm64" if ("aarch64" in machine or "arm64" in machine) else "amd64"
        return base + f"cloudflared-linux-{arch}", "cloudflared"

    def install_cloudflared(self) -> bool:
        print("\n📥 Locating cloudflared...")
        # Already on PATH?
        try:
            r = subprocess.run(["cloudflared", "--version"],
                               capture_output=True, timeout=5)
            if r.returncode == 0:
                print("✅ cloudflared already installed")
                self.cloudflared_path = "cloudflared"
                return True
        except Exception:
            pass

        url, out_name = self._binary_url()
        out_path = os.path.abspath(out_name)
        try:
            print(f"   Downloading {url}")
            try:
                import urllib.request
                urllib.request.urlretrieve(url, out_path)
            except Exception:
                # Fall back to wget/curl if urllib is blocked.
                if subprocess.run(["which", "wget"],
                                  capture_output=True).returncode == 0:
                    subprocess.run(["wget", "-q", url, "-O", out_path], check=True)
                else:
                    subprocess.run(["curl", "-L", url, "-o", out_path], check=True)

            if out_path.endswith(".tgz"):
                subprocess.run(["tar", "-xzf", out_path], check=True)
                out_path = os.path.abspath("cloudflared")
            if platform.system().lower() != "windows":
                subprocess.run(["chmod", "+x", out_path], check=True)

            self.cloudflared_path = out_path
            print("✅ cloudflared installed")
            return True
        except Exception as e:
            print(f"❌ Failed to install cloudflared: {e}")
            return False

    # ------------------------------------------------------------------ tunnel
    def start_tunnel(self, wait_seconds: int = 30) -> Optional[str]:
        if not self.cloudflared_path and not self.install_cloudflared():
            return None

        print(f"\n🌐 Starting Cloudflare Tunnel on port {self.port}...")
        cmd = [self.cloudflared_path, "tunnel", "--url",
               f"http://localhost:{self.port}"]
        try:
            self.process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1,
            )
        except Exception as e:
            print(f"❌ Failed to start tunnel: {e}")
            return None

        url_found = threading.Event()

        def read_output():
            # Read until the process exits. Print until the URL is found, then
            # keep draining (discarding) so the pipe buffer never fills up and
            # blocks cloudflared.
            while self.process.poll() is None:
                line = self.process.stdout.readline()
                if not line:
                    continue
                if not self.public_url:
                    line = line.strip()
                    print(f"   {line}")
                    m = _URL_RE.search(line)
                    if m:
                        self.public_url = m.group(0)
                        url_found.set()

        threading.Thread(target=read_output, daemon=True).start()
        url_found.wait(timeout=wait_seconds)

        if self.public_url:
            print(f"\n✅ Cloudflare Tunnel ready: {self.public_url}")
        else:
            print("\n⚠️  Tunnel URL not detected yet — check the logs above.")
        return self.public_url

    def stop_tunnel(self):
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except Exception:
                try:
                    self.process.kill()
                except Exception:
                    pass
