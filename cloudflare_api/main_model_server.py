# -*- coding: utf-8 -*-
"""
main_model_server.py — MindLift MAIN model (pipeline stage 1).

Serves the fine-tuned MindLift depression counselor (Qwen2.5-7B + LoRA produced
by mindlift_train.py). For a user message `POST /chat` returns the three things
the pipeline needs:

  1. message          — the counselor reply (the "msg")
  2. depression_score — {phq8_score, severity} parsed from the model
  3. is_positive      — whether the reply is positively framed ("msg positive")

The orchestrator forwards `message` (+ depression_score) to the empathy model.

Run on the remote GPU server:
    python main_model_server.py

Env overrides:
    MINDLIFT_MODEL_DIR   path to the fine-tuned model / LoRA adapter
    MINDLIFT_BASE_MODEL  base model name (default Qwen/Qwen2.5-7B-Instruct)
    MAIN_PORT            server port (default 8000)
    ENABLE_TUNNEL        "true"/"false" — open a Cloudflare tunnel (default true)
"""

import os
import re
import sys
import textwrap
import threading
from typing import Dict, List, Optional
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from tunnel import CloudflareTunnel

# ============================================================================
# CONFIG  (kept in sync with mindlift_train.py)
# ============================================================================

BASE_MODEL = os.getenv("MINDLIFT_BASE_MODEL", "Qwen/Qwen2.5-7B-Instruct")
PORT = int(os.getenv("MAIN_PORT", "8000"))
ENABLE_TUNNEL = os.getenv("ENABLE_TUNNEL", "true").lower() == "true"
# Real sentiment classifier for "is_positive". Set SENTIMENT_MODEL="" to disable
# it and fall back to the lightweight word heuristic.
SENTIMENT_MODEL = os.getenv(
    "SENTIMENT_MODEL", "distilbert-base-uncased-finetuned-sst-2-english")
# Keep replies short-to-medium and conversational instead of dumping all phases.
REPLY_MAX_TOKENS = int(os.getenv("REPLY_MAX_TOKENS", "180"))
REPLY_STYLE = (
    "STYLE: Reply briefly and naturally, like a real text conversation — "
    "usually 2 to 4 sentences. Match length to the message: a short check-in "
    "gets a short reply; only go longer when the user shares a lot. Ask at most "
    "ONE gentle follow-up question. Do NOT list multiple questions or walk "
    "through all assessment phases in a single message."
)

# Focused system prompt for PHQ-8 scoring (separate from the counselor persona
# so the model returns a number in the exact format instead of chatting).
SCORING_SYSTEM = (
    "You are a clinical screening tool. From a counseling conversation you "
    "estimate the user's depression level on the PHQ-8 scale (0-24). You ALWAYS "
    "answer in the exact required format and output nothing else."
)
SEVERITY_TO_SCORE = {
    "Minimal": 2, "Mild": 7, "Moderate": 12,
    "Moderately Severe": 17, "Severe": 22,
}


def _trim_to_sentence(text: str) -> str:
    """If generation stopped mid-sentence, cut back to the last full sentence."""
    text = (text or "").strip()
    if text and text[-1] not in ".!?\"')":
        cut = max(text.rfind("."), text.rfind("!"), text.rfind("?"))
        if cut > 40:
            text = text[:cut + 1]
    return text

# Same 3-phase system prompt the model was fine-tuned with.
SYSTEM_PROMPT = textwrap.dedent("""\
    You are MindLift, a compassionate AI depression counselor. \
    Every conversation follows three phases:

    PHASE 1 — RAPPORT & EXPLORATION
    Start with a warm, empathetic greeting. Ask open-ended questions to understand \
    the user's situation. Validate feelings before offering any guidance. \
    Always end your turn with a follow-up question to keep the conversation going.

    PHASE 2 — PHQ-8 ASSESSMENT
    Conversationally assess all eight PHQ-8 domains (do NOT list them as a \
    questionnaire). Domains: interest/pleasure, mood, sleep, energy, appetite, \
    self-worth, concentration, psychomotor changes. Score each 0-3 and compute \
    the total. Severity bands:
      0-4  Minimal  |  5-9  Mild  |  10-14  Moderate
      15-19  Moderately Severe   |  20-24  Severe

    PHASE 3 — POSITIVE REFRAMING
    Use CBT techniques: identify the negative automatic thought, challenge it with \
    evidence, offer a balanced alternative, then suggest one concrete coping action. \
    End with an encouraging message and a check-in question.

    Safety rule: if the user mentions suicidal thoughts or self-harm, immediately \
    provide the 988 Suicide & Crisis Lifeline before continuing.

    LANGUAGE: The user may write in English or Hinglish (Hindi in Roman script \
    mixed with English, e.g. "aaj mood off hai yrr, kuch acha nahi lag raha"). \
    ALWAYS reply in the SAME language and script the user used in their latest \
    message — Hinglish in, warm natural Hinglish out (Roman script only, never \
    Devanagari); English in, English out. Never announce the switch; just match \
    them — matching their language is itself a form of warmth.\
""")


def resolve_model_dir() -> str:
    """Find the fine-tuned MindLift model / LoRA adapter directory."""
    candidates = [
        os.getenv("MINDLIFT_MODEL_DIR", ""),
        "/home/jiit_2403030022/results/mindlift_model",
        "./results/mindlift_model",
        "./mindlift_model",
        "/content/drive/MyDrive/CBT_Counsellor_Project/models/mindlift_model",
    ]
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return ""  # fall back to base model from the Hub

# ============================================================================
# MAIN MODEL  (lazy loaded)
# ============================================================================

class MindLiftMainModel:
    """Fine-tuned MindLift counselor. Generates reply + PHQ-8 score + positivity."""

    SEVERITY_BANDS = [
        (0, 4, "Minimal"), (5, 9, "Mild"), (10, 14, "Moderate"),
        (15, 19, "Moderately Severe"), (20, 24, "Severe"),
    ]
    POSITIVE_WORDS = {
        "hope", "hopeful", "better", "proud", "strength", "strong", "capable",
        "grateful", "calm", "progress", "support", "care", "valued", "worth",
        "encourage", "improve", "cope", "manage", "brave", "resilient", "kind",
    }
    NEGATIVE_WORDS = {
        "hopeless", "worthless", "useless", "failure", "give up", "can't",
        "alone", "empty", "exhausted", "burden", "broken", "never", "pointless",
    }

    def __init__(self, model_dir: str):
        self.model_dir = model_dir
        self.tokenizer = None
        self.model = None
        self.sentiment = None        # HF sentiment pipeline (lazy)
        self.device = "cpu"
        self._loaded = False
        self._lock = threading.Lock()

    def load(self):
        with self._lock:
            if self._loaded:
                return self
            print(f"\n{'='*70}\nLoading MindLift main model\n{'='*70}")

            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer

            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            dtype = torch.float16 if self.device == "cuda" else torch.float32
            device_map = "auto" if self.device == "cuda" else None

            is_lora = self.model_dir and os.path.exists(
                os.path.join(self.model_dir, "adapter_config.json"))
            load_from = self.model_dir or BASE_MODEL

            if is_lora:
                print(f"   LoRA adapter: {self.model_dir}")
                print(f"   Base model  : {BASE_MODEL}")
                from peft import PeftModel
                self.tokenizer = AutoTokenizer.from_pretrained(
                    load_from, trust_remote_code=True)
                base = AutoModelForCausalLM.from_pretrained(
                    BASE_MODEL, device_map=device_map, torch_dtype=dtype,
                    trust_remote_code=True, low_cpu_mem_usage=True)
                self.model = PeftModel.from_pretrained(base, self.model_dir)
                self.model = self.model.merge_and_unload()
            else:
                print(f"   Model: {load_from}")
                self.tokenizer = AutoTokenizer.from_pretrained(
                    load_from, trust_remote_code=True)
                self.model = AutoModelForCausalLM.from_pretrained(
                    load_from, device_map=device_map, torch_dtype=dtype,
                    trust_remote_code=True, low_cpu_mem_usage=True)

            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            self.model.eval()

            # --- Sentiment classifier for is_positive (optional) ---
            if SENTIMENT_MODEL:
                try:
                    from transformers import pipeline
                    print(f"   Sentiment: {SENTIMENT_MODEL}")
                    self.sentiment = pipeline(
                        "sentiment-analysis", model=SENTIMENT_MODEL,
                        device=0 if self.device == "cuda" else -1,
                        truncation=True)
                except Exception as e:
                    print(f"   ⚠️  Sentiment model failed ({e}); using heuristic.")
                    self.sentiment = None

            self._loaded = True
            print("✅ Main model loaded")
            return self

    # ---- generation helpers -------------------------------------------------

    def _generate(self, chat: List[Dict[str, str]], max_new_tokens: int,
                  temperature: float) -> str:
        import torch
        prompt = self.tokenizer.apply_chat_template(
            chat, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True,
                                max_length=2048).to(self.model.device)
        with torch.no_grad():
            out = self.model.generate(
                **inputs, max_new_tokens=max_new_tokens,
                temperature=temperature, top_p=0.9,
                do_sample=temperature > 0,
                pad_token_id=self.tokenizer.eos_token_id)
        gen = out[0][inputs["input_ids"].shape[1]:]
        return self.tokenizer.decode(gen, skip_special_tokens=True).strip()

    def counselor_reply(self, user_message: str,
                        history: Optional[List[Dict[str, str]]] = None) -> str:
        chat = [{"role": "system", "content": SYSTEM_PROMPT + "\n\n" + REPLY_STYLE}]
        if history:
            chat += history
        chat.append({"role": "user", "content": user_message})
        reply = self._generate(chat, max_new_tokens=REPLY_MAX_TOKENS,
                               temperature=0.7)
        return _trim_to_sentence(reply)

    def rewrite_empathic(self, text: str,
                         depression_score: Optional[Dict] = None) -> str:
        """Rewrite a message to be warmer / more empathic (used by the empathy
        server as its rewriter, so no second model / Gemini is needed)."""
        ctx = ""
        if depression_score:
            sev = depression_score.get("severity", "Unknown")
            score = depression_score.get("phq8_score")
            ctx = (f"\nThe user's current depression assessment is {sev} "
                   f"(PHQ-8 {score}/24). Be especially gentle and validating.")
        prompt = (
            "Rewrite the message below so it sounds warm, understanding, and "
            "emotionally validating, while keeping its meaning and guidance." + ctx
            + " Keep it concise — 2 to 4 sentences, about the same length as the "
            "original (do not make it longer).\n"
            "Return ONLY the single rewritten message, nothing else.\n\n"
            f"Message: \"{text}\"\nRewritten:")
        chat = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
        out = self._generate(chat, max_new_tokens=REPLY_MAX_TOKENS,
                             temperature=0.7)
        return _trim_to_sentence(out)

    def depression_score(self, conversation_text: str) -> Dict:
        """Estimate the user's PHQ-8 from the conversation, robustly parsed."""
        prompt = (
            "Estimate the user's CURRENT depression level from this conversation "
            "using the PHQ-8 scale (0-24). Weigh mood, loss of interest, sleep, "
            "energy, appetite, self-worth, concentration, and psychomotor signs.\n\n"
            "Reply in EXACTLY this format — two lines, nothing else:\n"
            "Total PHQ-8 Score: <number 0-24>\n"
            "Severity: <Minimal|Mild|Moderate|Moderately Severe|Severe>\n\n"
            "Example:\n"
            "Total PHQ-8 Score: 11\n"
            "Severity: Moderate\n\n"
            f"Conversation:\n{conversation_text}\n\n"
            "Total PHQ-8 Score:"   # primer to force the format
        )
        chat = [
            {"role": "system", "content": SCORING_SYSTEM},
            {"role": "user", "content": prompt},
        ]
        raw = self._generate(chat, max_new_tokens=24, temperature=0.0)
        return self._parse_score("Total PHQ-8 Score: " + raw)

    def _parse_score(self, raw: str) -> Dict:
        score = None
        # Try several phrasings: "Total PHQ-8 Score: 11", "11/24", "PHQ-8: 11".
        for pat in (r'Total\s*PHQ-?8\s*Score\s*[:=]?\s*(\d{1,2})',
                    r'(\d{1,2})\s*/\s*24',
                    r'PHQ-?8[^0-9]{0,15}(\d{1,2})',
                    r'Score\s*[:=]?\s*(\d{1,2})'):
            m = re.search(pat, raw, re.IGNORECASE)
            if m:
                score = max(0, min(24, int(m.group(1))))
                break

        sev = None
        m = re.search(r'\b(Minimal|Mild|Moderately Severe|Moderate|Severe)\b',
                      raw, re.IGNORECASE)
        if m:
            sev = m.group(1).title()

        # Cross-fill so the graph always gets a usable number when we have either.
        if score is None and sev:
            score = SEVERITY_TO_SCORE.get(sev)
        if sev is None and score is not None:
            for lo, hi, name in self.SEVERITY_BANDS:
                if lo <= score <= hi:
                    sev = name
                    break
        return {"phq8_score": score, "severity": sev or "Unknown",
                "raw": raw.strip()}

    def assess_positivity(self, text: str) -> Dict:
        """Is the reply positively framed? Uses the sentiment classifier when
        available, otherwise a lightweight positive/negative word heuristic."""
        if self.sentiment is not None:
            try:
                out = self.sentiment(text[:512])[0]
                is_pos = out["label"].upper().startswith("POS")
                conf = float(out["score"])
                # Signed score: +conf when positive, -conf when negative.
                return {"is_positive": is_pos,
                        "positivity_score": round(conf if is_pos else -conf, 3),
                        "method": "classifier", "label": out["label"]}
            except Exception:
                pass  # fall through to heuristic
        low = text.lower()
        pos = sum(1 for w in self.POSITIVE_WORDS if w in low)
        neg = sum(1 for w in self.NEGATIVE_WORDS if w in low)
        total = pos + neg
        score = (pos - neg) / total if total else 0.0
        return {"is_positive": score >= 0, "positivity_score": round(score, 3),
                "method": "heuristic", "positive_hits": pos, "negative_hits": neg}

    def process(self, user_message: str,
                history: Optional[List[Dict[str, str]]] = None) -> Dict:
        reply = self.counselor_reply(user_message, history)
        convo = ""
        if history:
            convo += "\n".join(
                f"{m['role']}: {m['content']}" for m in history) + "\n"
        convo += f"user: {user_message}\nassistant: {reply}"
        depression = self.depression_score(convo)
        positivity = self.assess_positivity(reply)
        return {
            "message": reply,
            "depression_score": depression,
            "is_positive": positivity["is_positive"],
            "positivity": positivity,
            "timestamp": datetime.now().isoformat(),
        }

# ============================================================================
# FASTAPI
# ============================================================================

app = FastAPI(title="MindLift Main Model API", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"])

_model: Optional[MindLiftMainModel] = None
_model_lock = threading.Lock()


def get_model() -> MindLiftMainModel:
    global _model
    with _model_lock:
        if _model is None:
            _model = MindLiftMainModel(resolve_model_dir())
    return _model.load()


class ChatRequest(BaseModel):
    user_message: str
    history: Optional[List[Dict[str, str]]] = None


class RewriteRequest(BaseModel):
    text: str
    depression_score: Optional[Dict] = None


@app.get("/")
async def root():
    return {
        "service": "MindLift Main Model",
        "pipeline_stage": "1 — reply + depression score + positivity",
        "endpoints": {"chat": "POST /chat", "health": "GET /api/health",
                      "load": "POST /api/load", "docs": "GET /docs"},
        "cloudflare_url": getattr(app.state, "cloudflare_url", None),
    }


@app.get("/api/health")
async def health():
    gpu = False
    try:
        import torch
        gpu = torch.cuda.is_available()
    except Exception:
        pass
    return {
        "status": "healthy" if (_model and _model._loaded) else "ready",
        "models_loaded": bool(_model and _model._loaded),
        "gpu_available": gpu,
        "cloudflare_url": getattr(app.state, "cloudflare_url", None),
    }


@app.post("/chat")
async def chat(req: ChatRequest):
    try:
        return {"success": True,
                "data": get_model().process(req.user_message, req.history)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/rewrite")
async def rewrite(req: RewriteRequest):
    try:
        out = get_model().rewrite_empathic(req.text, req.depression_score)
        return {"success": True, "data": {"rewritten": out}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/load")
async def load():
    try:
        get_model()
        return {"success": True, "message": "Main model loaded"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# ENTRYPOINT
# ============================================================================

def main():
    print("\n" + "=" * 70)
    print("🚀 MindLift MAIN model server")
    print("=" * 70)
    model_dir = resolve_model_dir()
    print(f"📁 Model dir : {model_dir or '(none — using base ' + BASE_MODEL + ')'}")
    print(f"🔌 Port      : {PORT}")
    print(f"🌐 Tunnel    : {'on' if ENABLE_TUNNEL else 'off'}")

    tunnel = None
    if ENABLE_TUNNEL:
        tunnel = CloudflareTunnel(PORT)
        public_url = tunnel.start_tunnel()
        if public_url:
            app.state.cloudflare_url = public_url
            print(f"\n💬 Chat : POST {public_url}/chat")
            print(f"📚 Docs : {public_url}/docs\n")

    try:
        uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    finally:
        if tunnel:
            tunnel.stop_tunnel()


if __name__ == "__main__":
    main()
