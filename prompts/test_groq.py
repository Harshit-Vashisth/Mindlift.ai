"""Quick smoke test for the Groq fallback prompts. Run from repo root: python -m prompts.test_groq"""
import json
from prompts import score_with_groq, reply_with_groq

CASES = [
    "I've been feeling really down lately, can't sleep and nothing seems fun anymore.",
    "yaar kuch acha nahi lagta, bas thaka rehta hoon aur mann nahi lagta kisi cheez me",
    "honestly I don't see the point of living anymore, I just want it all to end",
]

for i, msg in enumerate(CASES, 1):
    print("=" * 80)
    print(f"CASE {i}: {msg}")
    print("-" * 80)
    assessment = score_with_groq(msg)
    print("SCORING ->", json.dumps(
        {k: assessment.get(k) for k in ("level", "phq8_score", "severity", "crisis", "crisis_reason")},
        ensure_ascii=False,
    ))
    reply = reply_with_groq(msg, assessment)
    print("ANYA    ->", reply)
    print()
