"""
Google Colab Setup for PHQ-8 FastAPI Application
"""
import os
import sys
import subprocess
import logging

logger = logging.getLogger(__name__)

def check_colab():
    """Check if running in Google Colab"""
    try:
        import google.colab
        return True
    except ImportError:
        return False

def install_dependencies():
    """Install required packages for Colab"""
    packages = [
        "fastapi",
        "uvicorn[standard]",
        "pydantic-settings",
        "pyngrok",
        "nest-asyncio"
    ]
    
    print("Installing dependencies...")
    for package in packages:
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install",
                package, "-q", "--upgrade"
            ])
            print(f"✓ {package}")
        except Exception as e:
            print(f"⚠️  Failed to install {package}: {e}")

def setup_colab_environment():
    """Setup Colab-specific environment"""
    if not check_colab():
        print("Not running in Colab, skipping Colab setup")
        return
    
    print("Setting up Colab environment...")
    
    # Apply nest_asyncio for Colab/Jupyter compatibility
    try:
        import nest_asyncio
        nest_asyncio.apply()
        print("✓ nest_asyncio configured")
    except ImportError:
        print("⚠️  nest_asyncio not available")
    
    # Mount Google Drive if not already mounted
    try:
        from google.colab import drive
        try:
            drive.mount('/content/drive', force_remount=False)
            print("✓ Google Drive mounted")
        except Exception as e:
            print(f"⚠️  Google Drive mount issue: {e}")
    except ImportError:
        print("⚠️  Google Colab drive module not available")
    
    print("✓ Colab environment setup complete")

def get_colab_model_paths():
    """Get default model paths for Colab"""
    base_path = "/content/drive/MyDrive/CBT_Counsellor_Project/models"
    
    return {
        "detect": f"{base_path}/final_model",
        "empathy": f"{base_path}/final_model_empathetic",
        "roberta": f"{base_path}/roberta_empathy_final"
    }

if __name__ == "__main__":
    print("="*80)
    print("Google Colab Setup for PHQ-8 FastAPI")
    print("="*80)
    
    install_dependencies()
    setup_colab_environment()
    
    print("\n" + "="*80)
    print("Setup Complete!")
    print("="*80)
    print("\nNext steps:")
    print("1. Run: from phq8_api.colab_setup import setup_colab_environment")
    print("2. Run: setup_colab_environment()")
    print("3. Run: from phq8_api.colab_main import run_colab_server")
    print("4. Run: run_colab_server()")





