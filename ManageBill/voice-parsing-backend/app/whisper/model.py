"""
Whisper model loading module
Handles loading base model, adapter, and processor
"""

import torch
from transformers import WhisperProcessor, WhisperForConditionalGeneration
from peft import PeftModel
import os
from app.config import (
    WHISPER_BASE_MODEL,
    WHISPER_ADAPTER_PATH,
    WHISPER_DEVICE,
    WHISPER_MERGE_ADAPTER
)

_model = None
_processor = None

def load_whisper_model():
    """
    Load Whisper model with fine-tuned adapter
    Returns: (model, processor)
    """
    global _model, _processor
    
    if _model is not None and _processor is not None:
        return _model, _processor
    
    print("Loading Whisper base model...")
    model = WhisperForConditionalGeneration.from_pretrained(
        WHISPER_BASE_MODEL,
        torch_dtype=torch.float32  # Use float32 for CPU
    )
    model = model.to(WHISPER_DEVICE)
    
    # Check if adapter path exists
    if os.path.exists(WHISPER_ADAPTER_PATH):
        print(f"Loading adapter from {WHISPER_ADAPTER_PATH}...")
        model = PeftModel.from_pretrained(model, WHISPER_ADAPTER_PATH)
        
        if WHISPER_MERGE_ADAPTER:
            print("Merging adapter into base model...")
            model = model.merge_and_unload()
            print("✓ Adapter merged successfully!")
    else:
        print(f"⚠ Adapter path not found: {WHISPER_ADAPTER_PATH}")
        print("  Using base model without fine-tuning")
    
    model.eval()  # Set to evaluation mode
    
    print("Loading processor...")
    processor = WhisperProcessor.from_pretrained(WHISPER_BASE_MODEL)
    
    print("✓ Whisper model loaded successfully!")
    
    _model = model
    _processor = processor
    
    return model, processor

def get_whisper_model():
    """Get loaded Whisper model (lazy load if not loaded)"""
    if _model is None:
        load_whisper_model()
    return _model

def get_whisper_processor():
    """Get loaded Whisper processor (lazy load if not loaded)"""
    if _processor is None:
        load_whisper_model()
    return _processor

