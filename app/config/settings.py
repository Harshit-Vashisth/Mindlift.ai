# app/config/settings.py
"""
Application settings and configuration

Loads configuration from environment variables
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings"""

    # Pydantic v2 settings: ignore unknown/extra env vars to prevent startup failures
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra='ignore'
    )

    # API Keys
    gemini_api_key: Optional[str] = os.getenv('GEMINI_API_KEY')
    openai_api_key: Optional[str] = os.getenv('OPENAI_API_KEY')
    anthropic_api_key: Optional[str] = os.getenv('ANTHROPIC_API_KEY')
    finetuned_model_id: str = os.getenv('FINETUNED_MODEL_ID', 'ft:gpt-3.5-turbo:your-model-id')

    # Database
    database_url: str = os.getenv('DATABASE_URL', 'sqlite:///./mindlift.db')
    redis_url: str = os.getenv('REDIS_URL', 'redis://localhost:6379')

    # Vector Database
    chromadb_path: str = os.getenv('CHROMADB_PATH', './data/chromadb')

    # Application
    app_name: str = "MindLift.ai"
    app_version: str = "0.1.0"
    debug: bool = os.getenv('DEBUG', 'False').lower() == 'true'

    # Session
    session_timeout_minutes: int = int(os.getenv('SESSION_TIMEOUT_MINUTES', '60'))
    max_conversation_turns: int = int(os.getenv('MAX_CONVERSATION_TURNS', '50'))

    # Crisis Detection
    crisis_urgency_threshold: float = float(os.getenv('CRISIS_URGENCY_THRESHOLD', '0.5'))
    enable_crisis_detection: bool = os.getenv('ENABLE_CRISIS_DETECTION', 'True').lower() == 'true'

    # Assessment
    min_coverage_for_scoring: float = float(os.getenv('MIN_COVERAGE_FOR_SCORING', '50.0'))
    assessment_complete_threshold: float = float(os.getenv('ASSESSMENT_COMPLETE_THRESHOLD', '80.0'))

    # Proactive Question Injection
    enable_proactive_injection: bool = os.getenv('ENABLE_PROACTIVE_INJECTION', 'True').lower() == 'true'
    injection_frequency_rapport: float = float(os.getenv('INJECTION_FREQ_RAPPORT', '0.6'))
    injection_frequency_exploration: float = float(os.getenv('INJECTION_FREQ_EXPLORATION', '0.5'))
    injection_frequency_inquiry: float = float(os.getenv('INJECTION_FREQ_INQUIRY', '0.8'))

    # Model Configuration
    primary_model: str = os.getenv('PRIMARY_MODEL', 'gemini')
    fallback_model: str = os.getenv('FALLBACK_MODEL', 'finetuned')
    model_temperature: float = float(os.getenv('MODEL_TEMPERATURE', '0.8'))
    max_tokens: int = int(os.getenv('MAX_TOKENS', '1024'))

    # Security
    secret_key: str = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
    allowed_origins: list = os.getenv('ALLOWED_ORIGINS', '*').split(',')

    # Logging
    log_level: str = os.getenv('LOG_LEVEL', 'INFO')
    log_file: str = os.getenv('LOG_FILE', './logs/mindlift.log')

    # Legacy Config removed; using model_config above


# Global settings instance
settings = Settings()


# Validation on import
def validate_settings():
    """Validate critical settings"""
    warnings = []

    if not settings.gemini_api_key and not settings.openai_api_key:
        warnings.append("⚠️  Warning: No AI API keys configured. Set GEMINI_API_KEY or OPENAI_API_KEY")

    if settings.secret_key == 'your-secret-key-change-in-production':
        warnings.append("⚠️  Warning: Using default SECRET_KEY. Change this in production!")

    if settings.debug:
        warnings.append("ℹ️  Debug mode is enabled")

    return warnings


# Print warnings on import if any
_warnings = validate_settings()
if _warnings and settings.debug:
    print("\n".join(_warnings))
