"""
Configuration settings for PHQ-8 API
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # API Settings
    app_name: str = "Smart PHQ-8 & Empathy System API"
    app_version: str = "1.0.0"
    debug: bool = False
    port: int = 8000
    host: str = "0.0.0.0"
    
    # Model Paths
    detect_model_path: Optional[str] = None
    empathy_model_path: Optional[str] = None
    roberta_model_path: Optional[str] = None
    
    # Ngrok Settings
    enable_ngrok: bool = True
    ngrok_authtoken: Optional[str] = None
    ngrok_region: str = "us"  # us, eu, ap, au, sa, jp, in
    
    # Gemini API (for CBT chatbot)
    gemini_api_key: Optional[str] = None
    
    # CORS
    allowed_origins: list = ["*"]
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()

# Auto-detect model paths if not set
def get_default_detect_path():
    """Get default detection model path"""
    if settings.detect_model_path and os.path.exists(settings.detect_model_path):
        return settings.detect_model_path
    
    # Check Colab path
    colab_path = "/content/drive/MyDrive/CBT_Counsellor_Project/models/final_model"
    if os.path.exists(colab_path):
        return colab_path
    
    # Check local paths
    for path in ["./detect", "./models/final_model"]:
        if os.path.exists(path):
            return path
    
    return settings.detect_model_path or "./detect"


def get_default_empathy_path():
    """Get default empathy model path"""
    if settings.empathy_model_path and os.path.exists(settings.empathy_model_path):
        return settings.empathy_model_path
    
    # Check Colab path
    colab_path = "/content/drive/MyDrive/CBT_Counsellor_Project/models/final_model_empathetic"
    if os.path.exists(colab_path):
        return colab_path
    
    # Check local paths
    for path in ["./empathy", "./models/final_model_empathetic"]:
        if os.path.exists(path):
            return path
    
    return settings.empathy_model_path or "./empathy"


def get_default_roberta_path():
    """Get default RoBERTa model path"""
    if settings.roberta_model_path and os.path.exists(settings.roberta_model_path):
        return settings.roberta_model_path
    
    # Check Colab path
    colab_path = "/content/drive/MyDrive/CBT_Counsellor_Project/models/roberta_empathy_final"
    if os.path.exists(colab_path):
        return colab_path
    
    # Check local paths
    for path in ["./models/roberta_empathy_final", "./roberta_empathy_final"]:
        if os.path.exists(path):
            return path
    
    return settings.roberta_model_path or "./models/roberta_empathy_final"





