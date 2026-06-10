# from modules.authentication_module import register_user, login_user
# from modules.memory_chatbot import chat_session

# print("Welcome to CBT Counsellor\\n")
# choice = input("Do you have an account? (yes/no): ").strip().lower()

# if choice == "no":
#     username = input("Choose username: ")
#     password = input("Choose password: ")
#     print(register_user(username, password))

# username = input("Enter username: ")
# password = input("Enter password: ")

# if "successful" in login_user(username, password):
#     chat_session(username)
# else:
#     print("Authentication failed.")
import os
from modules.authentication_module import login_user, register_user
from modules.model_loader import load_all_models
from modules.phq8_analyzer import PHQ8Analyzer
from modules.memory_chatbot import MemoryManager

# Import cbt_session with fallback
try:
    from modules.cbt_session import start_cbt_session
except ImportError:
    # Fallback: create a simple start_cbt_session function if import fails
    print("⚠️  Warning: Could not import start_cbt_session, creating fallback function...")
    try:
        from modules.cbt_session import CBTSession
        
        def start_cbt_session(username, models, phq_analyzer, empathy_service, memory_manager):
            """Start a CBT counseling session"""
            mistral_pipe = models.get('mistral_pipe')
            if mistral_pipe is None:
                print("❌ Error: Mistral pipeline not available. Cannot start session.")
                print("   Please ensure GPU runtime is enabled and sufficient memory is available.")
                return
            
            # Start with session 1
            try:
                session = CBTSession(
                    session_number=1,
                    mistral_pipe=mistral_pipe,
                    empathy_evaluator=empathy_service,
                    phq8_analyzer=phq_analyzer
                )
            except Exception as e:
                print(f"❌ Error creating CBT session: {e}")
                return
            
            print(f"\nWelcome, {username}! Starting your CBT counseling session.")
            print("Type 'exit' to end the session.\n")
            
            while True:
                try:
                    user_input = input("You: ").strip()
                    if user_input.lower() in ['exit', 'quit', 'end']:
                        print("\nThank you for your session today. Take care! 💚\n")
                        break
                    
                    if not user_input:
                        continue
                    
                    # Get response from CBT session
                    result = session.cbt_conversation(user_input)
                    if isinstance(result, tuple):
                        reply, phq8_output = result
                        print(f"\nCounselor: {reply}")
                        if phq8_output:
                            print(f"\n🧠 PHQ-8 Analysis: {phq8_output}\n")
                    else:
                        print(f"\nCounselor: {result}\n")
                        
                except (EOFError, KeyboardInterrupt):
                    print("\n\nSession interrupted. Take care! 💚\n")
                    break
                except Exception as e:
                    print(f"\n⚠️  Error: {e}\n")
                    print("Please try again or type 'exit' to end the session.\n")
    except ImportError:
        # If even CBTSession fails, create a minimal fallback
        print("⚠️  Warning: Could not import CBTSession, using minimal fallback...")
        
        def start_cbt_session(username, models, phq_analyzer, empathy_service, memory_manager):
            """Minimal fallback CBT session"""
            print(f"\nWelcome, {username}!")
            print("⚠️  CBT session functionality is limited. Please update modules/cbt_session.py")
            print("Type 'exit' to end the session.\n")
            
            while True:
                try:
                    user_input = input("You: ").strip()
                    if user_input.lower() in ['exit', 'quit', 'end']:
                        print("\nThank you for your session today. Take care! 💚\n")
                        break
                    
                    if not user_input:
                        continue
                    
                    # Simple fallback response
                    print(f"\nCounselor: I understand. Can you tell me more about that?\n")
                        
                except (EOFError, KeyboardInterrupt):
                    print("\n\nSession interrupted. Take care! 💚\n")
                    break
                except Exception as e:
                    print(f"\n⚠️  Error: {e}\n")

# Import empathy service with fallback
try:
    from modules.empathy_service import analyze_empathy, EmpathyService
except ImportError:
    # Fallback: create a simple EmpathyService wrapper if import fails
    print("⚠️  Warning: Could not import EmpathyService, creating fallback wrapper...")
    try:
        from modules.empathy_service import analyze_empathy
        
        class EmpathyService:
            """Fallback wrapper class for empathy service"""
            def __init__(self, model_path=None):
                pass
            
            def rewrite_if_needed(self, text: str) -> str:
                """Rewrite text if it's not empathetic, otherwise return as-is"""
                result = analyze_empathy(text)
                return result.get("rewritten", text)
    except ImportError:
        # If even analyze_empathy fails, create a minimal fallback
        print("⚠️  Warning: Could not import analyze_empathy, using minimal fallback...")
        
        def analyze_empathy(text: str):
            """Minimal fallback empathy analyzer"""
            return {
                "input": text,
                "label": "unknown",
                "confidence": 0.0,
                "rewritten": text
            }
        
        class EmpathyService:
            """Minimal fallback wrapper class"""
            def __init__(self, model_path=None):
                pass
            
            def rewrite_if_needed(self, text: str) -> str:
                """Return text as-is (no empathy processing)"""
                return text

BASE_DIR = "/content/drive/MyDrive/CBT_Counsellor_Project"
MODELS_DIR = f"{BASE_DIR}/models"
CHAT_MEMORY_DIR = f"{BASE_DIR}/chat_memory"

os.makedirs(CHAT_MEMORY_DIR, exist_ok=True)


def _simple_fallback_session(username, phq_analyzer, empathy_service):
    """Simple fallback CBT session that works without Mistral"""
    print(f"\nWelcome, {username}! Starting a simple counseling session.")
    print("Type 'exit' to end the session.\n")
    
    conversation_history = []
    
    while True:
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ['exit', 'quit', 'end']:
                print("\nThank you for your session today. Take care! 💚\n")
                break
            
            if not user_input:
                continue
            
            # Simple empathetic responses
            responses = [
                "I understand. Can you tell me more about how that makes you feel?",
                "That sounds difficult. What thoughts come up when you think about this?",
                "I hear you. How has this been affecting your daily life?",
                "Thank you for sharing that with me. What would you like to explore further?",
                "I can sense this is important to you. What do you think might help?",
            ]
            
            # Use empathy service if available to enhance response
            try:
                if hasattr(empathy_service, 'rewrite_if_needed'):
                    base_response = responses[len(conversation_history) % len(responses)]
                    response = empathy_service.rewrite_if_needed(base_response)
                else:
                    response = responses[len(conversation_history) % len(responses)]
            except:
                response = responses[len(conversation_history) % len(responses)]
            
            print(f"\nCounselor: {response}\n")
            
            # PHQ-8 analysis if available
            conversation_history.append({'user': user_input, 'bot': response})
            if phq_analyzer is not None:
                try:
                    context = '\n'.join([f"User: {h['user']}\nBot: {h['bot']}" for h in conversation_history[-6:]])
                    phq_result = phq_analyzer.detect_phq8(context)
                    print(f"🧠 PHQ-8 Analysis: {phq_result}\n")
                except Exception as e:
                    print(f"⚠️  PHQ-8 analysis skipped: {e}\n")
            
        except (EOFError, KeyboardInterrupt):
            print("\n\nSession interrupted. Take care! 💚\n")
            break
        except Exception as e:
            print(f"\n⚠️  Error: {e}\n")
            print("Please try again or type 'exit' to end the session.\n")

print("\n Welcome to the CBT Counseling System")
print("----------------------------------------")

while True:
    choice = input("\nDo you want to (login / register)? ").lower()

    if choice == "register":
        username = input("Choose a username: ").strip()
        password = input("Choose a password: ").strip()
        if register_user(username, password):
            print(" User registered successfully.")
        else:
            print(" Registration failed. Try a different username.")
        continue

    elif choice == "login":
        username = input("Username: ").strip()
        password = input("Password: ").strip()
        if login_user(username, password):
            print(f"\n Login successful. Welcome, {username}!\n")
            break
        else:
            print(" Incorrect username or password.")
    else:
        print("Please type 'login' or 'register'.")

print("\n Loading models... Please wait.\n")

models = load_all_models()
print(" Models loaded into memory.")

# Check what models are available
print("\n Checking available models...")
available_models = [key for key in models.keys() if models[key] is not None]
print(f" Available models: {', '.join(available_models) if available_models else 'None'}")

# Check if Mistral pipeline is available
mistral_pipe = models.get('mistral_pipe')
if mistral_pipe is None:
    print("\n⚠️  WARNING: Mistral pipeline not available!")
    print("   This may be due to:")
    print("   - Insufficient memory (model requires ~14GB)")
    print("   - Network issues downloading from Hugging Face")
    print("   - GPU runtime not enabled in Colab")
    print("\n   The session will use fallback responses instead.\n")

phq_analyzer = PHQ8Analyzer(f"{MODELS_DIR}/final_model")
print(" PHQ-8 Analyzer ready.")

empathy_service = EmpathyService(f"{MODELS_DIR}/roberta_empathy_final")
print(" Empathy Service ready.")

memory_manager = MemoryManager(CHAT_MEMORY_DIR)
print(" Memory system loaded.")

print("\n System Ready!")
print("-------------------------------")

# Only start session if Mistral is available, otherwise provide alternative
if mistral_pipe is None:
    print("\n⚠️  Cannot start full CBT session without Mistral model.")
    print("   Please ensure:")
    print("   1. GPU runtime is enabled in Colab (Runtime > Change runtime type > GPU)")
    print("   2. Sufficient memory is available (~14GB)")
    print("   3. Internet connection is working (for Hugging Face download)")
    print("\n   You can try restarting the runtime and running again.")
    print("   Or use the memory_chatbot module which has fallback functionality.\n")
    
    # Offer alternative: use memory_chatbot if available, or create simple fallback
    try:
        from modules.memory_chatbot import chat_session
        import inspect
        print("   Using memory_chatbot as alternative...\n")
        
        # Check if chat_session accepts phq_analyzer_instance parameter
        sig = inspect.signature(chat_session)
        if 'phq_analyzer_instance' in sig.parameters:
            # New version - pass phq_analyzer
            chat_session(username, mistral_pipe=None, phq_analyzer_instance=phq_analyzer)
        else:
            # Old version - try without phq_analyzer parameter
            print("   Note: Using older version of memory_chatbot (PHQ-8 may not work)\n")
            try:
                chat_session(username, mistral_pipe=None)
            except (TypeError, ValueError) as e:
                # If old version fails due to PHQ-8 check, use simple fallback
                if "PHQ-8" in str(e) or "phq_analyzer" in str(e).lower():
                    print("   Old version requires PHQ-8. Using simple fallback session instead...\n")
                    _simple_fallback_session(username, phq_analyzer, empathy_service)
                else:
                    # Try with just username
                    chat_session(username)
    except ImportError:
        print("   Alternative chatbot not available. Using simple fallback session...\n")
        _simple_fallback_session(username, phq_analyzer, empathy_service)
    except (ValueError, RuntimeError) as e:
        # Handle PHQ-8 related errors from old version
        if "PHQ-8" in str(e) or "phq_analyzer" in str(e).lower():
            print("   Old version requires PHQ-8. Using simple fallback session instead...\n")
            _simple_fallback_session(username, phq_analyzer, empathy_service)
        else:
            print(f"   Error starting alternative chatbot: {e}\n")
            print("   Using simple fallback session instead...\n")
            _simple_fallback_session(username, phq_analyzer, empathy_service)
    except Exception as e:
        print(f"   Error starting alternative chatbot: {e}\n")
        print("   Using simple fallback session instead...\n")
        _simple_fallback_session(username, phq_analyzer, empathy_service)


else:
    print("Starting CBT session...\n")
    start_cbt_session(
        username=username,
        models=models,
        phq_analyzer=phq_analyzer,
        empathy_service=empathy_service,
        memory_manager=memory_manager
    )

