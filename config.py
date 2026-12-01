"""
AlgoEdge MeetMinutes AI — Global Configuration
===============================================
Central configuration for LLM providers, Whisper STT engines, storage paths,
and application defaults.
"""

from __future__ import annotations

import os
from pathlib import Path
from pydantic import BaseModel, Field

# Base Directory Paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
AUDIO_DIR = DATA_DIR / "audio"
EXPORTS_DIR = DATA_DIR / "exports"
DB_PATH = DATA_DIR / "meetings.db"
SAMPLE_DATA_DIR = BASE_DIR / "sample_data"

# Ensure runtime directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
SAMPLE_DATA_DIR.mkdir(parents=True, exist_ok=True)


class AppConfig(BaseModel):
    """Application runtime settings and API configurations."""

    # LLM Settings
    llm_provider: str = Field(
        default="groq",
        description="Active LLM provider: 'groq', 'openai', 'gemini', 'ollama', or 'mock'",
    )
    llm_model: str = Field(
        default="openai/gpt-oss-120b",
        description="LLM model name (e.g. openai/gpt-oss-120b, qwen/qwen3.8-27b, gpt-4o-mini)",
    )
    openai_api_key: str = Field(
        default=os.getenv("OPENAI_API_KEY", ""),
        description="OpenAI API Key",
    )
    groq_api_key: str = Field(
        default=os.getenv("GROQ_API_KEY", ""),
        description="Groq Cloud API Key",
    )
    gemini_api_key: str = Field(
        default=os.getenv("GEMINI_API_KEY", ""),
        description="Google Gemini API Key",
    )
    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama local API base URL",
    )

    # Transcription / STT Settings
    stt_provider: str = Field(
        default="groq",
        description="Active STT provider: 'groq', 'openai', 'faster-whisper', 'gemini', or 'mock'",
    )
    stt_model: str = Field(
        default="whisper-large-v3",
        description="Whisper model name (whisper-large-v3, base, small, medium)",
    )
    language_hint: str = Field(
        default="auto",
        description="Default language code ('auto', 'en', 'hi', etc.)",
    )
    enable_diarization: bool = Field(
        default=True,
        description="Whether to perform speaker identification and diarization",
    )

    # Directory and Path properties
    base_dir: str = Field(default=str(BASE_DIR))
    data_dir: str = Field(default=str(DATA_DIR))
    audio_upload_dir: str = Field(default=str(AUDIO_DIR))
    exports_dir: str = Field(default=str(EXPORTS_DIR))
    db_path: str = Field(default=str(DB_PATH))
    sample_data_dir: str = Field(default=str(SAMPLE_DATA_DIR))

    # UI Settings
    app_title: str = Field(
        default="MoMeet — Meeting Intelligence",
        description="Web Application title",
    )
    theme_dark: bool = Field(
        default=False,
        description="Enable light theme with Royal Blue accent (False = Light, True = Dark)",
    )


# Singleton instance
settings = AppConfig()

