# Mistral 7B Integration Guide

## Overview
The `main.py` script now integrates Mistral 7B from Hugging Face for generating empathetic CBT counselor responses.

## Features
- ✅ Loads Mistral 7B-Instruct-v0.2 from Hugging Face
- ✅ Uses 4-bit quantization for memory efficiency (when CUDA available)
- ✅ Falls back to CPU if CUDA is not available
- ✅ Integrates with PHQ-8 analyzer for depression detection
- ✅ Uses empathy service for response enhancement
- ✅ Maintains conversation context for coherent responses

## Requirements
```bash
pip install torch transformers accelerate bitsandbytes
```

## Usage
```bash
cd file
python main.py
```

## Model Loading
The script will:
1. Download Mistral 7B from Hugging Face (first run only)
2. Load with 4-bit quantization if CUDA is available
3. Create a text-generation pipeline for easy use
4. Fall back gracefully if model loading fails

## How It Works
1. **Authentication**: User logs in or registers
2. **Model Loading**: Mistral 7B, PHQ-8 analyzer, and empathy service are loaded
3. **Conversation**: Mistral generates responses based on conversation context
4. **Analysis**: PHQ-8 analyzer assesses depression symptoms
5. **Enhancement**: Empathy service improves response quality
6. **Logging**: All conversations are saved for analysis

## Configuration
- Model: `mistralai/Mistral-7B-Instruct-v0.2`
- Max tokens: 150 per response
- Temperature: 0.7 (balanced creativity)
- Top-p: 0.9 (nucleus sampling)

## Troubleshooting
- **Out of Memory**: The script uses 4-bit quantization to reduce memory usage
- **Slow Loading**: First run downloads ~14GB model (one-time)
- **Model Not Found**: Ensure internet connection for Hugging Face download
- **CUDA Errors**: Script automatically falls back to CPU

## Notes
- First run will download the model (~14GB)
- Subsequent runs will use cached model
- GPU recommended for faster inference
- CPU works but will be slower

