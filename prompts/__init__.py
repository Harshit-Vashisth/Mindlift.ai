"""
Groq fallback prompts for MindLift.

When the local GPU models (PHQ-8 detection + empathy + RoBERTa) are not available, the app can fall
back to a Groq-hosted LLM that does the same two jobs using these two prompts:

  1. scoring_prompt.txt   -> assess the user and return a strict JSON depression report.
                             Headline is "level" (1-10). 1-8 = normal support, 9-10 = suicide/death
                             danger. "level" is what the depression graph plots.
  2. response_prompt.txt  -> reply to the user as "Ellie", a warm in-scope mental-health companion,
                             tone matched to the level, crisis protocol for level 9-10.

Usage:
    from prompts import build_scoring_prompt, build_response_prompt, score_with_groq, reply_with_groq

These are kept as separate prompts on purpose: scoring stays cold/clinical and JSON-only, the
response stays warm and human. Never mix them in one call.
"""

import json
import os

# Load .env (project root) so GROQ_API_KEY / GROQ_MODEL are available without extra wiring.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv optional; env vars can still be set by the shell

_HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name: str) -> str:
    with open(os.path.join(_HERE, name), "r", encoding="utf-8") as f:
        return f.read()


SCORING_PROMPT = _load("scoring_prompt.txt")
RESPONSE_PROMPT = _load("response_prompt.txt")


def build_scoring_prompt(conversation: str) -> str:
    """Fill the scoring prompt with the conversation to assess."""
    return SCORING_PROMPT.replace("{{CONVERSATION}}", conversation or "(no conversation yet)")


def build_response_prompt(user_message: str, assessment: dict, history: str = "") -> str:
    """
    Fill the response prompt with the user's message, the scoring JSON (dict from build_scoring
    output), and the conversation history.

    `assessment` is the parsed JSON from the scoring step. Missing keys degrade gracefully.
    """
    symptoms = assessment.get("symptoms", {}) or {}
    # Surface only the symptoms that actually stood out (score >= 2) for Ellie to reflect on.
    standout = [k.replace("_", " ") for k, v in symptoms.items() if (v or {}).get("score", 0) >= 2]
    standout_str = ", ".join(standout) if standout else "none in particular"

    filled = RESPONSE_PROMPT
    filled = filled.replace("{{HISTORY}}", history or "(this is the start of the conversation)")
    filled = filled.replace("{{LEVEL}}", str(assessment.get("level", 1)))
    filled = filled.replace("{{SEVERITY}}", str(assessment.get("severity", "Minimal")))
    filled = filled.replace("{{SYMPTOMS}}", standout_str)
    filled = filled.replace("{{CRISIS}}", str(assessment.get("crisis", False)))
    filled = filled.replace("{{USER_MESSAGE}}", user_message)
    return filled


# --------------------------------------------------------------------------------------------------
# Optional Groq helpers. Require:  pip install groq   and   GROQ_API_KEY in the environment.
# --------------------------------------------------------------------------------------------------

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def _groq_client():
    from groq import Groq  # imported lazily so the module loads without groq installed
    return Groq(api_key=os.getenv("GROQ_API_KEY"))


def score_with_groq(conversation: str) -> dict:
    """Run the scoring prompt through Groq and return the parsed JSON assessment."""
    client = _groq_client()
    resp = client.chat.completions.create(
        model=GROQ_MODEL,
        temperature=0.2,  # low: scoring should be stable, not creative
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": build_scoring_prompt(conversation)}],
    )
    return json.loads(resp.choices[0].message.content)


def reply_with_groq(user_message: str, assessment: dict, history: str = "") -> str:
    """Run the response prompt through Groq and return Ellie's reply text."""
    client = _groq_client()
    resp = client.chat.completions.create(
        model=GROQ_MODEL,
        temperature=0.7,  # warmer: the reply should feel human
        messages=[{"role": "user", "content": build_response_prompt(user_message, assessment, history)}],
    )
    return resp.choices[0].message.content.strip()
