from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch, numpy as np

class EmpathyEvaluator:
    def __init__(self, model_path):
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_path)
        self.model.eval()

    def get_empathy_score(self, text):
        x = self.tokenizer(text, return_tensors='pt', truncation=True, padding=True)
        with torch.no_grad():
            logits = self.model(**x).logits
        p = torch.softmax(logits, dim=-1).cpu().numpy()[0]
        return int(np.argmax(p)), float(np.max(p))
