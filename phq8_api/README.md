# PHQ-8 & Empathy System FastAPI Application

A clean, modular FastAPI application for the PHQ-8 depression detection and empathetic response system.

## Features

- 🧠 **PHQ-8 Detection**: Analyzes user input for depression indicators
- ❤️ **Empathetic Responses**: Generates empathetic responses based on PHQ-8 analysis
- ✅ **RoBERTa Validation**: Validates and enhances responses using RoBERTa classification
- 💬 **CBT Chatbot**: Provides CBT counseling responses (works independently)
- 🌐 **Ngrok Integration**: Optional ngrok tunnel with automatic reconnection
- 📚 **Auto Documentation**: Swagger UI at `/docs`

## Structure

```
phq8_api/
├── __init__.py          # Package initialization
├── config.py            # Configuration settings
├── models.py            # Pydantic request/response models
├── routes.py            # API route handlers
├── ngrok_manager.py     # Ngrok tunnel management with retry logic
└── main.py              # FastAPI application entry point
```

## Installation

1. Install dependencies:
```bash
pip install fastapi uvicorn pydantic-settings pyngrok
```

2. Ensure your models are in the correct paths:
   - Detection model: `./detect` or specify with `--detect-path`
   - Empathy model: `./empathy` or specify with `--empathy-path`
   - RoBERTa model: `./models/roberta_empathy_final` or specify with `--roberta-path`

## Usage

### Basic Usage (No Ngrok)

```bash
python run_api.py
```

### With Ngrok

```bash
# Set ngrok token as environment variable
export NGROK_AUTHTOKEN=your_token_here

# Or pass as argument
python run_api.py --ngrok-token your_token_here
```

### Custom Port

```bash
python run_api.py --port 8080
```

### Development Mode (Auto-reload)

```bash
python run_api.py --reload
```

### Custom Model Paths

```bash
python run_api.py \
  --detect-path /path/to/detect \
  --empathy-path /path/to/empathy \
  --roberta-path /path/to/roberta
```

### Disable Ngrok

```bash
python run_api.py --no-ngrok
```

## API Endpoints

### Health Check
```bash
GET /api/health
```

### PHQ-8 Processing (Requires Models)
```bash
POST /api/process
Content-Type: application/json

{
  "user_input": "I've been feeling really down lately",
  "show_detection": false
}
```

### CBT Chatbot (Works Without Models)
```bash
POST /chat
Content-Type: application/json

{
  "user_message": "Hello",
  "session_number": 1,
  "session_phase": "start",
  "chat_history": ""
}
```

### Get Conversation History
```bash
GET /api/history
```

### Clear History
```bash
POST /api/clear
Content-Type: application/json

{
  "session_id": null
}
```

### Get CBT Sessions
```bash
GET /api/cbt/sessions
```

## Environment Variables

Create a `.env` file or set environment variables:

```env
# API Settings
PORT=8000
HOST=0.0.0.0
DEBUG=false

# Model Paths (optional, auto-detected)
DETECT_MODEL_PATH=./detect
EMPATHY_MODEL_PATH=./empathy
ROBERTA_MODEL_PATH=./models/roberta_empathy_final

# Ngrok Settings
ENABLE_NGROK=true
NGROK_AUTHTOKEN=your_token_here
NGROK_REGION=us

# Gemini API (for CBT chatbot)
GEMINI_API_KEY=your_key_here
```

## Ngrok Features

The ngrok manager includes:
- ✅ Automatic retry on connection failure
- ✅ Background monitoring and reconnection
- ✅ Graceful error handling
- ✅ Optional (can run without ngrok)

## Differences from Original Script

1. **Modular Structure**: Separated into logical modules
2. **Better Ngrok Handling**: Automatic reconnection and monitoring
3. **Cleaner Configuration**: Environment variables and settings
4. **Proper FastAPI Structure**: Follows FastAPI best practices
5. **Optional Models**: CBT chatbot works without PHQ-8 models

## Troubleshooting

### Ngrok Keeps Stopping

The new ngrok manager includes:
- Automatic retry logic (3 attempts)
- Background monitoring thread
- Automatic reconnection on failure

If ngrok still stops, check:
1. Ngrok authtoken is valid
2. Network connectivity
3. Ngrok service status

### Models Not Loading

The API will continue to work with the CBT chatbot even if PHQ-8 models fail to load. Check:
1. Model paths are correct
2. Models are properly trained
3. Sufficient GPU/CPU memory

### Port Already in Use

```bash
python run_api.py --port 8080
```

## Production Deployment

For production, use a proper ASGI server:

```bash
gunicorn phq8_api.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

Or with Docker, systemd, or your preferred deployment method.





