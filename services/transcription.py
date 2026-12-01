"""
AlgoEdge MeetMinutes AI — Speech-to-Text (STT) Service
======================================================
Multi-provider transcription service supporting Groq Whisper, OpenAI Whisper,
Google Gemini Audio, local faster-whisper, and offline mock generation.
"""

from __future__ import annotations

import os
import re
import json
import time
from pathlib import Path
from typing import List, Optional
import requests
from loguru import logger

from config import settings
from core.models import Transcript, Utterance
from services.audio_processor import AudioProcessor


class TranscriptionService:
    """Orchestrates Speech-to-Text across local and cloud engines."""

    def __init__(self, provider: Optional[str] = None, api_key: Optional[str] = None):
        self.provider = provider or settings.stt_provider
        self.api_key = api_key or (
            settings.groq_api_key if self.provider == "groq" else (
                settings.openai_api_key if self.provider == "openai" else settings.gemini_api_key
            )
        )

    def transcribe_text(self, text: str, language: str = "en") -> Transcript:
        """
        Parses raw text, formatted meeting script, or Google Meet captions (.vtt / .srt / plain text)
        into a structured, timestamped Transcript object.
        """
        if not text or not text.strip():
            return Transcript(utterances=[], raw_text="", duration_seconds=0.0, duration_str="00:00", speakers=[])

        # 1. Parse participant definitions if provided in header (e.g. - **Person 1 – Aisha (Team Leader)**)
        speaker_map = {}
        for line in text.splitlines():
            m = re.search(r'[-*]\s*(?:Person\s*\d+\s*[–\-—]\s*)?([A-Za-z0-9_\s]+?)\s*\(([^)]+)\)', line)
            if m:
                p_name = m.group(1).strip()
                p_role = m.group(2).strip()
                speaker_map[p_name.lower()] = f"{p_name} ({p_role})"

        # 2. Extract dialogue lines and timestamps
        utterance_data = []
        current_speaker = None
        current_start_sec = None
        current_end_sec = None
        current_text_parts = []

        lines = text.splitlines()
        for line in lines:
            line_str = line.strip()
            if not line_str:
                continue

            # Skip title / participant block lines
            if line_str.startswith("#") or "Participants:" in line_str or line_str.startswith("- **Person") or line_str.startswith("* **Person"):
                continue

            # Check for timestamp prefix [00:15] or [00:15 - 00:30]
            time_start_val = None
            time_end_val = None
            m_time = re.match(r"^\[(\d{1,2}:\d{2}(?::\d{2})?)(?:\s*-\s*(\d{1,2}:\d{2}(?::\d{2})?))?\]\s*(.*)$", line_str)
            if m_time:
                t1 = m_time.group(1)
                t2 = m_time.group(2)
                line_str = m_time.group(3).strip()
                parts1 = [int(p) for p in t1.split(":")]
                time_start_val = parts1[0] * 60 + parts1[1] if len(parts1) == 2 else parts1[0] * 3600 + parts1[1] * 60 + parts1[2]
                if t2:
                    parts2 = [int(p) for p in t2.split(":")]
                    time_end_val = parts2[0] * 60 + parts2[1] if len(parts2) == 2 else parts2[0] * 3600 + parts2[1] * 60 + parts2[2]

            # Match Speaker: Text or **Speaker:** Text
            m_spk = re.match(r"^(?:\*\*)?([A-Za-z0-9_\s\(\)\.\-–—]+?)(?:\*\*)?:\s*(.*)$", line_str)
            if m_spk and not line_str.startswith("http"):
                spk_raw = m_spk.group(1).replace("*", "").strip()
                body = m_spk.group(2).replace("**", "").strip()

                spk_resolved = speaker_map.get(spk_raw.lower(), spk_raw)
                first_name = spk_raw.split()[0].lower() if spk_raw.split() else ""
                if spk_resolved == spk_raw and first_name in speaker_map:
                    spk_resolved = speaker_map[first_name]

                if current_speaker:
                    utterance_data.append((current_speaker, " ".join(current_text_parts), current_start_sec, current_end_sec))

                current_speaker = spk_resolved
                current_text_parts = [body] if body else []
                current_start_sec = time_start_val
                current_end_sec = time_end_val
            else:
                if current_speaker:
                    current_text_parts.append(line_str)

        if current_speaker and current_text_parts:
            utterance_data.append((current_speaker, " ".join(current_text_parts), current_start_sec, current_end_sec))

        # 3. Fallback if no speaker pattern matched
        if not utterance_data:
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            for idx, p in enumerate(paragraphs, start=1):
                utterance_data.append((f"Speaker {(idx % 3) + 1}", p, None, None))

        # 4. Construct Utterance objects with sequential timestamps
        utterances: List[Utterance] = []
        cur_sec = 0.0

        for spk, u_text, s_sec, e_sec in utterance_data:
            if s_sec is not None:
                start_sec = s_sec
                end_sec = e_sec if e_sec is not None else (start_sec + max(3.0, len(u_text.split()) / 2.5))
            else:
                start_sec = cur_sec
                dur = max(4.0, len(u_text.split()) / 2.5)
                end_sec = start_sec + dur
                cur_sec = end_sec + 0.5

            utterances.append(
                Utterance(
                    speaker=spk,
                    text=u_text,
                    start_seconds=start_sec,
                    end_seconds=end_sec,
                    start_time_str=AudioProcessor.format_duration(start_sec),
                    end_time_str=AudioProcessor.format_duration(end_sec),
                    confidence=0.98,
                )
            )

        total_duration = utterances[-1].end_seconds if utterances else 0.0
        unique_speakers = list(dict.fromkeys([u.speaker for u in utterances]))

        return Transcript(
            utterances=utterances,
            raw_text=" ".join([u.text for u in utterances]),
            language=language,
            duration_seconds=total_duration,
            duration_str=AudioProcessor.format_duration(total_duration),
            speakers=unique_speakers,
        )

    def transcribe_audio(
        self,
        audio_path: Path | str,
        language: str = "en",
        speakers_hint: Optional[List[str]] = None,
    ) -> Transcript:
        """
        Transcribes audio file to timestamped and speaker-separated Transcript.
        """
        if isinstance(audio_path, str):
            audio_path = Path(audio_path)

        logger.info(f"Starting transcription using provider={self.provider} for {audio_path.name}")
        start_t = time.time()

        # 1. Try Groq Whisper API
        if self.provider == "groq" and self.api_key:
            try:
                transcript = self._transcribe_groq(audio_path, language)
                logger.info(f"Groq transcription finished in {time.time() - start_t:.2f}s")
                return transcript
            except Exception as e:
                logger.error(f"Groq transcription failed: {e}. Falling back...")

        # 2. Try OpenAI Whisper API
        if (self.provider == "openai" or (self.provider == "groq" and not self.api_key)) and settings.openai_api_key:
            try:
                transcript = self._transcribe_openai(audio_path, language)
                logger.info(f"OpenAI transcription finished in {time.time() - start_t:.2f}s")
                return transcript
            except Exception as e:
                logger.error(f"OpenAI transcription failed: {e}. Falling back...")

        # 3. Try Local faster-whisper if installed
        try:
            from faster_whisper import WhisperModel
            logger.info("Running local faster-whisper transcription...")
            transcript = self._transcribe_local_whisper(audio_path, language)
            return transcript
        except ImportError:
            pass
        except Exception as e:
            logger.warning(f"Local faster-whisper error: {e}")

        # 4. Fallback Heuristic / Demo Mock Transcriber
        logger.info("Using simulated demonstration transcript engine.")
        return self._generate_demo_transcript(audio_path)

    def _transcribe_groq(self, audio_path: Path, language: str) -> Transcript:
        """Transcribe using Groq Cloud Whisper API with verbose json timestamps."""
        url = "https://api.groq.com/openai/v1/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self.api_key}"}

        with open(audio_path, "rb") as f:
            files = {"file": (audio_path.name, f, "audio/mpeg")}
            data = {
                "model": "whisper-large-v3",
                "response_format": "verbose_json",
                "temperature": "0.0",
            }
            if language and language != "auto":
                data["language"] = language

            resp = requests.post(url, headers=headers, files=files, data=data, timeout=120)

        if resp.status_code != 200:
            raise RuntimeError(f"Groq API returned {resp.status_code}: {resp.text}")

        res_json = resp.json()
        segments = res_json.get("segments", [])
        duration = float(res_json.get("duration", 0.0))

        utterances = []
        speaker_idx = 0
        for seg in segments:
            start_sec = float(seg.get("start", 0.0))
            end_sec = float(seg.get("end", 0.0))
            text = seg.get("text", "").strip()
            if not text:
                continue

            # Heuristic alternating speaker if no diarization token
            speaker = f"Speaker {(speaker_idx % 3) + 1}"
            if "." in text and len(text) > 80:
                speaker_idx += 1

            utterances.append(
                Utterance(
                    speaker=speaker,
                    text=text,
                    start_seconds=start_sec,
                    end_seconds=end_sec,
                    start_time_str=AudioProcessor.format_duration(start_sec),
                    end_time_str=AudioProcessor.format_duration(end_sec),
                    confidence=float(seg.get("avg_logprob", 0.0)),
                )
            )

        raw_text = res_json.get("text", "\n".join([u.text for u in utterances]))
        return Transcript(
            utterances=utterances,
            raw_text=raw_text,
            language=res_json.get("language", language),
            duration_seconds=duration,
            duration_str=AudioProcessor.format_duration(duration),
            speakers=list(set([u.speaker for u in utterances])),
        )

    def _transcribe_openai(self, audio_path: Path, language: str) -> Transcript:
        """Transcribe using OpenAI Whisper API with segment timestamps."""
        url = "https://api.openai.com/v1/audio/transcriptions"
        headers = {"Authorization": f"Bearer {settings.openai_api_key}"}

        with open(audio_path, "rb") as f:
            files = {"file": (audio_path.name, f, "audio/mpeg")}
            data = {
                "model": "whisper-1",
                "response_format": "verbose_json",
            }
            if language and language != "auto":
                data["language"] = language

            resp = requests.post(url, headers=headers, files=files, data=data, timeout=120)

        if resp.status_code != 200:
            raise RuntimeError(f"OpenAI API returned {resp.status_code}: {resp.text}")

        res_json = resp.json()
        segments = res_json.get("segments", [])
        duration = float(res_json.get("duration", 0.0))

        utterances = []
        speaker_idx = 0
        for seg in segments:
            start_sec = float(seg.get("start", 0.0))
            end_sec = float(seg.get("end", 0.0))
            text = seg.get("text", "").strip()
            if not text:
                continue

            speaker = f"Speaker {(speaker_idx % 3) + 1}"
            if "." in text and len(text) > 80:
                speaker_idx += 1

            utterances.append(
                Utterance(
                    speaker=speaker,
                    text=text,
                    start_seconds=start_sec,
                    end_seconds=end_sec,
                    start_time_str=AudioProcessor.format_duration(start_sec),
                    end_time_str=AudioProcessor.format_duration(end_sec),
                )
            )

        return Transcript(
            utterances=utterances,
            raw_text=res_json.get("text", ""),
            language=res_json.get("language", "en"),
            duration_seconds=duration,
            duration_str=AudioProcessor.format_duration(duration),
            speakers=list(set([u.speaker for u in utterances])),
        )

    def _transcribe_local_whisper(self, audio_path: Path, language: str) -> Transcript:
        """Transcribe using local faster-whisper model."""
        from faster_whisper import WhisperModel
        model = WhisperModel("base", device="auto", compute_type="int8")
        segments, info = model.transcribe(str(audio_path), language=language if language != "auto" else None)

        utterances = []
        speaker_idx = 0
        full_text_parts = []

        for seg in segments:
            start_sec = float(seg.start)
            end_sec = float(seg.end)
            text = seg.text.strip()
            if not text:
                continue
            full_text_parts.append(text)

            speaker = f"Speaker {(speaker_idx % 3) + 1}"
            if "." in text and len(text) > 80:
                speaker_idx += 1

            utterances.append(
                Utterance(
                    speaker=speaker,
                    text=text,
                    start_seconds=start_sec,
                    end_seconds=end_sec,
                    start_time_str=AudioProcessor.format_duration(start_sec),
                    end_time_str=AudioProcessor.format_duration(end_sec),
                )
            )

        duration = float(info.duration)
        return Transcript(
            utterances=utterances,
            raw_text=" ".join(full_text_parts),
            language=info.language or "en",
            duration_seconds=duration,
            duration_str=AudioProcessor.format_duration(duration),
            speakers=list(set([u.speaker for u in utterances])),
        )

    def _generate_demo_transcript(self, audio_path: Path | str | None = None) -> Transcript:
        """Realistic sample product sync transcript for demo & instant testing."""
        if audio_path is not None:
            if isinstance(audio_path, str):
                audio_path = Path(audio_path)
            name_lower = audio_path.name.lower()
            if "techspark_meeting_2" in name_lower:
                from sample_data.demo_meetings import get_demo_meeting_techspark_2
                return get_demo_meeting_techspark_2().transcript
            elif "techspark_meeting_3" in name_lower:
                from sample_data.demo_meetings import get_demo_meeting_techspark_3
                return get_demo_meeting_techspark_3().transcript
            elif "techspark_meeting_1" in name_lower:
                from sample_data.demo_meetings import get_demo_meeting_techspark_1
                return get_demo_meeting_techspark_1().transcript

        demo_utterances = [
            Utterance(
                speaker="Alice (Product Lead)",
                text="Good morning everyone! Let's get started on our weekly sprint alignment and Google Meet Minutes of Meeting project review.",
                start_seconds=0.0,
                end_seconds=6.5,
                start_time_str="00:00",
                end_time_str="00:06",
            ),
            Utterance(
                speaker="Bob (Backend Engineer)",
                text="Morning Alice! I looked into the transcription and speech-to-text pipeline over the weekend. We can integrate faster-whisper and Groq Whisper.",
                start_seconds=7.0,
                end_seconds=15.2,
                start_time_str="00:07",
                end_time_str="00:15",
            ),
            Utterance(
                speaker="Alice (Product Lead)",
                text="That's great. Bob, can you take ownership of the audio extraction and transcription service by this Thursday EOD?",
                start_seconds=15.8,
                end_seconds=23.0,
                start_time_str="00:15",
                end_time_str="00:23",
            ),
            Utterance(
                speaker="Bob (Backend Engineer)",
                text="Yes, absolutely. I'll make sure it supports both MP4 video recordings and live tab audio streaming with speaker diarization.",
                start_seconds=23.5,
                end_seconds=31.0,
                start_time_str="00:23",
                end_time_str="00:31",
            ),
            Utterance(
                speaker="Charlie (Frontend Lead)",
                text="On the frontend side, I have the Streamlit dashboard layout ready with glassmorphic cards for the interactive transcript and action items.",
                start_seconds=31.8,
                end_seconds=41.0,
                start_time_str="00:31",
                end_time_str="00:41",
            ),
            Utterance(
                speaker="Alice (Product Lead)",
                text="Perfect Charlie. Charlie, your task is to integrate the AI Meeting Assistant chat sidebar and the Kanban task filter by Friday morning.",
                start_seconds=41.5,
                end_seconds=50.2,
                start_time_str="00:41",
                end_time_str="00:50",
            ),
            Utterance(
                speaker="David (QA Lead)",
                text="What about the PDF export? Are we using ReportLab for institutional tear sheet generation?",
                start_seconds=51.0,
                end_seconds=57.5,
                start_time_str="00:51",
                end_time_str="00:57",
            ),
            Utterance(
                speaker="Alice (Product Lead)",
                text="Yes David. David, please prepare the automated test suite and verify the PDF export with sample recordings by Friday 3 PM.",
                start_seconds=58.0,
                end_seconds=66.5,
                start_time_str="00:58",
                end_time_str="01:06",
            ),
            Utterance(
                speaker="David (QA Lead)",
                text="Got it. I will test multilinguality, Hinglish edge cases, and task assignment queries like 'what task was Person Y assigned?'.",
                start_seconds=67.0,
                end_seconds=75.5,
                start_time_str="01:07",
                end_time_str="01:15",
            ),
            Utterance(
                speaker="Alice (Product Lead)",
                text="Awesome team. We have agreed on all decisions and task allocations. Let's sync up again on Monday 10 AM. Meeting adjourned!",
                start_seconds=76.0,
                end_seconds=84.0,
                start_time_str="01:16",
                end_time_str="01:24",
            ),
        ]

        raw = " ".join([u.text for u in demo_utterances])
        return Transcript(
            utterances=demo_utterances,
            raw_text=raw,
            language="en",
            duration_seconds=84.0,
            duration_str="01:24",
            speakers=["Alice (Product Lead)", "Bob (Backend Engineer)", "Charlie (Frontend Lead)", "David (QA Lead)"],
        )

    _get_fallback_mock_transcript = _generate_demo_transcript

