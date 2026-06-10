# -*- coding: utf-8 -*-
"""
empathy_model_server.py — MindLift EMPATHY model (pipeline stage 2).

Takes the message produced by the main model and makes it empathic before it
reaches the frontend.

Loop (matches the requested design):
    1. Classify the text with the RoBERTa empathy classifier.
    2. If already empathetic        -> return it as-is.
    3. If NOT empathetic            -> rewrite (local empathy LLM, else Gemini),
                                       then re-classify; repeat up to MAX_RETRIES.
    4. Return the (possibly rewritten) empathetic text.

Run on the remote GPU server:
    python empathy_model_server.py

Env overrides:
    EMPATHY_ROBERTA_DIR   path to roberta_empathy_final (classifier)
    EMPATHY_LLM_DIR       path to a generative empathy rewriter (optional)
    GEMINI_API_KEY        fallback rewriter if no local LLM
    EMPATHY_MAX_RETRIES   rewrite attempts before giving up (default 2)
    EMPATHY_PORT          server port (default 8001)
    ENABLE_TUNNEL         "true"/"false" — open a Cloudflare tunnel (default true)
"""

import os
import sys
import threading
from typing import Dict, Optional
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from tunnel import CloudflareTunnel

# ============================================================================
# CONFIG
# ============================================================================

PORT = int(os.getenv("EMPATHY_PORT", "8001"))
MAX_RETRIES = int(os.getenv("EMPATHY_MAX_RETRIES", "2"))
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ENABLE_TUNNEL = os.getenv("ENABLE_TUNNEL", "true").lower() == "true"
# Remote rewriter: the main (Qwen) model's /rewrite endpoint. Preferred way to
# rewrite without loading a second LLM or using Gemini.
EMPATHY_REWRITE_URL = os.getenv(
    "EMPATHY_REWRITE_URL", "http://localhost:8000/rewrite").rstrip("/")
EMPATHY_REQUEST_TIMEOUT = int(os.getenv("EMPATHY_REQUEST_TIMEOUT", "180"))
# Base model for the empathy rewriter when EMPATHY_LLM_DIR is a LoRA adapter.
EMPATHY_LLM_BASE = os.getenv("EMPATHY_LLM_BASE", "mistralai/Mistral-7B-Instruct-v0.3")
# Which classifier label index means "empathetic" (config.json has no id2label).
# Flip to 0 if the gate behaves backwards.
EMPATHY_POSITIVE_LABEL = int(os.getenv("EMPATHY_POSITIVE_LABEL", "1"))


def resolve_roberta_dir() -> str:
    candidates = [
        os.getenv("EMPATHY_ROBERTA_DIR", ""),
        "./empathy/roberta_empathy_final",
        "./models/roberta_empathy_final",
        "/home/jiit_2403030022/results/roberta_empathy_final",
        "/content/drive/MyDrive/CBT_Counsellor_Project/models/roberta_empathy_final",
    ]
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return ""


def resolve_llm_dir() -> str:
    candidates = [
        os.getenv("EMPATHY_LLM_DIR", ""),
        "./empathy/final_model_empathetic",
        "./models/final_model_empathetic",
        "/content/drive/MyDrive/CBT_Counsellor_Project/models/final_model_empathetic",
    ]
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return ""

# ============================================================================
# EMPATHY MODEL  (lazy loaded)
# ============================================================================

class EmpathyModel:
    """RoBERTa empathy classifier + rewriter (local empathy LLM or Gemini)."""

    def __init__(self, roberta_dir: str, llm_dir: str):
        self.roberta_dir = roberta_dir
        self.llm_dir = llm_dir
        self.tokenizer = None
        self.classifier = None
        self.llm_tokenizer = None
        self.llm = None
        self.gemini = None
        self.device = "cpu"
        self._loaded = False
        self._lock = threading.Lock()

    def load(self):
        with self._lock:
            if self._loaded:
                return self
            print(f"\n{'='*70}\nLoading empathy model\n{'='*70}")

            import torch
            self.device = "cuda" if torch.cuda.is_available() else "cpu"

            # --- RoBERTa empathy classifier ---
            if self.roberta_dir:
                from transformers import (AutoTokenizer,
                                          AutoModelForSequenceClassification)
                print(f"   Classifier: {self.roberta_dir}")
                try:
                    self.tokenizer = AutoTokenizer.from_pretrained(
                        self.roberta_dir, local_files_only=True)
                except Exception as e:
                    # Older transformers' RobertaTokenizerFast crashes on a
                    # tokenizer.json saved by a newer tokenizers lib
                    # ('NoneType' object has no attribute '__getstate__').
                    # Load the fast tokenizer file directly to bypass it.
                    print(f"   ⚠️  RoBERTa fast tokenizer init failed ({e}); "
                          "loading tokenizer.json directly.")
                    from transformers import PreTrainedTokenizerFast
                    self.tokenizer = PreTrainedTokenizerFast(
                        tokenizer_file=os.path.join(self.roberta_dir,
                                                    "tokenizer.json"),
                        model_max_length=512,
                        bos_token="<s>", eos_token="</s>", unk_token="<unk>",
                        sep_token="</s>", cls_token="<s>", pad_token="<pad>",
                        mask_token="<mask>")
                self.classifier = AutoModelForSequenceClassification.from_pretrained(
                    self.roberta_dir, local_files_only=True)
                self.classifier.eval()
            else:
                print("   ⚠️  No RoBERTa classifier found — text is treated as "
                      "non-empathetic so it always gets rewritten.")

            # --- Generative rewriter: local LLM preferred, else Gemini ---
            if self.llm_dir:
                from transformers import AutoModelForCausalLM, AutoTokenizer
                dtype = torch.float16 if self.device == "cuda" else torch.float32
                device_map = "auto" if self.device == "cuda" else None
                is_lora = os.path.exists(
                    os.path.join(self.llm_dir, "adapter_config.json"))
                self.llm_tokenizer = AutoTokenizer.from_pretrained(
                    self.llm_dir, trust_remote_code=True)
                if self.llm_tokenizer.pad_token is None:
                    self.llm_tokenizer.pad_token = self.llm_tokenizer.eos_token
                if is_lora:
                    print(f"   Rewriter (LoRA): {self.llm_dir}")
                    print(f"   Base model     : {EMPATHY_LLM_BASE}")
                    from peft import PeftModel
                    base = AutoModelForCausalLM.from_pretrained(
                        EMPATHY_LLM_BASE, device_map=device_map, torch_dtype=dtype,
                        trust_remote_code=True, low_cpu_mem_usage=True)
                    self.llm = PeftModel.from_pretrained(base, self.llm_dir)
                    self.llm = self.llm.merge_and_unload()
                else:
                    print(f"   Rewriter (local LLM): {self.llm_dir}")
                    self.llm = AutoModelForCausalLM.from_pretrained(
                        self.llm_dir, device_map=device_map, torch_dtype=dtype,
                        trust_remote_code=True, low_cpu_mem_usage=True)
                self.llm.eval()
            elif EMPATHY_REWRITE_URL:
                print(f"   Rewriter: remote -> {EMPATHY_REWRITE_URL} "
                      "(the main Qwen model)")
            elif GEMINI_API_KEY:
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=GEMINI_API_KEY)
                    self.gemini = genai.GenerativeModel("models/gemini-2.0-flash")
                    print("   Rewriter: Gemini 2.0 Flash")
                except Exception as e:
                    print(f"   ⚠️  Gemini init failed: {e}")
            else:
                print("   ⚠️  No rewriter configured — non-empathetic text is "
                      "returned as-is.")

            self._loaded = True
            print("✅ Empathy model loaded")
            return self

    # ---- classification -----------------------------------------------------

    def classify(self, text: str) -> Dict:
        """Return {is_empathetic, label, confidence}."""
        if self.classifier is None:
            return {"is_empathetic": False, "label": "unknown", "confidence": 0.0}
        import torch
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True,
                                max_length=512, padding=True)
        with torch.no_grad():
            logits = self.classifier(**inputs).logits
            probs = torch.softmax(logits, dim=-1)
            pred = int(torch.argmax(probs, dim=1).item())
            conf = float(probs[0][pred].item())
        is_emp = pred == EMPATHY_POSITIVE_LABEL
        return {"is_empathetic": is_emp,
                "label": "empathetic" if is_emp else "non_empathetic",
                "confidence": round(conf, 4)}

    # ---- rewriting ----------------------------------------------------------

    def _rewrite_prompt(self, text: str, depression_score: Optional[Dict]) -> str:
        ctx = ""
        if depression_score:
            sev = depression_score.get("severity", "Unknown")
            score = depression_score.get("phq8_score")
            ctx = (f"\nThe user's current depression assessment is {sev} "
                   f"(PHQ-8 {score}/24). Be especially gentle and validating.")
        return (
            "You are a highly empathetic CBT counselor. Rewrite the message below "
            "so it sounds warm, understanding, and emotionally validating, while "
            "keeping its meaning and guidance." + ctx + "\n"
            "Return ONLY the single rewritten message, nothing else.\n\n"
            f"Message: \"{text}\"\nRewritten:"
        )

    def rewrite(self, text: str, depression_score: Optional[Dict] = None) -> str:
        prompt = self._rewrite_prompt(text, depression_score)
        # Local LLM rewriter
        if self.llm is not None:
            import torch
            chat = [{"role": "user", "content": prompt}]
            try:
                formatted = self.llm_tokenizer.apply_chat_template(
                    chat, tokenize=False, add_generation_prompt=True)
            except Exception:
                formatted = prompt
            inputs = self.llm_tokenizer(
                formatted, return_tensors="pt", truncation=True,
                max_length=1024).to(self.llm.device)
            with torch.no_grad():
                out = self.llm.generate(
                    **inputs, max_new_tokens=200, temperature=0.7, top_p=0.9,
                    do_sample=True,
                    pad_token_id=self.llm_tokenizer.eos_token_id)
            gen = out[0][inputs["input_ids"].shape[1]:]
            return self.llm_tokenizer.decode(gen, skip_special_tokens=True).strip()
        # Remote rewriter — the main Qwen model's /rewrite endpoint
        if EMPATHY_REWRITE_URL:
            try:
                r = requests.post(
                    EMPATHY_REWRITE_URL,
                    json={"text": text, "depression_score": depression_score},
                    timeout=EMPATHY_REQUEST_TIMEOUT)
                r.raise_for_status()
                return r.json()["data"]["rewritten"]
            except Exception as e:
                print(f"   ⚠️  Remote rewrite failed ({e}); returning original.")
                return text
        # Gemini rewriter
        if self.gemini is not None:
            try:
                resp = self.gemini.generate_content(prompt)
                return resp.text.strip()
            except Exception:
                return text
        # No rewriter available
        return text

    # ---- full empathize loop ------------------------------------------------

    def empathize(self, text: str,
                  depression_score: Optional[Dict] = None) -> Dict:
        # No empathy classifier available: trust the generative empathy model
        # and do a single rewrite pass (can't gate "is empathic?" without it).
        if self.classifier is None:
            rewritten = self.rewrite(text, depression_score)
            return {"original": text, "rewritten": rewritten,
                    "is_empathetic": True, "rewrites": 1,
                    "note": "no classifier; single rewrite pass",
                    "attempts": [{"text": rewritten, "label": "assumed",
                                  "is_empathetic": True, "confidence": 0.0}],
                    "timestamp": datetime.now().isoformat()}

        attempts = []
        cls = self.classify(text)
        attempts.append({"text": text, **cls})
        if cls["is_empathetic"]:
            return {"original": text, "rewritten": text, "is_empathetic": True,
                    "attempts": attempts, "rewrites": 0,
                    "timestamp": datetime.now().isoformat()}

        current = text
        for _ in range(MAX_RETRIES):
            current = self.rewrite(current, depression_score)
            cls = self.classify(current)
            attempts.append({"text": current, **cls})
            if cls["is_empathetic"]:
                break

        return {
            "original": text,
            "rewritten": current,
            "is_empathetic": cls["is_empathetic"],
            "attempts": attempts,
            "rewrites": len(attempts) - 1,
            "timestamp": datetime.now().isoformat(),
        }

# ============================================================================
# FASTAPI
# ============================================================================

app = FastAPI(title="MindLift Empathy Model API", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"])

_model: Optional[EmpathyModel] = None
_model_lock = threading.Lock()


def get_model() -> EmpathyModel:
    global _model
    with _model_lock:
        if _model is None:
            _model = EmpathyModel(resolve_roberta_dir(), resolve_llm_dir())
    return _model.load()


class EmpathizeRequest(BaseModel):
    text: str
    depression_score: Optional[Dict] = None


@app.get("/")
async def root():
    return {
        "service": "MindLift Empathy Model",
        "pipeline_stage": "2 — rewrites the main model's reply until empathic",
        "max_retries": MAX_RETRIES,
        "endpoints": {"empathize": "POST /empathize", "health": "GET /api/health",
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


@app.post("/empathize")
async def empathize(req: EmpathizeRequest):
    try:
        return {"success": True,
                "data": get_model().empathize(req.text, req.depression_score)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/load")
async def load():
    try:
        get_model()
        return {"success": True, "message": "Empathy model loaded"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# ENTRYPOINT
# ============================================================================

def main():
    print("\n" + "=" * 70)
    print("🚀 MindLift EMPATHY model server")
    print("=" * 70)
    print(f"📁 RoBERTa  : {resolve_roberta_dir() or '(none found)'}")
    print(f"📁 Rewriter : {resolve_llm_dir() or ('Gemini' if GEMINI_API_KEY else '(none)')}")
    print(f"🔁 Retries  : {MAX_RETRIES}")
    print(f"🔌 Port     : {PORT}")
    print(f"🌐 Tunnel   : {'on' if ENABLE_TUNNEL else 'off'}")

    tunnel = None
    if ENABLE_TUNNEL:
        tunnel = CloudflareTunnel(PORT)
        public_url = tunnel.start_tunnel()
        if public_url:
            app.state.cloudflare_url = public_url
            print(f"\n❤️  Empathize : POST {public_url}/empathize")
            print(f"📚 Docs      : {public_url}/docs\n")

    try:
        uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    finally:
        if tunnel:
            tunnel.stop_tunnel()


if __name__ == "__main__":
    main()
