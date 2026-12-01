"""
AlgoEdge MeetMinutes AI — Audio Processing Service
===================================================
Handles audio extraction from Google Meet MP4/WebM video, audio conversion,
and duration calculations.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Tuple
from loguru import logger

from config import AUDIO_DIR


class AudioProcessor:
    """Processes uploaded Google Meet audio/video files."""

    @staticmethod
    def save_uploaded_file(uploaded_file, meeting_id: str) -> Path:
        """Saves a Streamlit uploaded file into the data/audio directory."""
        filename = uploaded_file.name
        ext = Path(filename).suffix.lower()
        target_path = AUDIO_DIR / f"{meeting_id}{ext}"

        with open(target_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        logger.info(f"Saved uploaded audio file to {target_path}")
        return target_path

    @staticmethod
    def extract_audio_wav(input_path: Path, output_wav_path: Path | None = None) -> Path:
        """
        Converts video or audio file to 16kHz mono WAV for high-accuracy Whisper transcription.
        If ffmpeg is not present on system, falls back to original audio format.
        """
        if output_wav_path is None:
            output_wav_path = input_path.with_suffix(".wav")

        if input_path.suffix.lower() == ".wav" and input_path == output_wav_path:
            return input_path

        # Attempt ffmpeg conversion if available
        try:
            cmd = [
                "ffmpeg", "-y", "-i", str(input_path),
                "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
                str(output_wav_path)
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if res.returncode == 0 and output_wav_path.exists():
                logger.info(f"Successfully converted audio to {output_wav_path}")
                return output_wav_path
        except Exception as e:
            logger.warning(f"ffmpeg conversion unavailable ({e}). Using original file format.")

        return input_path

    @staticmethod
    def format_duration(seconds: float) -> str:
        """Formats seconds into readable MM:SS or HH:MM:SS string."""
        total_sec = int(seconds)
        hours = total_sec // 3600
        minutes = (total_sec % 3600) // 60
        secs = total_sec % 60
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"
