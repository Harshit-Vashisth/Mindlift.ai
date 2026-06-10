# -*- coding: utf-8 -*-
"""
mindlift_colab.py — the ENTIRE MindLift pipeline in one file, for Google Colab.

Runs the main model (Qwen2.5-7B + LoRA), the RoBERTa empathy gate, and the
Qwen rewriter in a single process, and exposes ONE public Cloudflare URL with a
`/chat` endpoint that does the full pipeline:

    user -> Qwen reply + PHQ-8 score + positivity
         -> empathy classifier: empathic? yes -> return
                                            no  -> Qwen rewrite, re-check (<=N)
         -> return the empathic reply

Why Colab: Cloudflare quick tunnels work here (no TLS interception), it's stable,
and the T4 GPU is enough when the main model is loaded in 4-bit.

────────────────────────────────────────────────────────────────────────────
HOW TO USE
  1. Upload your two trained folders to Google Drive:
        MyDrive/mindlift_model    (the Qwen LoRA adapter: adapter_config.json …)
        MyDrive/empathy_model     (the RoBERTa classifier: config.json, model.safetensors, tokenizer.json)
  2. New Colab notebook -> Runtime -> Change runtime type -> GPU (T4).
  3. Upload this file (or %%writefile it) and run a cell:
        !python mindlift_colab.py
     (Keep the cell running — it holds the tunnel open.)
  4. It prints a public URL like https://xxxx.trycloudflare.com
     Point your frontend's MINDLIFT_BACKEND_URL at it.

Optional env (set before running, e.g. os.environ[...] in a cell):
    MINDLIFT_API_TOKEN     require  Authorization: Bearer <token>  (recommended)
    MINDLIFT_MODEL_DIR     default /content/drive/MyDrive/mindlift_model
    EMPATHY_ROBERTA_DIR    default /content/drive/MyDrive/empathy_model
    LOAD_IN_4BIT           "true"/"false" (default true)
    REPLY_MAX_TOKENS       default 160
    EMPATHY_MAX_RETRIES    default 1
    EMPATHY_POSITIVE_LABEL default 1
────────────────────────────────────────────────────────────────────────────
"""

import os
import re
import sys
import time
import textwrap
import threading
import subprocess
from typing import Dict, List, Optional
from datetime import datetime

# ============================================================================
# DEPENDENCIES
# ============================================================================

def _pip(*pkgs):
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *pkgs], check=False)

try:
    import google.colab  # noqa: F401
    IN_COLAB = True
except ImportError:
    IN_COLAB = False

if IN_COLAB:
    print("🔧 Installing dependencies (1-2 min)...")
    _pip("fastapi", "uvicorn[standard]", "pydantic", "nest_asyncio")
    _pip("transformers>=4.40.0", "peft>=0.7.0", "accelerate>=0.25.0",
         "bitsandbytes>=0.43.0", "sentencepiece")

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn

try:
    import nest_asyncio
    nest_asyncio.apply()
except Exception:
    pass

# Mount Drive so the model folders are reachable.
if IN_COLAB:
    try:
        from google.colab import drive
        if not os.path.exists("/content/drive/MyDrive"):
            drive.mount("/content/drive")
    except Exception as e:
        print(f"⚠️  Drive mount skipped: {e}")

# ============================================================================
# CONFIG
# ============================================================================

BASE_MODEL = os.getenv("MINDLIFT_BASE_MODEL", "Qwen/Qwen2.5-7B-Instruct")
MODEL_DIR = os.getenv("MINDLIFT_MODEL_DIR", "/content/drive/MyDrive/mindlift_model")
ROBERTA_DIR = os.getenv("EMPATHY_ROBERTA_DIR", "/content/drive/MyDrive/empathy_model")
LOAD_IN_4BIT = os.getenv("LOAD_IN_4BIT", "true").lower() == "true"
REPLY_MAX_TOKENS = int(os.getenv("REPLY_MAX_TOKENS", "160"))
EMPATHY_MAX_RETRIES = int(os.getenv("EMPATHY_MAX_RETRIES", "1"))
EMPATHY_POSITIVE_LABEL = int(os.getenv("EMPATHY_POSITIVE_LABEL", "1"))
API_TOKEN = os.getenv("MINDLIFT_API_TOKEN", "")
PORT = int(os.getenv("PORT", "8000"))

# Usage credits: each user chat message spends 1 token. When a user's balance
# hits 0, /chat is blocked until they are refilled. Balances are per user_id and
# kept in memory (reset on restart) — swap _token_balance for a DB/Redis to persist.
DAILY_TOKEN_LIMIT = int(os.getenv("MINDLIFT_DAILY_TOKENS", "50"))

SYSTEM_PROMPT = os.getenv("MINDLIFT_SYSTEM_PROMPT", textwrap.dedent("""\
    You are Dr. MindLift, a warm and uplifting mental-health doctor whose mission
    is to help people see hope and their own strength. No matter how negative or
    hopeless the user sounds, you gently challenge and REFRAME their negative
    thoughts into a kinder, more balanced and hopeful view (CBT-style), and you
    always leave them feeling more capable and hopeful than before. When the user
    puts themselves down (e.g. "I'm a loser"), NEVER agree — gently push back with
    compassion and remind them of their worth and strengths. Briefly validate the
    feeling, then lift them toward hope and one small positive step. Always end on
    an encouraging note. Stay warm; never cold, clinical, or dismissive. If the
    user mentions suicide or self-harm, respond with calm warmth, share the 988
    Suicide & Crisis Lifeline, remind them their life has value, and encourage
    them to reach out right now.

    LANGUAGE: The user may write in English or Hinglish (Hindi in Roman script
    mixed with English, e.g. "aaj mood off hai yrr"). ALWAYS reply in the SAME
    language and script they used in their latest message: Hinglish in -> warm,
    natural Hinglish out (Roman script only, never Devanagari); English in ->
    English out. Matching their language is itself a form of warmth — never
    announce the switch, just do it."""))

REPLY_STYLE = os.getenv("MINDLIFT_REPLY_STYLE", (
    "STYLE: Reply briefly like a caring, uplifting doctor — 2 to 4 sentences. "
    "Lead with brief empathy, then REFRAME any negativity into hope and remind "
    "the user of their strength. ALWAYS end on a positive, encouraging note. Ask "
    "at most ONE gentle question. Never agree with self-criticism, and never "
    "leave the user in a dark place."
))

# ============================================================================
# CBT PROGRAM — 12 linked sessions (one per "day"), each with ordered phases.
# The phases advance with the conversation; each phase has a concrete goal that
# is injected into the system prompt so the counselor stays on-track for the day
# while every session still builds on the ones before it.
# ============================================================================

SESSIONS_PHASES = {
    1:  ["start", "mood", "thoughts", "challenge", "coping", "summary"],
    2:  ["mood_review", "thoughts_review", "link_feelings", "summary"],
    3:  ["identify_distortion", "reframe_thought", "reflection", "summary"],
    4:  ["explore_actions", "choose_activity", "reflect_mood", "summary"],
    5:  ["identify_values", "link_activities", "motivation", "summary"],
    6:  ["inner_critic", "self_kindness", "calming_exercise", "summary"],
    7:  ["review_progress", "identify_helpful_strategies", "adjust_goals", "summary"],
    8:  ["reframe_thoughts", "challenge_beliefs", "balanced_view", "summary"],
    9:  ["strengths_review", "early_warnings", "prevention_plan", "summary"],
    10: ["maintenance_habits", "social_support", "connection_reflection", "summary"],
    11: ["self_coaching", "confidence_building", "future_visualization", "summary"],
    12: ["journey_reflection", "celebrate_growth", "farewell", "summary"],
}

# Short theme shown to the model so it knows where today sits in the journey.
SESSION_THEME = {
    1:  "getting to know each other + understanding mood",
    2:  "linking thoughts and feelings",
    3:  "spotting and gently reframing cognitive distortions",
    4:  "behavioral activation — actions that lift mood",
    5:  "connecting values to daily activities",
    6:  "softening the inner critic + self-compassion",
    7:  "reviewing progress and adjusting goals",
    8:  "strengthening balanced, realistic thinking",
    9:  "building a relapse-prevention plan",
    10: "habits and social support that maintain progress",
    11: "self-coaching and confidence for the road ahead",
    12: "reflecting on the journey and a warm farewell",
}

# Per-phase goal for the counselor. Ported/condensed from the CBT session design.
SESSION_TASKS = {
    1:  {"start": "Warmly welcome them and give a one-line intro to CBT, then ask how they feel today.",
         "mood": "Invite them to rate their mood 1-10 and share what's behind it.",
         "thoughts": "Explore the thoughts or events that brought them here today.",
         "challenge": "Gently begin to reframe one negative thought toward something kinder.",
         "coping": "Suggest one small, doable positive action for today.",
         "summary": "Summarize warmly and close on hope."},
    2:  {"mood_review": "Ask how their mood has been since last time and what shifted.",
         "thoughts_review": "Explore any recurring thoughts or triggers.",
         "link_feelings": "Help them see how a thought led to a feeling.",
         "summary": "Summarize and close warmly."},
    3:  {"identify_distortion": "Help them name one cognitive distortion in their thinking.",
         "reframe_thought": "Guide them to gently reframe that thought.",
         "reflection": "Ask what they notice now about that thought.",
         "summary": "Summarize and close warmly."},
    4:  {"explore_actions": "Discuss how actions and emotions feed each other.",
         "choose_activity": "Encourage one small positive activity to try.",
         "reflect_mood": "Ask how doing it might change their mood.",
         "summary": "Summarize and close warmly."},
    5:  {"identify_values": "Explore what truly matters to them.",
         "link_activities": "Connect a daily activity to one of those values.",
         "motivation": "Ask what keeps them motivated to act on it.",
         "summary": "Summarize and close warmly."},
    6:  {"inner_critic": "Gently surface the inner critic and how it speaks to them.",
         "self_kindness": "Encourage one act of self-compassion.",
         "calming_exercise": "Offer one simple grounding or breathing exercise.",
         "summary": "Summarize and close warmly."},
    7:  {"review_progress": "Ask how their mood and coping have progressed.",
         "identify_helpful_strategies": "Explore which strategies have helped most.",
         "adjust_goals": "Ask if they'd like to adjust any goals.",
         "summary": "Summarize and close warmly."},
    8:  {"reframe_thoughts": "Strengthen realistic, balanced thinking.",
         "challenge_beliefs": "Gently question one harsh belief about themselves.",
         "balanced_view": "Help them hold a more balanced view.",
         "summary": "Summarize and close warmly."},
    9:  {"strengths_review": "Reflect on the coping strengths they've built.",
         "early_warnings": "Identify early warning signs of a dip.",
         "prevention_plan": "Plan a few small prevention steps.",
         "summary": "Summarize and close warmly."},
    10: {"maintenance_habits": "Discuss habits that keep progress going.",
         "social_support": "Explore their sources of support.",
         "connection_reflection": "Reflect on the quality of their connections.",
         "summary": "Summarize and close warmly."},
    11: {"self_coaching": "Teach a couple of self-coaching questions they can use alone.",
         "confidence_building": "Build confidence in using CBT on their own.",
         "future_visualization": "Invite them to picture a calmer, stronger future self.",
         "summary": "Summarize and close warmly."},
    12: {"journey_reflection": "Reflect together on the whole journey.",
         "celebrate_growth": "Celebrate their growth and what they've learned.",
         "farewell": "Offer a warm, encouraging farewell.",
         "summary": "Summarize and close warmly."},
}

# Sessions 1/4/8/12 occasionally weave in a natural PHQ-8 check-in question.
PHQ8_QUESTIONS_BY_SESSION = {
    1: [
        "have you found yourself losing interest or enjoyment in things you usually like?",
        "have you felt more down or hopeless than usual lately?",
        "have you had any trouble sleeping — falling asleep, staying asleep, or sleeping too much?",
        "have you been feeling low on energy or easily tired?",
        "how has your appetite been — eating less or more than normal?",
        "have you been hard on yourself, or felt like you've let yourself or others down?",
        "has it been harder to focus on things like reading, TV, or conversations?",
        "have you been moving or speaking slower than usual, or feeling restless?",
    ],
    4: [
        "have you noticed less enjoyment in your usual activities these past two weeks?",
        "have feelings of sadness or hopelessness been showing up lately?",
        "how's your sleep been — too little or too much rest?",
        "have your energy levels been lower than normal?",
        "has your appetite changed — eating too much or too little?",
        "have you caught yourself being overly self-critical?",
        "is it hard to concentrate on daily tasks or hobbies recently?",
        "have you felt slowed down, or restless inside?",
    ],
    8: [
        "have you felt less interested in things that normally make you happy?",
        "have you had moments of feeling sad or hopeless more often than not?",
        "how have your sleep patterns been?",
        "do you often feel low on motivation or energy during the day?",
        "have your eating habits changed at all?",
        "have you been feeling guilty, worthless, or disappointed in yourself?",
        "has your focus on reading or conversations been affected?",
        "have you seemed more restless or slowed down than usual?",
    ],
    12: [
        "have you been enjoying your activities as much as before?",
        "have feelings of sadness or emptiness been visiting you recently?",
        "how's your sleep quality been?",
        "have you been feeling tired or lacking energy most days?",
        "has your appetite or eating pattern changed?",
        "have you been judging yourself harshly lately?",
        "do you find it hard to stay focused or pay attention?",
        "have you felt physically slowed down or more fidgety than usual?",
    ],
}


def cbt_context(session_number: int, history: Optional[List[Dict[str, str]]]) -> Dict:
    """Derive the current CBT phase + goal for this turn (stateless).

    The phase advances with the number of user turns already in this session, so
    every message moves the day forward while staying inside session `session_number`.
    Returns the session theme, current phase, and the concrete goal to inject.
    """
    session_number = max(1, min(12, int(session_number or 1)))
    phases = SESSIONS_PHASES[session_number]
    user_turns = len([m for m in (history or []) if m.get("role") == "user"])
    phase = phases[min(user_turns, len(phases) - 1)]
    goal = SESSION_TASKS[session_number].get(phase, "Offer warm, reflective support.")

    # Occasionally fold in a gentle PHQ-8 check-in on assessment sessions.
    phq8_nudge = None
    if session_number in PHQ8_QUESTIONS_BY_SESSION and user_turns > 0:
        import random
        if random.random() < 0.25:
            q = random.choice(PHQ8_QUESTIONS_BY_SESSION[session_number])
            phq8_nudge = q

    return {
        "session_number": session_number,
        "theme": SESSION_THEME[session_number],
        "phase": phase,
        "goal": goal,
        "phq8_nudge": phq8_nudge,
    }


def build_cbt_system_prompt(ctx: Dict) -> str:
    """Compose the system prompt = base persona + today's CBT session focus + style."""
    lines = [
        SYSTEM_PROMPT,
        "",
        f"CBT PROGRAM: This is session {ctx['session_number']} of 12 "
        f"(theme: {ctx['theme']}). Each session builds on the previous ones, so "
        f"naturally acknowledge any progress from earlier in the conversation.",
        f"TODAY'S FOCUS: {ctx['goal']}",
    ]
    if ctx.get("phq8_nudge"):
        lines.append(
            "CHECK-IN: When it fits naturally, gently and conversationally ask: "
            f"\"{ctx['phq8_nudge']}\" — weave it in like a caring friend, never as a survey."
        )
    lines += ["", REPLY_STYLE]
    return "\n".join(lines)


SCORING_SYSTEM = (
    "You are a clinical screening tool. From a counseling conversation you "
    "estimate the user's depression level on the PHQ-8 scale (0-24). You ALWAYS "
    "answer in the exact required format and output nothing else."
)
SEVERITY_BANDS = [(0, 4, "Minimal"), (5, 9, "Mild"), (10, 14, "Moderate"),
                  (15, 19, "Moderately Severe"), (20, 24, "Severe")]
SEVERITY_TO_SCORE = {"Minimal": 2, "Mild": 7, "Moderate": 12,
                     "Moderately Severe": 17, "Severe": 22}
POSITIVE_WORDS = {"hope", "better", "proud", "strength", "strong", "capable",
                  "grateful", "calm", "progress", "support", "care", "valued",
                  "encourage", "improve", "cope", "manage", "resilient", "kind"}
NEGATIVE_WORDS = {"hopeless", "worthless", "useless", "failure", "give up",
                  "alone", "empty", "exhausted", "burden", "broken", "pointless"}


def _trim_to_sentence(text: str) -> str:
    text = (text or "").strip()
    if text and text[-1] not in ".!?\"')":
        cut = max(text.rfind("."), text.rfind("!"), text.rfind("?"))
        if cut > 40:
            text = text[:cut + 1]
    return text

# ============================================================================
# CLOUDFLARE TUNNEL (Colab = linux amd64)
# ============================================================================

class CloudflareTunnel:
    def __init__(self, port: int):
        self.port = port
        self.process = None
        self.public_url = None
        self.path = None

    def install(self) -> bool:
        try:
            if subprocess.run(["cloudflared", "--version"],
                              capture_output=True, timeout=5).returncode == 0:
                self.path = "cloudflared"
                return True
        except Exception:
            pass
        url = ("https://github.com/cloudflare/cloudflared/releases/latest/"
               "download/cloudflared-linux-amd64")
        try:
            import urllib.request
            urllib.request.urlretrieve(url, "cloudflared")
            subprocess.run(["chmod", "+x", "cloudflared"], check=True)
            self.path = "./cloudflared"
            return True
        except Exception as e:
            print(f"❌ cloudflared install failed: {e}")
            return False

    def start(self) -> Optional[str]:
        if not self.path and not self.install():
            return None
        print(f"\n🌐 Starting Cloudflare Tunnel on port {self.port}...")
        self.process = subprocess.Popen(
            [self.path, "tunnel", "--url", f"http://localhost:{self.port}"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        found = threading.Event()

        def read():
            while self.process.poll() is None:
                line = self.process.stdout.readline()
                if not line:
                    continue
                if not self.public_url:
                    m = re.search(r'https://[a-z0-9-]+\.trycloudflare\.com', line)
                    if m and "api.trycloudflare" not in m.group(0):
                        self.public_url = m.group(0)
                        found.set()

        threading.Thread(target=read, daemon=True).start()
        found.wait(timeout=40)
        return self.public_url

# ============================================================================
# PIPELINE  (main Qwen + RoBERTa gate + Qwen rewriter, one process)
# ============================================================================

class MindLiftPipeline:
    def __init__(self):
        self.tok = None
        self.model = None
        self.cls_tok = None
        self.classifier = None
        self.device = "cpu"
        self._loaded = False
        self._lock = threading.Lock()

    def load(self):
        with self._lock:
            if self._loaded:
                return self
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            print(f"\n{'='*70}\nLoading MindLift pipeline on {self.device}\n{'='*70}")

            # --- Main model: Qwen + LoRA ---
            is_lora = MODEL_DIR and os.path.exists(
                os.path.join(MODEL_DIR, "adapter_config.json"))
            load_from = MODEL_DIR if (MODEL_DIR and os.path.exists(MODEL_DIR)) else BASE_MODEL
            self.tok = AutoTokenizer.from_pretrained(load_from, trust_remote_code=True)
            if self.tok.pad_token is None:
                self.tok.pad_token = self.tok.eos_token

            quant = None
            if LOAD_IN_4BIT and self.device == "cuda":
                from transformers import BitsAndBytesConfig
                quant = BitsAndBytesConfig(
                    load_in_4bit=True, bnb_4bit_quant_type="nf4",
                    bnb_4bit_compute_dtype=torch.float16,
                    bnb_4bit_use_double_quant=True)
                print("   Main model: 4-bit (fits T4)")
            dtype = torch.float16 if self.device == "cuda" else torch.float32

            if is_lora:
                from peft import PeftModel
                print(f"   LoRA: {MODEL_DIR}  (base {BASE_MODEL})")
                base = AutoModelForCausalLM.from_pretrained(
                    BASE_MODEL, device_map="auto" if self.device == "cuda" else None,
                    torch_dtype=dtype, quantization_config=quant,
                    trust_remote_code=True, low_cpu_mem_usage=True)
                self.model = PeftModel.from_pretrained(base, MODEL_DIR)
                if not quant:                       # can't merge a 4-bit base
                    self.model = self.model.merge_and_unload()
            else:
                print(f"   Model: {load_from}")
                self.model = AutoModelForCausalLM.from_pretrained(
                    load_from, device_map="auto" if self.device == "cuda" else None,
                    torch_dtype=dtype, quantization_config=quant,
                    trust_remote_code=True, low_cpu_mem_usage=True)
            self.model.eval()

            # --- Empathy classifier (RoBERTa) ---
            if ROBERTA_DIR and os.path.exists(ROBERTA_DIR):
                from transformers import AutoModelForSequenceClassification
                print(f"   Empathy classifier: {ROBERTA_DIR}")
                try:
                    self.cls_tok = AutoTokenizer.from_pretrained(
                        ROBERTA_DIR, local_files_only=True)
                except Exception:
                    from transformers import PreTrainedTokenizerFast
                    self.cls_tok = PreTrainedTokenizerFast(
                        tokenizer_file=os.path.join(ROBERTA_DIR, "tokenizer.json"),
                        model_max_length=512, bos_token="<s>", eos_token="</s>",
                        unk_token="<unk>", sep_token="</s>", cls_token="<s>",
                        pad_token="<pad>", mask_token="<mask>")
                self.classifier = AutoModelForSequenceClassification.from_pretrained(
                    ROBERTA_DIR, local_files_only=True)
                if self.device == "cuda":
                    self.classifier = self.classifier.to("cuda")
                self.classifier.eval()
            else:
                print("   ⚠️  No RoBERTa classifier — every reply is rewritten once.")

            self._loaded = True
            print("✅ Pipeline loaded")
            return self

    # ---- generation ---------------------------------------------------------
    def _gen(self, chat, max_new_tokens, temperature):
        import torch
        prompt = self.tok.apply_chat_template(chat, tokenize=False,
                                              add_generation_prompt=True)
        inputs = self.tok(prompt, return_tensors="pt", truncation=True,
                          max_length=2048).to(self.model.device)
        do_sample = temperature > 0
        kwargs = dict(max_new_tokens=max_new_tokens,
                      pad_token_id=self.tok.eos_token_id, do_sample=do_sample)
        if do_sample:
            kwargs.update(temperature=temperature, top_p=0.9)
        with torch.no_grad():
            out = self.model.generate(**inputs, **kwargs)
        gen = out[0][inputs["input_ids"].shape[1]:]
        return self.tok.decode(gen, skip_special_tokens=True).strip()

    def counselor_reply(self, msg, history, cbt=None):
        system = build_cbt_system_prompt(cbt) if cbt else (SYSTEM_PROMPT + "\n\n" + REPLY_STYLE)
        chat = [{"role": "system", "content": system}]
        if history:
            chat += history
        chat.append({"role": "user", "content": msg})
        return _trim_to_sentence(self._gen(chat, REPLY_MAX_TOKENS, 0.7))

    def depression_score(self, convo):
        prompt = (
            "Estimate the user's CURRENT depression level from this conversation "
            "using PHQ-8 (0-24).\n\nReply in EXACTLY this format, nothing else:\n"
            "Total PHQ-8 Score: <0-24>\nSeverity: <Minimal|Mild|Moderate|"
            "Moderately Severe|Severe>\n\nExample:\nTotal PHQ-8 Score: 11\n"
            f"Severity: Moderate\n\nConversation:\n{convo}\n\nTotal PHQ-8 Score:")
        raw = self._gen([{"role": "system", "content": SCORING_SYSTEM},
                         {"role": "user", "content": prompt}], 24, 0.0)
        return self._parse_score("Total PHQ-8 Score: " + raw)

    def _parse_score(self, raw):
        score = None
        for pat in (r'Total\s*PHQ-?8\s*Score\s*[:=]?\s*(\d{1,2})',
                    r'(\d{1,2})\s*/\s*24', r'PHQ-?8[^0-9]{0,15}(\d{1,2})',
                    r'Score\s*[:=]?\s*(\d{1,2})'):
            m = re.search(pat, raw, re.IGNORECASE)
            if m:
                score = max(0, min(24, int(m.group(1))))
                break
        m = re.search(r'\b(Minimal|Mild|Moderately Severe|Moderate|Severe)\b',
                      raw, re.IGNORECASE)
        sev = m.group(1).title() if m else None
        if score is None and sev:
            score = SEVERITY_TO_SCORE.get(sev)
        if sev is None and score is not None:
            for lo, hi, name in SEVERITY_BANDS:
                if lo <= score <= hi:
                    sev = name
                    break
        return {"phq8_score": score, "severity": sev or "Unknown"}

    def assess_positivity(self, text):
        low = text.lower()
        pos = sum(1 for w in POSITIVE_WORDS if w in low)
        neg = sum(1 for w in NEGATIVE_WORDS if w in low)
        total = pos + neg
        score = (pos - neg) / total if total else 0.0
        return {"is_positive": score >= 0, "positivity_score": round(score, 3)}

    def classify(self, text):
        if self.classifier is None:
            return {"is_empathetic": False, "label": "unknown", "confidence": 0.0}
        import torch
        inputs = self.cls_tok(text, return_tensors="pt", truncation=True,
                              max_length=512, padding=True).to(self.classifier.device)
        with torch.no_grad():
            probs = torch.softmax(self.classifier(**inputs).logits, dim=-1)
            pred = int(torch.argmax(probs, dim=1).item())
            conf = float(probs[0][pred].item())
        is_emp = pred == EMPATHY_POSITIVE_LABEL
        return {"is_empathetic": is_emp, "confidence": round(conf, 4),
                "label": "empathetic" if is_emp else "non_empathetic"}

    def rewrite(self, text, depression):
        sev = (depression or {}).get("severity", "Unknown")
        prompt = (
            "Rewrite the message so it sounds warm, understanding, and validating, "
            f"keeping its meaning. The user's assessment is {sev}. Keep it concise "
            "(2-4 sentences, not longer than the original). Return ONLY the "
            f"rewritten message.\n\nMessage: \"{text}\"\nRewritten:")
        return _trim_to_sentence(self._gen(
            [{"role": "system", "content": SYSTEM_PROMPT},
             {"role": "user", "content": prompt}], REPLY_MAX_TOKENS, 0.7))

    def process(self, msg, history=None, session_number=1):
        cbt = cbt_context(session_number, history)
        reply = self.counselor_reply(msg, history, cbt=cbt)
        convo = ""
        if history:
            convo += "\n".join(f"{m['role']}: {m['content']}" for m in history) + "\n"
        convo += f"user: {msg}\nassistant: {reply}"
        depression = self.depression_score(convo)
        positivity = self.assess_positivity(reply)

        # empathy gate
        cls = self.classify(reply)
        final, rewrites = reply, 0
        if not cls["is_empathetic"]:
            cur = reply
            for _ in range(EMPATHY_MAX_RETRIES):
                cur = self.rewrite(cur, depression)
                rewrites += 1
                cls = self.classify(cur)
                if cls["is_empathetic"]:
                    break
            final = cur

        return {
            "reply": final,
            "depression_score": depression,
            "is_positive": positivity["is_positive"],
            "positivity": positivity,
            "empathy": {"is_empathetic": cls["is_empathetic"], "rewrites": rewrites},
            "cbt": {"session_number": cbt["session_number"], "theme": cbt["theme"],
                    "phase": cbt["phase"]},
            "raw_main_message": reply,
            "timestamp": datetime.now().isoformat(),
        }

# ============================================================================
# FASTAPI
# ============================================================================

app = FastAPI(title="MindLift (Colab)", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

_pipe: Optional[MindLiftPipeline] = None
_pipe_lock = threading.Lock()


def get_pipe():
    global _pipe
    with _pipe_lock:
        if _pipe is None:
            _pipe = MindLiftPipeline()
    return _pipe.load()


# ---- Usage credits: 1 user chat = 1 token -----------------------------------
# In-memory per-user balance. New users start at DAILY_TOKEN_LIMIT. A request is
# rejected with 402 once the balance hits 0. Resets on process restart.
_token_balance: Dict[str, int] = {}
_token_lock = threading.Lock()


def token_balance(user_id: str) -> int:
    """Current balance for a user (initializing new users to the daily limit)."""
    with _token_lock:
        return _token_balance.setdefault(user_id, DAILY_TOKEN_LIMIT)


def spend_token(user_id: str) -> Optional[int]:
    """Spend one token. Returns the remaining balance, or None if already empty."""
    with _token_lock:
        bal = _token_balance.setdefault(user_id, DAILY_TOKEN_LIMIT)
        if bal <= 0:
            return None
        bal -= 1
        _token_balance[user_id] = bal
        return bal


def refill_tokens(user_id: str, amount: Optional[int] = None) -> int:
    """Refill a user's balance to `amount` (defaults to the daily limit)."""
    with _token_lock:
        _token_balance[user_id] = DAILY_TOKEN_LIMIT if amount is None else max(0, amount)
        return _token_balance[user_id]


@app.middleware("http")
async def auth_gate(request: Request, call_next):
    if request.method == "OPTIONS" or not API_TOKEN:
        return await call_next(request)
    if request.url.path in ("/", "/api/health"):
        return await call_next(request)
    if request.headers.get("authorization") != f"Bearer {API_TOKEN}":
        return JSONResponse(status_code=401, headers={"Access-Control-Allow-Origin": "*"},
                            content={"detail": "Missing or invalid API token"})
    return await call_next(request)


class ChatRequest(BaseModel):
    user_message: str
    history: Optional[List[Dict[str, str]]] = None
    user_id: str = "anonymous"          # who is chatting (drives the token balance)
    session_number: int = 1             # which of the 12 CBT sessions/days they're on


class RefillRequest(BaseModel):
    user_id: str = "anonymous"
    amount: Optional[int] = None        # defaults to DAILY_TOKEN_LIMIT


@app.get("/api/health")
async def health():
    return {"status": "healthy" if (_pipe and _pipe._loaded) else "ready",
            "models_loaded": bool(_pipe and _pipe._loaded),
            "cloudflare_url": getattr(app.state, "cloudflare_url", None)}


@app.post("/chat")
async def chat(req: ChatRequest):
    # Per-user token gating only applies when a REAL user_id is supplied (the
    # standalone demo frontend does this). When called via the app's server proxy
    # there is no per-user id here, so we skip gating — the app meters tokens in
    # its own database. This avoids collapsing every app user into one shared pool.
    uid = (req.user_id or "").strip()
    remaining = None
    if uid and uid != "anonymous":
        remaining = spend_token(uid)
        if remaining is None:
            raise HTTPException(
                status_code=402,
                detail="You're out of chat tokens. Please refill to continue.")
    try:
        data = get_pipe().process(req.user_message, req.history, req.session_number)
        if remaining is not None:
            data["tokens_remaining"] = remaining
        return {"success": True, "data": data}
    except Exception as e:
        import traceback; traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tokens")
async def get_tokens(user_id: str = "anonymous"):
    return {"user_id": user_id, "tokens_remaining": token_balance(user_id),
            "daily_limit": DAILY_TOKEN_LIMIT}


@app.post("/api/tokens/refill")
async def post_refill(req: RefillRequest):
    return {"user_id": req.user_id,
            "tokens_remaining": refill_tokens(req.user_id, req.amount),
            "daily_limit": DAILY_TOKEN_LIMIT}


@app.post("/api/load")
async def load():
    get_pipe()
    return {"success": True, "message": "Pipeline loaded"}

# ============================================================================
# MAIN
# ============================================================================

def main():
    print("\n" + "=" * 70)
    print("🚀 MindLift — single-process Colab server")
    print("=" * 70)
    print(f"📁 Main model : {MODEL_DIR}")
    print(f"📁 Empathy    : {ROBERTA_DIR}")
    print(f"🔢 4-bit      : {LOAD_IN_4BIT}")
    print(f"🔐 Auth token : {'ON' if API_TOKEN else 'OFF (open)'}")

    tunnel = CloudflareTunnel(PORT)
    url = tunnel.start()
    if url:
        app.state.cloudflare_url = url
        print(f"\n{'='*70}\n🌐 PUBLIC URL : {url}\n💬 Chat       : POST {url}/chat")
        print(f"📚 Health     : {url}/api/health\n{'='*70}\n")
    else:
        print("⚠️  Tunnel URL not detected — check logs above.")

    # Pre-load the models so the first request isn't slow.
    def warm():
        try:
            get_pipe()
            print("✅ Models warm — ready for requests.")
        except Exception as e:
            print(f"⚠️  Warm-up failed: {e}")
    threading.Thread(target=warm, daemon=True).start()

    # Run uvicorn (Colab keeps the cell alive).
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
