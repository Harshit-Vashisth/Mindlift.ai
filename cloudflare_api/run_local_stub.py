# -*- coding: utf-8 -*-
"""
run_local_stub.py — run the MindLift backend locally with NO GPU / NO model.

Use this to test the token quota + CBT 12-session logic on your own machine
without loading Qwen-7B. It swaps the heavy pipeline for a stub that returns a
canned reply, but every other code path (token deduction, 402 when empty, CBT
phase routing, /api/tokens) is the REAL code from mindlift_colab.py.

Usage (PowerShell, from repo root):
    pip install fastapi "uvicorn[standard]" pydantic
    python cloudflare_api/run_local_stub.py

Then point the frontend at  http://127.0.0.1:8000  (any value in the token box;
auth is left open in stub mode). Open frontend/index.html in your browser.
"""
import os
import sys
from datetime import datetime

# Open auth + tiny balance so you can SEE the "out of tokens" block quickly.
os.environ.setdefault("MINDLIFT_API_TOKEN", "")      # "" = auth gate disabled
os.environ.setdefault("MINDLIFT_DAILY_TOKENS", "5")  # run out after 5 messages

# Make the import work whether launched as `python cloudflare_api/run_local_stub.py`
# or `python -m cloudflare_api.run_local_stub` from the repo root.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mindlift_colab as m


class _StubPipe:
    """Fake pipeline: real CBT routing, canned reply (no model load)."""
    def process(self, msg, history=None, session_number=1):
        cbt = m.cbt_context(session_number, history)
        reply = (
            f"[stub reply] I hear you. (CBT session {cbt['session_number']}/12 — "
            f"phase: {cbt['phase']}; today's focus: {cbt['goal']})"
        )
        if cbt.get("phq8_nudge"):
            reply += f" By the way, {cbt['phq8_nudge']}"
        return {
            "reply": reply,
            "depression_score": {"phq8_score": 7, "severity": "Mild"},
            "is_positive": True,
            "positivity": {"is_positive": True, "positivity_score": 0.5},
            "empathy": {"is_empathetic": True, "rewrites": 0},
            "cbt": {"session_number": cbt["session_number"], "theme": cbt["theme"],
                    "phase": cbt["phase"]},
            "raw_main_message": reply,
            "timestamp": datetime.now().isoformat(),
        }


# Swap the real (GPU) pipeline loader for the stub.
m.get_pipe = lambda: _StubPipe()

if __name__ == "__main__":
    import uvicorn
    print("\n[STUB] MindLift LOCAL STUB on http://127.0.0.1:8000")
    print("   Point the frontend Backend URL at it. Token box: anything.")
    print("   Daily tokens =", os.environ["MINDLIFT_DAILY_TOKENS"],
          "(send that many messages to hit the 402 block).\n")
    uvicorn.run(m.app, host="127.0.0.1", port=8000, log_level="info")
