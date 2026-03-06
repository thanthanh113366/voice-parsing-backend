from fastapi import FastAPI, HTTPException, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from app.models import TranscribeResponse
from app.whisper import transcribe_audio_bytes
from app.config import ENABLE_WHISPER, API_PORT
import logging
import os

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Whisper model on startup (if enabled)
if ENABLE_WHISPER:
    try:
        from app.whisper import load_whisper_model
        logger.info("Initializing Whisper model...")
        load_whisper_model()
        logger.info("✓ Whisper model initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Whisper model: {e}")
        logger.warning("Whisper transcription will be unavailable")

app = FastAPI(
    title="Voice Transcription API",
    description="API để transcribe audio sang text tiếng Việt",
    version="2.0.0"
)

# CORS middleware - QUAN TRỌNG: Cho phép frontend gọi API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Trong production nên chỉ định domain cụ thể
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "message": "Voice Transcription API",
        "version": "2.0.0",
        "description": "Transcribe audio files to Vietnamese text",
        "endpoints": {
            "POST /transcribe": "Transcribe audio file to text",
            "GET /health": "Health check",
            "GET /docs": "Interactive API documentation (Swagger UI)"
        },
        "features": {
            "whisper": ENABLE_WHISPER,
            "language": "Vietnamese (vi)",
            "supported_formats": ["webm", "mp3", "wav", "m4a", "ogg"]
        },
        "usage": {
            "frontend": "POST /transcribe with audio file → receive { text: 'transcript' }",
            "swagger_ui": "https://therapist-squad-requiring-steady.trycloudflare.com/docs"
        }
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(file: UploadFile = File(...)):
    """
    Transcribe audio file to text (Simple endpoint for frontend)
    
    This is the recommended endpoint for frontend applications.
    Frontend should:
    1. Send audio file to this endpoint
    2. Receive transcript text
    3. Parse and match with menu items from Firebase
    
    Input:
    - file: Audio file (webm, mp3, wav, etc.)
    
    Output:
    - text: Transcribed text in Vietnamese
    
    Example frontend usage:
    ```javascript
    const formData = new FormData();
    formData.append('file', audioBlob, 'recording.webm');
    
    const response = await fetch('https://your-backend.com/transcribe', {
      method: 'POST',
      body: formData
    });
    
    const { text } = await response.json();
    // text: "Một phần ốc hương, một phần sò điệp"
    
    // Then parse and match in frontend with Firebase menu items
    ```
    """
    if not ENABLE_WHISPER:
        raise HTTPException(status_code=503, detail="Whisper transcription is disabled")
    
    try:
        # Read file content
        file_content = await file.read()
        
        # Get file suffix
        file_suffix = os.path.splitext(file.filename or "audio.webm")[1] or ".webm"
        
        logger.info(f"Transcribing audio: {file.filename}, size: {len(file_content)} bytes")
        
        # Transcribe audio
        transcript = transcribe_audio_bytes(file_content, suffix=file_suffix, language="vi")
        
        if not transcript:
            logger.warning("Whisper returned empty transcript")
            return TranscribeResponse(text="")
        
        logger.info(f"Transcribed: {transcript[:100]}...")
        
        return TranscribeResponse(text=transcript)
        
    except Exception as e:
        logger.error(f"Error transcribing audio: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Transcription error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    from app.config import API_HOST, API_PORT
    uvicorn.run(app, host=API_HOST, port=API_PORT)

