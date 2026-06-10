# Running main.py on Google Colab

## ✅ Yes, you can run main.py on Google Colab!

The script is fully compatible with Google Colab and includes automatic dependency installation.

## Quick Start Guide

### Step 1: Upload Files to Colab

1. Open a new Google Colab notebook
2. Upload your project files:
   - Upload the entire `file` folder (or upload individual Python files)
   - Upload model folders: `detect` and `empathy` (or their ZIP files)

**Option A: Direct Upload**
```python
from google.colab import files
import zipfile
import os

# Upload file folder as ZIP
uploaded = files.upload()  # Select file.zip
```

**Option B: Upload from Google Drive (Recommended)**
```python
from google.colab import drive
drive.mount('/content/drive')

# Copy files from Drive
!cp -r /content/drive/MyDrive/your_project/file /content/
!cp -r /content/drive/MyDrive/your_project/detect /content/
!cp -r /content/drive/MyDrive/your_project/empathy /content/
```

### Step 2: Extract ZIP Files (if needed)

If your models are in ZIP files:
```python
import zipfile
import os

# Extract detect model
if os.path.exists("/content/detect.zip"):
    with zipfile.ZipFile("/content/detect.zip", 'r') as zip_ref:
        zip_ref.extractall("/content/detect")

# Extract empathy model
if os.path.exists("/content/empathy.zip"):
    with zipfile.ZipFile("/content/empathy.zip", 'r') as zip_ref:
        zip_ref.extractall("/content/empathy")
```

### Step 3: Run main.py

**Option A: Run as Python Script**
```python
!cd /content/file && python main.py
```

**Option B: Run in Notebook Cell**
```python
%cd /content/file
exec(open('main.py').read())
```

**Option C: Import and Run**
```python
import sys
sys.path.insert(0, '/content/file')
from main import *
```

## File Structure in Colab

Your Colab environment should have this structure:
```
/content/
├── file/
│   ├── main.py
│   ├── model_loader.py
│   ├── phq8_analyzer.py
│   ├── empathy_service.py
│   ├── cbt_session.py
│   ├── cbt_empathy_api.py
│   └── authentication_module.py
├── detect/          # PHQ-8 detection model
│   ├── adapter_config.json
│   ├── adapter_model.bin
│   └── ...
└── empathy/         # Empathy model (optional)
    ├── ...
```

## Features

✅ **Automatic Dependency Installation**
- The script automatically detects Colab and installs required packages
- No manual pip install needed!

✅ **Path Detection**
- Automatically finds models in `/content` and `/content/drive/MyDrive`
- Works with uploaded files or Google Drive

✅ **Mistral 7B Download**
- Automatically downloads Mistral 7B from Hugging Face on first run
- Uses 4-bit quantization for memory efficiency

## Requirements

- **GPU Runtime**: Recommended for faster inference (Runtime → Change runtime type → GPU)
- **Internet Connection**: Required for downloading Mistral 7B (~14GB first time)
- **Storage**: ~20GB free space recommended

## Troubleshooting

### Issue: "Model not found"
**Solution**: Make sure model folders are in `/content/detect` and `/content/empathy`

### Issue: "Out of Memory"
**Solution**: 
- Use GPU runtime (T4 or better)
- The script uses 4-bit quantization automatically
- Restart runtime and try again

### Issue: "Dependencies not installed"
**Solution**: The script installs them automatically, but if issues occur:
```python
!pip install transformers torch accelerate bitsandbytes peft google-generativeai fastapi pydantic
```

### Issue: "Gemini API Error"
**Solution**: The script uses a default API key, but you can set your own:
```python
import os
os.environ['GEMINI_API_KEY'] = 'your-api-key-here'
```

## Example Colab Notebook

```python
# Cell 1: Mount Google Drive (if using Drive)
from google.colab import drive
drive.mount('/content/drive')

# Cell 2: Copy files from Drive
!cp -r /content/drive/MyDrive/Mindlift.ai/file /content/
!cp -r /content/drive/MyDrive/Mindlift.ai/detect /content/
!cp -r /content/drive/MyDrive/Mindlift.ai/empathy /content/

# Cell 3: Run main.py
%cd /content/file
exec(open('main.py').read())
```

## Notes

- First run will download Mistral 7B (~14GB) - be patient!
- Subsequent runs use cached model
- GPU runtime recommended for best performance
- The script handles Colab-specific path issues automatically

## Support

If you encounter issues:
1. Check that all files are uploaded correctly
2. Verify model folders exist and contain model files
3. Ensure GPU runtime is enabled
4. Check Colab console for error messages

Happy coding! 🚀

