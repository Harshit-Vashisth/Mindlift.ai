

# def load_all_models():
#     models = {}
#     models['phq8_model'] = AutoModelForCausalLM.from_pretrained(
#         BASE_PATH + 'final_model',
#         device_map='auto',
#         torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
#     )
#     models['phq8_tokenizer'] = AutoTokenizer.from_pretrained(BASE_PATH + 'final_model')
#     models['empathy_model'] = AutoModel.from_pretrained(BASE_PATH + 'roberta_empathy_final')
#     models['embedder_model'] = AutoModel.from_pretrained(BASE_PATH + 'all-MiniLM-L6-v2')
#     return models
import os
import sys

# Quantization setting - MUST be defined BEFORE any imports to avoid bitsandbytes issues
# Set to False to disable quantization and avoid bitsandbytes issues (RECOMMENDED for Colab)
USE_4BIT = False  # Disabled by default to avoid bitsandbytes compatibility issues
# USE_4BIT = True  # Only enable if bitsandbytes is working properly

# CRITICAL: Set environment variables BEFORE importing transformers
# This prevents transformers from auto-detecting and trying to use bitsandbytes
if not USE_4BIT:
    os.environ['BITSANDBYTES_NOWELCOME'] = '1'
    # Prevent any automatic quantization detection
    os.environ['DISABLE_BITSANDBYTES_AUTO'] = '1'

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoModel, pipeline

# Check if running in Colab
try:
    import google.colab
    IN_COLAB = True
except ImportError:
    IN_COLAB = False

# Import BitsAndBytesConfig only if quantization is enabled
BitsAndBytesConfig = None
if USE_4BIT:
    try:
        from transformers import BitsAndBytesConfig
    except ImportError:
        print("⚠️  Warning: BitsAndBytesConfig not available, quantization disabled")
        USE_4BIT = False
    
    # Auto-upgrade bitsandbytes in Colab if quantization is enabled
    if IN_COLAB and USE_4BIT:
        print("Checking bitsandbytes version...")
        try:
            import bitsandbytes as bnb
            print(f"   Found bitsandbytes version: {bnb.__version__}")
        except ImportError:
            print("   bitsandbytes not found, installing...")
            import subprocess
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-U", "bitsandbytes", "-q"])
        except Exception as e:
            print(f"   ⚠️  bitsandbytes check failed: {e}")
            print("   Upgrading bitsandbytes...")
            import subprocess
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-U", "bitsandbytes", "-q"])

# Use local paths - check for models in detect folder or models folder
# Handle both script execution and interactive environments (IPython/Jupyter)
try:
    _file_path = os.path.abspath(__file__)
except NameError:
    # __file__ is not defined in IPython/Jupyter, use current working directory
    _file_path = os.path.join(os.getcwd(), 'model_loader.py')
    if not os.path.exists(_file_path):
        _file_path = os.path.join(os.getcwd(), 'file', 'model_loader.py')

BASE_DIR = os.path.dirname(os.path.dirname(_file_path))
BASE_PATH = os.path.join(BASE_DIR, 'models')
if not os.path.exists(BASE_PATH):
    BASE_PATH = os.path.join(BASE_DIR, 'detect')  # Fallback to detect folder
BASE_PATH = BASE_PATH + os.sep  # Ensure trailing separator

# Mistral 7B model name from Hugging Face (same as finetuning.py)
MISTRAL_MODEL_NAME = "mistralai/Mistral-7B-Instruct-v0.3"

def load_all_models():
    """Load all models including Mistral 7B from Hugging Face"""
    models = {}
    
    print("Loading Mistral 7B from Hugging Face...")
    
    # Check if CUDA is available
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")
    
    # Clear GPU memory before loading (same as finetuning.py)
    if torch.cuda.is_available():
        import gc
        gc.collect()
        torch.cuda.empty_cache()
        print("   ✓ Cleared GPU memory cache")
    
    # Configure quantization for memory efficiency (only if enabled and bitsandbytes works)
    # IMPORTANT: Force quantization to None if USE_4BIT is False
    quant_config = None
    
    # Explicitly disable quantization if USE_4BIT is False
    if not USE_4BIT:
        print("   Quantization disabled (USE_4BIT = False) - loading without quantization")
        quant_config = None
    elif USE_4BIT and device == "cuda" and BitsAndBytesConfig is not None:
        try:
            # Test if bitsandbytes actually works
            import bitsandbytes as bnb
            # Try to use it
            quant_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type="nf4"
            )
            print("   ✓ Quantization config ready")
        except Exception as e:
            print(f"⚠️  BitsAndBytesConfig failed: {e}")
            print("   Will load without quantization")
            quant_config = None
            USE_4BIT = False  # Disable quantization for this session
    else:
        if device != "cuda":
            print("   Quantization requires CUDA")
        quant_config = None
    
    # CRITICAL: Ensure quant_config is None to prevent any quantization attempts
    if not USE_4BIT:
        quant_config = None
    
    try:
        # Load Mistral 7B tokenizer
        print("Loading Mistral tokenizer...")
        try:
            mistral_tokenizer = AutoTokenizer.from_pretrained(
                MISTRAL_MODEL_NAME,
                trust_remote_code=True
            )
            print("✓ Tokenizer loaded")
        except Exception as e:
            print(f"❌ Error loading tokenizer: {e}")
            import traceback
            traceback.print_exc()
            raise
        
        # Set pad token if not exists
        if mistral_tokenizer.pad_token is None:
            mistral_tokenizer.pad_token = mistral_tokenizer.eos_token
        
        # Load Mistral 7B model
        print("Loading Mistral 7B model (this may take a few minutes)...")
        print(f"   Model: {MISTRAL_MODEL_NAME}")
        print(f"   Device: {device}")
        print(f"   Quantization: {'4-bit' if quant_config and device == 'cuda' else 'None'}")
        
        try:
            # CRITICAL: Only use quantization if explicitly enabled AND quant_config is set
            # Otherwise, load without quantization (same as finetuning.py)
            if USE_4BIT and quant_config is not None and device == "cuda":
                print("   Using 4-bit quantization...")
                mistral_model = AutoModelForCausalLM.from_pretrained(
                    MISTRAL_MODEL_NAME,
                    device_map="auto",
                    quantization_config=quant_config,
                    trust_remote_code=True,
                    dtype=torch.float16,
                    low_cpu_mem_usage=True
                )
                mistral_model.config.use_cache = False
                mistral_model.config.pretraining_tp = 1
            else:
                # Load WITHOUT quantization (default behavior, same as finetuning.py)
                print("   Loading WITHOUT quantization (USE_4BIT = False)...")
                if device == "cpu":
                    print("   ⚠️  Warning: Loading on CPU - this will be slow and memory-intensive!")
                    print("   Consider using GPU runtime in Colab for better performance.")
                
                # Use same loading approach as finetuning.py - NO quantization_config parameter
                # If transformers tries to auto-detect bitsandbytes, catch and handle that error
                try:
                    mistral_model = AutoModelForCausalLM.from_pretrained(
                        MISTRAL_MODEL_NAME,
                        device_map="auto" if device == "cuda" else None,
                        trust_remote_code=True,
                        dtype=torch.float16 if device == "cuda" else torch.float32,
                        low_cpu_mem_usage=True
                        # NOTE: Explicitly NOT passing quantization_config to ensure no quantization
                    )
                except (ValueError, RuntimeError) as e:
                    error_str = str(e).lower()
                    if "bitsandbytes" in error_str or "quantization" in error_str:
                        print(f"   ⚠️  Transformers detected bitsandbytes: {e}")
                        print("   Attempting to load with explicit quantization=False...")
                        # Try to explicitly disable quantization by temporarily hiding bitsandbytes
                        import sys
                        original_modules = sys.modules.copy()
                        # Temporarily remove bitsandbytes from modules if present
                        if 'bitsandbytes' in sys.modules:
                            del sys.modules['bitsandbytes']
                        if 'bitsandbytes.cuda_setup' in sys.modules:
                            del sys.modules['bitsandbytes.cuda_setup']
                        
                        try:
                            mistral_model = AutoModelForCausalLM.from_pretrained(
                                MISTRAL_MODEL_NAME,
                                device_map="auto" if device == "cuda" else None,
                                trust_remote_code=True,
                                dtype=torch.float16 if device == "cuda" else torch.float32,
                                low_cpu_mem_usage=True
                            )
                        finally:
                            # Restore modules
                            sys.modules.update(original_modules)
                    else:
                        raise
                
                # Apply same config as finetuning.py
                mistral_model.config.use_cache = False
                mistral_model.config.pretraining_tp = 1
                
                if device == "cpu":
                    mistral_model = mistral_model.to(device)
            
            print("✓ Model loaded")
        except Exception as e:
            error_str = str(e).lower()
            if "bitsandbytes" in error_str and "requires" in error_str and "latest version" in error_str:
                # Transformers detected bitsandbytes but it's outdated
                print(f"❌ Error: {e}")
                print("\n   Transformers detected bitsandbytes but version is incompatible.")
                print("   Attempting to upgrade bitsandbytes and retry...")
                
                # Upgrade bitsandbytes in Colab
                if IN_COLAB:
                    try:
                        import subprocess
                        print("   Upgrading bitsandbytes...")
                        subprocess.check_call([
                            sys.executable, "-m", "pip", "install", 
                            "-U", "bitsandbytes", "-q", "--no-cache-dir"
                        ])
                        print("   ✓ bitsandbytes upgraded")
                        print("   Retrying model load...")
                        
                        # Retry loading (still without quantization)
                        mistral_model = AutoModelForCausalLM.from_pretrained(
                            MISTRAL_MODEL_NAME,
                            device_map="auto" if device == "cuda" else None,
                            trust_remote_code=True,
                            dtype=torch.float16 if device == "cuda" else torch.float32,
                            low_cpu_mem_usage=True
                        )
                        mistral_model.config.use_cache = False
                        mistral_model.config.pretraining_tp = 1
                        print("✓ Model loaded successfully after bitsandbytes upgrade")
                    except Exception as e2:
                        print(f"   ⚠️  Upgrade/retry failed: {e2}")
                        print("   Trying to load without bitsandbytes detection...")
                        # Final fallback: temporarily hide bitsandbytes
                        import sys
                        bitsandbytes_modules = [k for k in list(sys.modules.keys()) if 'bitsandbytes' in k]
                        for mod in bitsandbytes_modules:
                            del sys.modules[mod]
                        
                        mistral_model = AutoModelForCausalLM.from_pretrained(
                            MISTRAL_MODEL_NAME,
                            device_map="auto" if device == "cuda" else None,
                            trust_remote_code=True,
                            dtype=torch.float16 if device == "cuda" else torch.float32,
                            low_cpu_mem_usage=True
                        )
                        mistral_model.config.use_cache = False
                        mistral_model.config.pretraining_tp = 1
                        print("✓ Model loaded successfully (bitsandbytes hidden)")
                else:
                    # Not in Colab, just try to hide bitsandbytes
                    print("   Trying to load without bitsandbytes detection...")
                    import sys
                    bitsandbytes_modules = [k for k in list(sys.modules.keys()) if 'bitsandbytes' in k]
                    for mod in bitsandbytes_modules:
                        del sys.modules[mod]
                    
                    mistral_model = AutoModelForCausalLM.from_pretrained(
                        MISTRAL_MODEL_NAME,
                        device_map="auto" if device == "cuda" else None,
                        trust_remote_code=True,
                        dtype=torch.float16 if device == "cuda" else torch.float32,
                        low_cpu_mem_usage=True
                    )
                    mistral_model.config.use_cache = False
                    mistral_model.config.pretraining_tp = 1
                    print("✓ Model loaded successfully")
            elif "bitsandbytes" in error_str:
                print(f"❌ Error loading model (bitsandbytes issue): {e}")
                print("\n   Attempting workaround: Loading without bitsandbytes...")
                # Final fallback: try to load without any quantization hints
                try:
                    # Temporarily disable bitsandbytes
                    import sys
                    bitsandbytes_modules = [k for k in list(sys.modules.keys()) if 'bitsandbytes' in k]
                    for mod in bitsandbytes_modules:
                        del sys.modules[mod]
                    
                    mistral_model = AutoModelForCausalLM.from_pretrained(
                        MISTRAL_MODEL_NAME,
                        device_map="auto" if device == "cuda" else None,
                        trust_remote_code=True,
                        dtype=torch.float16 if device == "cuda" else torch.float32,
                        low_cpu_mem_usage=True
                    )
                    mistral_model.config.use_cache = False
                    mistral_model.config.pretraining_tp = 1
                    print("✓ Model loaded successfully (workaround succeeded)")
                except Exception as e2:
                    print(f"❌ Workaround also failed: {e2}")
                    import traceback
                    traceback.print_exc()
                    raise
            else:
                print(f"❌ Error loading model: {e}")
                import traceback
                traceback.print_exc()
                raise
        
        # Create pipeline for easy text generation
        print("Creating Mistral pipeline...")
        try:
            mistral_pipe = pipeline(
                "text-generation",
                model=mistral_model,
                tokenizer=mistral_tokenizer,
                device=0 if device == "cuda" else -1,
                dtype=torch.float16 if device == "cuda" else torch.float32,
                max_new_tokens=256,
                temperature=0.7,
                top_p=0.9,
                do_sample=True
            )
            print("✓ Pipeline created")
        except Exception as e:
            print(f"❌ Error creating pipeline: {e}")
            import traceback
            traceback.print_exc()
            raise
        
        models['mistral_tokenizer'] = mistral_tokenizer
        models['mistral_model'] = mistral_model
        models['mistral_pipe'] = mistral_pipe
        print("✓ Mistral 7B loaded successfully!")
        
    except Exception as e:
        print(f"\n❌ Error loading Mistral 7B: {e}")
        print("\nTroubleshooting:")
        print("1. Check internet connection (model downloads from Hugging Face)")
        print("2. Verify Hugging Face token if model is gated")
        print("3. Check available memory (model requires ~14GB)")
        print("4. In Colab: Ensure GPU runtime is enabled")
        print("5. Try restarting runtime if memory issues persist")
        print("\nFull error details:")
        import traceback
        traceback.print_exc()
        print("\n   Falling back to local models only...")
        models['mistral_pipe'] = None
    
    # Load PHQ-8 model (if available locally)
    local_model_path = os.path.join(BASE_PATH, 'final_model')
    if os.path.exists(local_model_path):
        try:
            print("Loading PHQ-8 model...")
            models['phq8_tokenizer'] = AutoTokenizer.from_pretrained(local_model_path)
            # Don't use quantization for PHQ-8 model (load without quantization)
            # Prevent transformers from auto-detecting bitsandbytes
            try:
                models['phq8_model'] = AutoModelForCausalLM.from_pretrained(
                    local_model_path,
                    device_map='auto' if device == "cuda" else None,
                    dtype=torch.float16 if device == "cuda" else torch.float32,
                    low_cpu_mem_usage=True
                )
                models['phq8_model'].config.use_cache = False
                print("✓ PHQ-8 model loaded!")
            except (ValueError, RuntimeError, ImportError) as e:
                error_str = str(e).lower()
                if "bitsandbytes" in error_str:
                    print(f"   ⚠️  Transformers detected bitsandbytes for PHQ-8: {e}")
                    print("   Attempting to load PHQ-8 without bitsandbytes...")
                    # Temporarily hide bitsandbytes
                    import sys
                    bitsandbytes_modules = [k for k in list(sys.modules.keys()) if 'bitsandbytes' in k]
                    for mod in bitsandbytes_modules:
                        del sys.modules[mod]
                    
                    models['phq8_model'] = AutoModelForCausalLM.from_pretrained(
                        local_model_path,
                        device_map='auto' if device == "cuda" else None,
                        dtype=torch.float16 if device == "cuda" else torch.float32,
                        low_cpu_mem_usage=True
                    )
                    models['phq8_model'].config.use_cache = False
                    print("✓ PHQ-8 model loaded (bitsandbytes hidden)!")
                else:
                    raise
        except Exception as e:
            print(f"⚠️  PHQ-8 model loading failed: {e}")
            import traceback
            traceback.print_exc()
    
    # Load empathy model (if available)
    empathy_path = os.path.join(BASE_PATH, 'roberta_empathy_final')
    if os.path.exists(empathy_path):
        try:
            print("Loading empathy model...")
            models['empathy_model'] = AutoModel.from_pretrained(empathy_path, local_files_only=True)
            print("✓ Empathy model loaded!")
        except Exception as e:
            print(f"⚠️  Empathy model loading failed: {e}")
    
    # Load embedder model (if available)
    embedder_path = os.path.join(BASE_PATH, 'all-MiniLM-L6-v2')
    if os.path.exists(embedder_path):
        try:
            print("Loading embedder model...")
            models['embedder_model'] = AutoModel.from_pretrained(embedder_path, local_files_only=True)
            print("✓ Embedder model loaded!")
        except Exception as e:
            print(f"⚠️  Embedder model loading failed: {e}")

    return models

