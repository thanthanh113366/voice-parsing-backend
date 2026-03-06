"""
Configuration module for voice-parsing-backend
Loads environment variables and provides configuration
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Whisper Configuration
WHISPER_BASE_MODEL = os.getenv("WHISPER_BASE_MODEL", "openai/whisper-base")
WHISPER_ADAPTER_PATH = os.getenv(
    "WHISPER_ADAPTER_PATH", 
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "whisper-menu-adapter-final")
)
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_MERGE_ADAPTER = os.getenv("WHISPER_MERGE_ADAPTER", "true").lower() == "true"

# Server Configuration
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# Feature Flags
ENABLE_WHISPER = os.getenv("ENABLE_WHISPER", "true").lower() == "true"
ENABLE_PARSER = os.getenv("ENABLE_PARSER", "true").lower() == "true"
ENABLE_MATCHER = os.getenv("ENABLE_MATCHER", "true").lower() == "true"

