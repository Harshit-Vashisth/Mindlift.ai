import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

class PHQ8Analyzer:
    def __init__(self, model_path, device='auto'):
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            device_map=device,
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
        )
        self.model.eval()

    def detect_phq8(self, conversation_text):
        prompt = f'''Analyze the following conversation and identify:
1. Which PHQ-8 symptoms are mentioned or implied
2. Assign PHQ-8 scores (0–3) for each symptom
3. Give an overall depression severity level

Conversation:
{conversation_text}

Return compact summary:
PHQ-8: <symptom: score>, Total: <score>, Level: <severity>'''
        x = self.tokenizer(prompt, return_tensors='pt', truncation=True).to(self.model.device)
        o = self.model.generate(
            **x, max_new_tokens=300, temperature=0.3, top_p=0.9, do_sample=False,
            pad_token_id=self.tokenizer.eos_token_id
        )
        t = self.tokenizer.decode(o[0], skip_special_tokens=True)
        return t.split('Level:')[-1].strip() if 'Level:' in t else t

