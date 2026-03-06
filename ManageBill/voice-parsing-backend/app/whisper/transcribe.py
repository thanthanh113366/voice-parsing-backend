"""
Whisper transcription module
Handles audio transcription using Whisper model
"""

import tempfile
import os
import torch
import warnings
import librosa
from app.whisper.model import get_whisper_model, get_whisper_processor
from app.config import WHISPER_DEVICE

# Suppress librosa warnings
warnings.filterwarnings('ignore', category=UserWarning)
warnings.filterwarnings('ignore', category=FutureWarning)

def transcribe_audio_file(audio_path: str, language: str = "vi") -> str:
    """
    Transcribe audio file using Whisper model
    
    Args:
        audio_path: Path to audio file
        language: Language code (default: "vi" for Vietnamese)
    
    Returns:
        Transcribed text
    """
    model = get_whisper_model()
    processor = get_whisper_processor()
    
    # Load audio với librosa (16kHz, mono)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        audio, sr = librosa.load(audio_path, sr=16000, mono=True)
    
    # Process audio với WhisperProcessor
    inputs = processor(audio, sampling_rate=sr, return_tensors="pt")
    inputs = {k: v.to(WHISPER_DEVICE) for k, v in inputs.items()}
    
    # Generate transcription
    with torch.no_grad():
        generated_ids = model.generate(
            inputs["input_features"],
            language=language,
            task="transcribe"
        )
    
    # Decode transcription
    transcription = processor.batch_decode(
        generated_ids, 
        skip_special_tokens=True
    )[0]
    
    return transcription

def transcribe_audio_bytes(audio_bytes: bytes, suffix: str = ".webm", language: str = "vi") -> str:
    """
    Transcribe audio from bytes
    
    Args:
        audio_bytes: Audio file content as bytes
        suffix: File suffix (default: ".webm")
        language: Language code (default: "vi")
    
    Returns:
        Transcribed text
    """
    # Save to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name
    
    try:
        return transcribe_audio_file(tmp_path, language)
    finally:
        # Cleanup
        os.unlink(tmp_path)

