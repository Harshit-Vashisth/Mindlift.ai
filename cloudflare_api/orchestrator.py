# -*- coding: utf-8 -*-
"""
orchestrator.py — MindLift pipeline glue (the endpoint the frontend calls).

Implements the full requested workflow in one public endpoint:

    user message
      -> MAIN model  /chat       -> {message, depression_score, is_positive}
      -> EMPATHY model /empathize -> rewrite `message` until empathic
      -> return the empathic message (+ depression score) to the frontend

The orchestrator opens its OWN Cloudflare tunnel; that is the single URL the
app/frontend talks to. It reaches the two model servers over plain HTTP — by
default on localhost (all three processes live on the same GPU server), but you
can point it at the models' public tunnel URLs instead.

Run on the remote GPU server (after the two model servers are up):
    python orchestrator.py

Env overrides:
    MAIN_MODEL_URL      base URL of the main model server   (default http://localhost:8000)
    EMPATHY_MODEL_URL   base URL of the empathy model server(default http://localhost:8001)
    ORCH_PORT           orchestrator port (default 8080)
    REQUEST_TIMEOUT     per-call timeout seconds (default 180 — generation is slow)
    ENABLE_TUNNEL       "true"/"false" — open a Cloudflare tunnel (default true)
"""

import os
import sys
import threading
from typing import Dict, List, Optional
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import time
from collections import defaultdict, deque

import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn

from tunnel import CloudflareTunnel

# ============================================================================
# CONFIG
# ============================================================================

MAIN_MODEL_URL = os.getenv("MAIN_MODEL_URL", "http://localhost:8000").rstrip("/")
EMPATHY_MODEL_URL = os.getenv("EMPATHY_MODEL_URL", "http://localhost:8001").rstrip("/")
PORT = int(os.getenv("ORCH_PORT", "8080"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "180"))
ENABLE_TUNNEL = os.getenv("ENABLE_TUNNEL", "true").lower() == "true"
# Security
API_TOKEN = os.getenv("MINDLIFT_API_TOKEN", "")            # bearer token; empty = open
RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "30"))   # per IP; 0 disables
ALLOWED_ORIGINS = [o.strip() for o in
                   os.getenv("MINDLIFT_ALLOWED_ORIGINS", "*").split(",") if o.strip()]

# ============================================================================
# PIPELINE
# ============================================================================

def call_main(user_message: str,
              history: Optional[List[Dict[str, str]]]) -> Dict:
    r = requests.post(
        f"{MAIN_MODEL_URL}/chat",
        json={"user_message": user_message, "history": history},
        timeout=REQUEST_TIMEOUT)
    r.raise_for_status()
    body = r.json()
    if not body.get("success"):
        raise RuntimeError(f"Main model error: {body}")
    return body["data"]


def call_empathy(text: str, depression_score: Optional[Dict]) -> Dict:
    r = requests.post(
        f"{EMPATHY_MODEL_URL}/empathize",
        json={"text": text, "depression_score": depression_score},
        timeout=REQUEST_TIMEOUT)
    r.raise_for_status()
    body = r.json()
    if not body.get("success"):
        raise RuntimeError(f"Empathy model error: {body}")
    return body["data"]


def run_pipeline(user_message: str,
                 history: Optional[List[Dict[str, str]]] = None) -> Dict:
    # Stage 1 — main model: reply + depression score + positivity
    main_out = call_main(user_message, history)
    raw_message = main_out["message"]
    depression_score = main_out.get("depression_score")

    # Stage 2 — empathy model: rewrite until empathic
    empathy_out = call_empathy(raw_message, depression_score)
    final_reply = empathy_out["rewritten"]

    return {
        "reply": final_reply,                       # <- send this to the frontend
        "depression_score": depression_score,
        "is_positive": main_out.get("is_positive"),
        "empathy": {
            "is_empathetic": empathy_out["is_empathetic"],
            "rewrites": empathy_out["rewrites"],
        },
        "raw_main_message": raw_message,            # pre-empathy, for debugging
        "positivity": main_out.get("positivity"),
        "timestamp": datetime.now().isoformat(),
    }

# ============================================================================
# FASTAPI
# ============================================================================

app = FastAPI(title="MindLift Orchestrator API", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"])

# --- security gate: per-IP rate limit + bearer-token auth on EVERY request ---
_hits = defaultdict(deque)
_hits_lock = threading.Lock()


def _client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")        # Cloudflare sets this
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.middleware("http")
async def security_gate(request: Request, call_next):
    # Let CORS preflight through untouched.
    if request.method == "OPTIONS":
        return await call_next(request)

    cors = {"Access-Control-Allow-Origin": ALLOWED_ORIGINS[0] if ALLOWED_ORIGINS else "*"}

    # Per-IP rate limit (sliding 60s window).
    if RATE_LIMIT_PER_MIN > 0:
        now = time.time()
        ip = _client_ip(request)
        with _hits_lock:
            dq = _hits[ip]
            while dq and now - dq[0] > 60:
                dq.popleft()
            if len(dq) >= RATE_LIMIT_PER_MIN:
                return JSONResponse(status_code=429, headers=cors,
                                    content={"detail": "Rate limit exceeded"})
            dq.append(now)

    # Bearer-token auth on everything (incl. /docs, /health) when a token is set.
    if API_TOKEN and request.headers.get("authorization") != f"Bearer {API_TOKEN}":
        return JSONResponse(status_code=401, headers=cors,
                            content={"detail": "Missing or invalid API token"})

    return await call_next(request)


class ChatRequest(BaseModel):
    user_message: str
    history: Optional[List[Dict[str, str]]] = None


@app.get("/")
async def root():
    return {
        "service": "MindLift Orchestrator",
        "flow": "user -> main model -> empathy model -> frontend",
        "main_model_url": MAIN_MODEL_URL,
        "empathy_model_url": EMPATHY_MODEL_URL,
        "endpoints": {"chat": "POST /chat", "health": "GET /api/health",
                      "docs": "GET /docs"},
        "cloudflare_url": getattr(app.state, "cloudflare_url", None),
    }


@app.get("/api/health")
async def health():
    def probe(url: str) -> Dict:
        try:
            r = requests.get(f"{url}/api/health", timeout=10)
            return r.json()
        except Exception as e:
            return {"status": "unreachable", "error": str(e)}

    main_h = probe(MAIN_MODEL_URL)
    emp_h = probe(EMPATHY_MODEL_URL)
    ok = main_h.get("status") in ("ready", "healthy") and \
        emp_h.get("status") in ("ready", "healthy")
    return {
        "status": "healthy" if ok else "degraded",
        "main_model": main_h,
        "empathy_model": emp_h,
        "cloudflare_url": getattr(app.state, "cloudflare_url", None),
    }


@app.post("/chat")
async def chat(req: ChatRequest):
    try:
        return {"success": True,
                "data": run_pipeline(req.user_message, req.history)}
    except requests.HTTPError as e:
        raise HTTPException(status_code=502,
                            detail=f"Downstream model error: {e}")
    except requests.RequestException as e:
        raise HTTPException(
            status_code=503,
            detail=f"A model server is unreachable: {e}. "
                   f"Check MAIN_MODEL_URL / EMPATHY_MODEL_URL.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# ENTRYPOINT
# ============================================================================

def main():
    print("\n" + "=" * 70)
    print("🚀 MindLift Orchestrator")
    print("=" * 70)
    print(f"🔗 Main model   : {MAIN_MODEL_URL}")
    print(f"🔗 Empathy model: {EMPATHY_MODEL_URL}")
    print(f"🔌 Port         : {PORT}")
    print(f"🌐 Tunnel       : {'on' if ENABLE_TUNNEL else 'off'}")
    print(f"🔐 Auth token   : {'ON (Bearer required on ALL routes)' if API_TOKEN else 'OFF (open endpoint)'}")
    print(f"🚦 Rate limit   : {str(RATE_LIMIT_PER_MIN) + '/min per IP' if RATE_LIMIT_PER_MIN else 'off'}")
    print(f"🌍 CORS origins : {','.join(ALLOWED_ORIGINS)}")

    tunnel = None
    if ENABLE_TUNNEL:
        tunnel = CloudflareTunnel(PORT)
        public_url = tunnel.start_tunnel()
        if public_url:
            app.state.cloudflare_url = public_url
            print(f"\n{'='*70}")
            print(f"🌐 FRONTEND URL : {public_url}")
            print(f"💬 Chat         : POST {public_url}/chat")
            print(f"📚 Docs         : {public_url}/docs")
            print(f"{'='*70}\n")

    try:
        uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    finally:
        if tunnel:
            tunnel.stop_tunnel()


if __name__ == "__main__":
    main()
