# import os, datetime, pandas as pd, re, smtplib, ssl
# from modules.phq8_analyzer import PHQ8Analyzer
# from modules.cbt_empathy_api import EmpathyEvaluator
# from modules.authentication_module import login_user, register_user
# from modules.model_loader import load_all_models

# BASE_DIR = '/content/drive/MyDrive/CBT_Counsellor_Project'
# CHAT_MEMORY = f'{BASE_DIR}/chat_memory'
# os.makedirs(CHAT_MEMORY, exist_ok=True)
# models = load_all_models()
# phq_analyzer = PHQ8Analyzer(f'{BASE_DIR}/models/final_model')
# empathy_evaluator = EmpathyEvaluator(f'{BASE_DIR}/models/roberta_empathy_final')
# ALERTS_CSV = f'{CHAT_MEMORY}/alerts.csv'
# MODERATE_THRESHOLD = 10

# def parse_total(phq_text):
#     if not phq_text: return None
#     m = re.search(r'Total[: ]\\s*(\\d{1,2})', phq_text)
#     if m:
#         try: return int(m.group(1))
#         except: return None
#     nums = re.findall(r'\\b(\\d{1,2})\\b', phq_text)
#     return max(map(int, nums)) if nums else None

# def send_mail(sub, body):
#     s = os.environ.get('ALERT_SMTP_SERVER'); p = os.environ.get('ALERT_SMTP_PORT')
#     u = os.environ.get('ALERT_SMTP_USER'); pw = os.environ.get('ALERT_SMTP_PASS')
#     to = os.environ.get('ALERT_EMAIL_TO')
#     if not all([s, p, u, pw, to]): return None
#     try:
#         ctx = ssl.create_default_context()
#         with smtplib.SMTP(s, int(p)) as srv:
#             srv.starttls(context=ctx)
#             srv.login(u, pw)
#             srv.sendmail(u, to, f'Subject: {sub}\\n\\n{body}')
#             return True
#     except:
#         return False

# def alert(username, total, text):
#     ts = datetime.datetime.utcnow().isoformat()
#     row = {'timestamp': ts, 'username': username, 'phq_total': total, 'phq_text': text}
#     pd.DataFrame([row]).to_csv(ALERTS_CSV, mode='a', header=not os.path.exists(ALERTS_CSV), index=False)
#     sub = f'PHQ Alert: {username} total {total}'
#     body = f'Time: {ts}\\nUser: {username}\\nPHQ total: {total}\\n\\n{text}'
#     ok = send_mail(sub, body)
#     msg = 'alert recorded' if ok is None else ('email sent' if ok else 'email failed')
#     print(f'⚠️ ALERT: PHQ≥{MODERATE_THRESHOLD} -> {msg}')

# def append_log(f, u, b, p):
#     pd.DataFrame([{'timestamp': datetime.datetime.utcnow().isoformat(),
#         'user_input': u, 'bot_output': b, 'phq8_assessment': p}]).to_csv(
#         f, mode='a', header=not os.path.exists(f), index=False)

# def analyze_state(hist):
#     ctx = '\\n'.join([f"User: {h['user']}\\nBot: {h['bot']}" for h in hist[-6:]])
#     return phq_analyzer.detect_phq8(ctx)

# def summarize(username):
#     f = f'{CHAT_MEMORY}/{username}_session.csv'
#     if not os.path.exists(f): return None
#     d = pd.read_csv(f)
#     sc = [parse_total(x) for x in d.get('phq8_assessment', []) if isinstance(x, str)]
#     sc = [x for x in sc if x is not None]
#     if not sc: return None
#     avg = sum(sc) / len(sc)
#     sev = ('Minimal' if avg <= 4 else 'Mild' if avg <= 9 else 'Moderate' if avg <= 14
#            else 'Moderately Severe' if avg <= 19 else 'Severe')
#     s = {'username': username,
#          'session_date': datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
#          'entries': len(sc),
#          'average_phq8_score': round(avg, 2),
#          'depression_level': sev}
#     path = f'{CHAT_MEMORY}/phq8_summary.csv'
#     pd.DataFrame([s]).to_csv(path, mode='a', header=not os.path.exists(path), index=False)
#     return s

# def chat_session(username):
#     f = f'{CHAT_MEMORY}/{username}_session.csv'
#     h = []
#     print(f'\\nStarting session for {username}. Type "exit" to stop.\\n')
#     while True:
#         u = input('User: ')
#         if u.lower() in ['exit', 'quit']:
#             print('\\n🧾 Generating session summary...\\n')
#             s = summarize(username)
#             if s:
#                 print('Session Summary:')
#                 for k, v in s.items(): print(f'  {k}: {v}')
#             else: print('No PHQ data.')
#             print('\\nCounsellor: Take care, see you soon.\\n')
#             break
#         b = 'I understand. Can you tell me more about that?'
#         e_label, e_conf = empathy_evaluator.get_empathy_score(u)
#         if e_label == 1: b = 'That sounds really tough, I\'m here to listen.'
#         elif e_label == 2: b = 'I can sense how strongly you feel about this.'
#         print(f'Counsellor: {b}')
#         h.append({'user': u, 'bot': b})
#         p = analyze_state(h)
#         print(f'\\n🧠 PHQ-8 Analysis: {p}\\n')
#         append_log(f, u, b, p)
#         t = parse_total(p)
#         if t and t >= MODERATE_THRESHOLD:
#             alert(username, t, p)
import os
import sys
import datetime
import pandas as pd
import re

# Add current directory to path for imports
# Handle both script execution and interactive environments (IPython/Jupyter)
try:
    _file_path = os.path.abspath(__file__)
except NameError:
    # __file__ is not defined in IPython/Jupyter, use current working directory
    _file_path = os.path.join(os.getcwd(), 'memory_chatbot.py')
    if not os.path.exists(_file_path):
        _file_path = os.path.join(os.getcwd(), 'file', 'memory_chatbot.py')

_file_dir = os.path.dirname(_file_path)
sys.path.insert(0, _file_dir)

from phq8_analyzer import PHQ8Analyzer
from empathy_service import analyze_empathy
from authentication_module import login_user, register_user
from model_loader import load_all_models

# Use local paths instead of Colab paths
BASE_DIR = os.path.join(os.path.dirname(os.path.dirname(_file_path)), "data")
CHAT_MEMORY = os.path.join(BASE_DIR, "chat_memory")
os.makedirs(CHAT_MEMORY, exist_ok=True)

# Load models - use detect folder for PHQ-8 model
detect_model_path = os.path.join(os.path.dirname(os.path.dirname(_file_path)), "detect")
if os.path.exists(detect_model_path):
    phq_analyzer = PHQ8Analyzer(detect_model_path)
else:
    print(f"⚠️  Warning: Detection model not found at {detect_model_path}")
    phq_analyzer = None

def parse_total(phq_text):
    """Extract PHQ total score from model output text."""
    if not phq_text:
        return None
    m = re.search(r'Total[: ]\s*(\d{1,2})', phq_text)
    if m:
        try:
            return int(m.group(1))
        except Exception:
            return None
    nums = re.findall(r'\b(\d{1,2})\b', phq_text)
    return max(map(int, nums)) if nums else None


def append_log(f, u, b, p, empathy):
    """Save conversation log entry to CSV."""
    pd.DataFrame([{
        'timestamp': datetime.datetime.utcnow().isoformat(),
        'user_input': u,
        'bot_output': b,
        'empathy_label': empathy["label"],
        'empathy_confidence': empathy["confidence"],
        'phq8_assessment': p
    }]).to_csv(f, mode='a', header=not os.path.exists(f), index=False)


def analyze_state(hist, phq_analyzer_instance=None):
    """Analyze conversation context using PHQ-8 model."""
    ctx = '\n'.join([f"User: {h['user']}\nBot: {h['bot']}" for h in hist[-6:]])
    analyzer = phq_analyzer_instance if phq_analyzer_instance is not None else phq_analyzer
    if analyzer is None:
        return "PHQ-8 analysis unavailable"
    return analyzer.detect_phq8(ctx)


def summarize(username):
    """Summarize session and save PHQ-8 results."""
    f = f'{CHAT_MEMORY}/{username}_session.csv'
    if not os.path.exists(f):
        return None
    d = pd.read_csv(f)
    sc = [parse_total(x) for x in d.get('phq8_assessment', []) if isinstance(x, str)]
    sc = [x for x in sc if x is not None]
    if not sc:
        return None
    avg = sum(sc) / len(sc)
    sev = (
        'Minimal' if avg <= 4 else
        'Mild' if avg <= 9 else
        'Moderate' if avg <= 14 else
        'Moderately Severe' if avg <= 19 else
        'Severe'
    )
    s = {
        'username': username,
        'session_date': datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
        'entries': len(sc),
        'average_phq8_score': round(avg, 2),
        'depression_level': sev
    }
    path = f'{CHAT_MEMORY}/phq8_summary.csv'
    pd.DataFrame([s]).to_csv(path, mode='a', header=not os.path.exists(path), index=False)
    return s


class MemoryManager:
    """Manages chat memory and session data"""
    def __init__(self, chat_memory_dir):
        self.chat_memory_dir = chat_memory_dir
        os.makedirs(chat_memory_dir, exist_ok=True)


# Export for easy importing
__all__ = ['MemoryManager', 'chat_session', 'parse_total', 'analyze_state', 'summarize', 'append_log']


def chat_session(username, mistral_pipe=None, phq_analyzer_instance=None):
    """Run the interactive CBT counselor chat using Mistral 7B."""
    # Use provided phq_analyzer or fall back to module-level one
    active_phq_analyzer = phq_analyzer_instance if phq_analyzer_instance is not None else phq_analyzer
    
    if active_phq_analyzer is None:
        print("⚠️  Warning: PHQ-8 Analyzer not loaded. Session will continue without PHQ-8 analysis.")
        print("   Responses will still be generated, but depression assessment will be skipped.\n")
    
    f = os.path.join(CHAT_MEMORY, f'{username}_session.csv')
    h = []
    print(f'\nStarting session for {username}. Type "exit" to stop.\n')
    
    # Build conversation history for context
    conversation_context = ""

    while True:
        try:
            u = input('User: ')
        except (EOFError, KeyboardInterrupt):
            print('\n\nSession interrupted.')
            break
            
        if u.lower() in ['exit', 'quit']:
            print('\n🧾 Generating session summary...\n')
            s = summarize(username)
            if s:
                print('Session Summary:')
                for k, v in s.items():
                    print(f'  {k}: {v}')
            else:
                print('No PHQ data found.')
            print('\nCounsellor: Take care, see you soon. 💚\n')
            break

        # --- Step 1: Generate counselor response using Mistral 7B ---
        if mistral_pipe is not None:
            try:
                # Build prompt for Mistral
                prompt = f"""<s>[INST] You are a professional CBT (Cognitive Behavioral Therapy) counselor. 
Be empathetic, warm, and supportive. Respond naturally in 2-3 sentences.
Ask thoughtful questions to understand the user's feelings and thoughts.
Focus on helping them explore their emotions and cognitive patterns.

Conversation so far:
{conversation_context}

User: {u}
Counselor: [/INST]"""
                
                # Generate response using Mistral
                outputs = mistral_pipe(
                    prompt,
                    max_new_tokens=150,
                    temperature=0.7,
                    top_p=0.9,
                    do_sample=True,
                    return_full_text=False
                )
                
                raw_response = outputs[0]['generated_text'].strip()
                # Clean up response (remove any extra tokens or formatting)
                raw_response = raw_response.split('\n')[0].strip()
                if not raw_response:
                    raw_response = "I understand. Can you tell me more about how you're feeling?"
                    
            except Exception as e:
                print(f"⚠️  Mistral generation error: {e}")
                # Fallback to simple responses
                if "tired" in u.lower():
                    raw_response = "You should try getting some rest and see how you feel."
                else:
                    raw_response = "I understand, it can be hard to go through things like this."
        else:
            # Fallback if Mistral is not available
            if "tired" in u.lower():
                raw_response = "You should try getting some rest and see how you feel."
            else:
                raw_response = "I understand, it can be hard to go through things like this."

        # --- Step 2: Pass through empathy service (Gemini rewriting) ---
        try:
            empathy = analyze_empathy(raw_response)
            final_response = empathy.get("rewritten", raw_response)
        except Exception as e:
            print(f"⚠️  Empathy service error: {e}")
            final_response = raw_response
            empathy = {"label": "unknown", "confidence": 0.0}

        # --- Step 3: Display final response ---
        print(f'Counsellor: {final_response}')

        # --- Step 4: Update conversation context ---
        conversation_context += f"\nUser: {u}\nCounselor: {final_response}"
        # Keep only last 6 exchanges for context
        lines = conversation_context.split('\n')
        if len(lines) > 12:  # 6 exchanges * 2 lines each
            conversation_context = '\n'.join(lines[-12:])

        # --- Step 5: PHQ-8 analysis based on history ---
        h.append({'user': u, 'bot': final_response})
        try:
            if active_phq_analyzer is not None:
                p = analyze_state(h, active_phq_analyzer)
                print(f'\n🧠 PHQ-8 Analysis: {p}\n')
            else:
                p = "Analysis unavailable - PHQ-8 analyzer not loaded"
        except Exception as e:
            print(f"⚠️  PHQ-8 analysis error: {e}")
            p = "Analysis unavailable"

        # --- Step 6: Log everything ---
        try:
            append_log(f, u, final_response, p, empathy)
        except Exception as e:
            print(f"⚠️  Logging error: {e}")
