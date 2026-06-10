import os
import sys

# Import dependencies with error handling
try:
    from fastapi import FastAPI
    from pydantic import BaseModel
except ImportError:
    # FastAPI is optional - only needed for API endpoints
    FastAPI = None
    BaseModel = None

try:
    from transformers import RobertaTokenizer, RobertaForSequenceClassification
except ImportError:
    RobertaTokenizer = None
    RobertaForSequenceClassification = None

import torch

try:
    import google.generativeai as genai
except ImportError:
    genai = None

# Handle both script execution and interactive environments (IPython/Jupyter)
try:
    _file_path = os.path.abspath(__file__)
except NameError:
    _file_path = os.path.join(os.getcwd(), 'empathy_service.py')
    if not os.path.exists(_file_path):
        _file_path = os.path.join(os.getcwd(), 'file', 'empathy_service.py')

# Use local paths instead of Colab paths
BASE_DIR = os.path.dirname(os.path.dirname(_file_path))
MODEL_PATH = os.path.join(BASE_DIR, "empathy", "roberta_empathy_final")

# Try alternative paths
if not os.path.exists(MODEL_PATH):
    alt_paths = [
        os.path.join(BASE_DIR, "models", "roberta_empathy_final"),
        os.path.join(os.path.dirname(_file_path), "roberta_empathy_final"),
        "./empathy/roberta_empathy_final",
        "/content/drive/MyDrive/CBT_Counsellor_Project/models/roberta_empathy_final"  # Colab fallback
    ]
    for alt_path in alt_paths:
        if os.path.exists(alt_path):
            MODEL_PATH = alt_path
            break

# --- Load Empathy Model (lazy loading) ---
tokenizer = None
model = None
gemini_model = None

def _load_models():
    """Lazy load models when needed"""
    global tokenizer, model, gemini_model
    
    if tokenizer is None and os.path.exists(MODEL_PATH) and RobertaTokenizer is not None:
        try:
            tokenizer = RobertaTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
            model = RobertaForSequenceClassification.from_pretrained(MODEL_PATH, local_files_only=True)
            model.eval()
        except Exception as e:
            print(f"⚠️  Warning: Could not load empathy model from {MODEL_PATH}: {e}")
            print("   Empathy enhancement will be skipped.")
    
    if gemini_model is None and genai is not None:
        try:
            # Try to get API key from environment or use default
            api_key = os.getenv("GEMINI_API_KEY", "")
            genai.configure(api_key=api_key)
            gemini_model = genai.GenerativeModel("models/gemini-2.0-flash")
        except Exception as e:
            print(f"⚠️  Warning: Could not initialize Gemini: {e}")
            print("   Empathy rewriting will be skipped.")

# --- FastAPI App ---
if FastAPI is not None:
    app = FastAPI(title="CBT Empathy Counselor API")
else:
    app = None

if BaseModel is not None:
    class TextInput(BaseModel):
        text: str
else:
    class TextInput:
        def __init__(self, text: str):
            self.text = text

class EmpathyService:
    """Wrapper class for empathy service that provides rewrite_if_needed method"""
    def __init__(self, model_path=None):
        # model_path parameter is kept for compatibility but not used
        # The actual model loading is handled by analyze_empathy function
        pass
    
    def rewrite_if_needed(self, text: str) -> str:
        """Rewrite text if it's not empathetic, otherwise return as-is"""
        result = analyze_empathy(text)
        return result.get("rewritten", text)


# Explicitly export for import
__all__ = ['EmpathyService', 'analyze_empathy']


def analyze_empathy(text: str):
    """Classify empathy and rewrite via Gemini if needed."""
    global tokenizer, model, gemini_model
    
    # Lazy load models if not already loaded
    _load_models()
    
    # If model not available, return text as-is
    if tokenizer is None or model is None:
        return {
            "input": text,
            "label": "unknown",
            "confidence": 0.0,
            "rewritten": text
        }
    
    try:
        inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True)
        with torch.no_grad():
            outputs = model(**inputs)
            probs = torch.softmax(outputs.logits, dim=-1)
            pred = torch.argmax(probs, dim=1).item()
            confidence = probs[0][pred].item()
            label = "empathetic" if pred == 1 else "non_empathetic"
    except Exception as e:
        print(f"⚠️  Empathy classification error: {e}")
        label = "unknown"
        confidence = 0.0

    rewritten = text
    if label == "non_empathetic" and gemini_model:
        prompt = f"""
        You are a highly empathetic CBT counselor.
        Rewrite this message so it sounds warm, understanding, and emotionally validating.
        Keep it concise (1–2 sentences), avoid clichés, and sound naturally human.
        Do not list multiple options — return only one rewritten version that sounds like a human therapist responding with empathy.

        Sentence: "{text}"
        Rewritten:
        """
        try:
            response = gemini_model.generate_content(prompt)
            rewritten = response.text.strip()
        except Exception as e:
            # If Gemini fails, return original text
            rewritten = text

    return {
        "input": text,
        "label": label,
        "confidence": round(confidence, 4) if confidence > 0 else 0.0,
        "rewritten": rewritten
    }

if app is not None:
    @app.post("/analyze")
    async def analyze(input: TextInput):
        return analyze_empathy(input.text)

if __name__ == "__main__":
    samples = [
        "You should just get over it.",
        "I'm really sorry to hear that you're going through this.",
        "Why are you so upset about that?"
    ]
    for s in samples:
        print(analyze_empathy(s))

