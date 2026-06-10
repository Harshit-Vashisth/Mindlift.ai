"""
FastAPI Application for PHQ-8 & Empathy System
"""
import os
import sys
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from phq8_api.config import settings, get_default_detect_path, get_default_empathy_path, get_default_roberta_path
from phq8_api.routes import router, set_api_system
from phq8_api.ngrok_manager import ngrok_manager

# Import system class
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from smart_phq8_empathy_system import SmartPHQ8EmpathySystem

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan events for application startup and shutdown
    """
    # Startup
    logger.info(f"🚀 Starting {settings.app_name} v{settings.app_version}")
    
    # Initialize PHQ-8 system
    detect_path = get_default_detect_path()
    empathy_path = get_default_empathy_path()
    roberta_path = get_default_roberta_path()
    
    logger.info(f"Detection model path: {detect_path}")
    logger.info(f"Empathy model path: {empathy_path}")
    logger.info(f"RoBERTa model path: {roberta_path}")
    
    # Try to initialize system (optional - CBT chatbot works without it)
    system = None
    try:
        system = SmartPHQ8EmpathySystem(
            detect_path=detect_path,
            empathy_path=empathy_path,
            roberta_path=roberta_path
        )
        
        # Try to load models (allow skipping if not available)
        try:
            system.initialize(skip_roberta_if_missing=True)
            set_api_system(system)
            logger.info("✓ PHQ-8 models loaded successfully")
        except FileNotFoundError as e:
            logger.warning(f"⚠️  PHQ-8 models not available: {e}")
            logger.info("   Continuing with CBT chatbot only (/chat endpoint)")
            set_api_system(None)
        except Exception as e:
            logger.error(f"❌ Error loading PHQ-8 models: {e}")
            set_api_system(None)
    except Exception as e:
        logger.error(f"❌ Error initializing system: {e}")
        set_api_system(None)
    
    yield
    
    # Shutdown
    logger.info(f"👋 Shutting down {settings.app_name}")
    if ngrok_manager.is_running:
        ngrok_manager.stop()


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    ## Smart PHQ-8 & Empathy System API
    
    API for PHQ-8 depression detection, empathetic response generation, and CBT chatbot.
    
    ### Features
    - 🧠 **PHQ-8 Detection**: Analyzes user input for depression indicators
    - ❤️ **Empathetic Responses**: Generates empathetic responses based on PHQ-8 analysis
    - ✅ **RoBERTa Validation**: Validates and enhances responses using RoBERTa classification
    - 💬 **CBT Chatbot**: Provides CBT counseling responses (works independently)
    
    ### Endpoints
    - `/api/process` - Full PHQ-8 processing pipeline (requires models)
    - `/chat` - CBT chatbot (works without PHQ-8 models)
    - `/api/health` - Health check and model status
    - `/api/history` - Get conversation history
    - `/api/clear` - Clear conversation history
    - `/api/cbt/sessions` - Get available CBT sessions
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    
    # Setup ngrok if enabled (will be done in run_api.py or manually)
    ngrok_url = None
    
    # Print startup information
    print("\n" + "="*80)
    print("🚀 PHQ-8 & Empathy System API Server")
    print("="*80)
    print(f"  🏠 Local URL: http://localhost:{settings.port}")
    if ngrok_url:
        print(f"  🌐 Public URL: {ngrok_url}")
    else:
        print(f"  ⚠️  No ngrok tunnel (set ENABLE_NGROK=true to enable)")
    print(f"\n  📚 API Docs: http://localhost:{settings.port}/docs")
    print(f"  💬 CBT Chat: POST http://localhost:{settings.port}/chat")
    print(f"  🧠 PHQ-8 Process: POST http://localhost:{settings.port}/api/process")
    print(f"  ❤️  Health Check: GET http://localhost:{settings.port}/api/health")
    print(f"\n  Press Ctrl+C to stop the server")
    print("="*80 + "\n")
    
    # Run server
    try:
        uvicorn.run(
            "phq8_api.main:app",
            host=settings.host,
            port=settings.port,
            log_level="info",
            reload=settings.debug
        )
    except KeyboardInterrupt:
        print("\n\nShutting down server...")
        if ngrok_manager.is_running:
            ngrok_manager.stop()
        print("✓ Server stopped")

