# -*- coding: utf-8 -*-
"""
test_client.py — exercise the MindLift Cloudflare pipeline end-to-end.

Examples:
    # Health-check all three servers (localhost defaults):
    python test_client.py --health

    # One-shot message through the orchestrator:
    python test_client.py --url https://xxxx.trycloudflare.com \
        --message "I feel hopeless and I've lost interest in everything."

    # Interactive multi-turn chat (keeps history for you):
    python test_client.py --url https://xxxx.trycloudflare.com --chat

Defaults to http://localhost:8080 (the orchestrator) when --url is omitted.
"""

import argparse
import json
import os
import sys

import requests

DEFAULT_ORCH = "http://localhost:8080"
DEFAULT_MAIN = "http://localhost:8000"
DEFAULT_EMPATHY = "http://localhost:8001"


def health(orch, main, empathy, token=None):
    for name, url in [("orchestrator", orch), ("main", main), ("empathy", empathy)]:
        # only the orchestrator is token-gated; models are localhost-only
        hdrs = _headers(token) if name == "orchestrator" else {}
        try:
            r = requests.get(f"{url}/api/health", headers=hdrs, timeout=10)
            print(f"✅ {name:12} {url} -> {json.dumps(r.json())}")
        except Exception as e:
            print(f"❌ {name:12} {url} -> {e}")


def _headers(token):
    return {"Authorization": f"Bearer {token}"} if token else {}


def one_shot(url, message, history, timeout, token=None):
    r = requests.post(f"{url}/chat",
                      json={"user_message": message, "history": history},
                      headers=_headers(token), timeout=timeout)
    r.raise_for_status()
    return r.json()


def pretty(data):
    d = data.get("data", data)
    print("\n" + "=" * 60)
    print(f"🗨️  reply        : {d.get('reply')}")
    print(f"📊 depression    : {json.dumps(d.get('depression_score'))}")
    print(f"🙂 is_positive   : {d.get('is_positive')}  ({json.dumps(d.get('positivity'))})")
    print(f"❤️  empathy       : {json.dumps(d.get('empathy'))}")
    print(f"🛠️  raw (pre-emp) : {d.get('raw_main_message')}")
    print("=" * 60 + "\n")


def interactive(url, timeout, token=None):
    print("Interactive MindLift chat. Type 'exit' to quit.\n")
    history = []
    while True:
        try:
            msg = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if msg.lower() in ("exit", "quit"):
            break
        if not msg:
            continue
        try:
            resp = one_shot(url, msg, history, timeout, token)
        except Exception as e:
            print(f"⚠️  Error: {e}\n")
            continue
        d = resp.get("data", {})
        reply = d.get("reply", "")
        print(f"\nMindLift: {reply}")
        sev = (d.get("depression_score") or {}).get("severity")
        print(f"  [severity={sev}  positive={d.get('is_positive')}  "
              f"rewrites={(d.get('empathy') or {}).get('rewrites')}]\n")
        history.append({"role": "user", "content": msg})
        history.append({"role": "assistant", "content": reply})


def main():
    ap = argparse.ArgumentParser(description="MindLift pipeline test client")
    ap.add_argument("--url", default=DEFAULT_ORCH,
                    help="orchestrator base URL (default localhost:8080)")
    ap.add_argument("--main", default=DEFAULT_MAIN, help="main model URL (for --health)")
    ap.add_argument("--empathy", default=DEFAULT_EMPATHY, help="empathy URL (for --health)")
    ap.add_argument("--message", help="single message to send")
    ap.add_argument("--chat", action="store_true", help="interactive multi-turn chat")
    ap.add_argument("--health", action="store_true", help="health-check all servers")
    ap.add_argument("--token", default=os.getenv("MINDLIFT_API_TOKEN", ""),
                    help="bearer token (or set MINDLIFT_API_TOKEN)")
    ap.add_argument("--timeout", type=int, default=180)
    args = ap.parse_args()

    if args.health:
        health(args.url, args.main, args.empathy, args.token)
        return
    if args.chat:
        interactive(args.url, args.timeout, args.token)
        return
    if args.message:
        pretty(one_shot(args.url, args.message, [], args.timeout, args.token))
        return
    ap.print_help()
    sys.exit(1)


if __name__ == "__main__":
    main()
