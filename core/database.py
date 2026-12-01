"""
AlgoEdge MeetMinutes AI - Local SQLite Database Handler
======================================================
Stores meetings, transcripts, structured MoMs, action item statuses,
and conversational chat histories persistently.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional
from pathlib import Path
from loguru import logger

from config import DB_PATH
from core.models import Meeting, Transcript, MinutesOfMeeting, ChatMessage


class MeetingDatabase:
    """SQLite Database manager for meeting intelligence storage."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Initializes database schema if not present."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS meetings (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    audio_file_path TEXT,
                    audio_filename TEXT,
                    duration_str TEXT,
                    transcript_json TEXT,
                    mom_json TEXT,
                    chat_history_json TEXT
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            conn.commit()

    def save_meeting(self, meeting: Meeting) -> None:
        """Insert or update a meeting record."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO meetings (
                    id, title, created_at, audio_file_path, audio_filename,
                    duration_str, transcript_json, mom_json, chat_history_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                meeting.id,
                meeting.title,
                meeting.created_at,
                meeting.audio_file_path,
                meeting.audio_filename,
                meeting.transcript.duration_str if meeting.transcript else (meeting.mom.duration_str if meeting.mom else "00:00"),
                json.dumps(meeting.transcript.model_dump()) if meeting.transcript else None,
                json.dumps(meeting.mom.model_dump()) if meeting.mom else None,
                json.dumps([m.model_dump() for m in meeting.chat_history]),
            ))
            conn.commit()

    def get_meeting(self, meeting_id: str) -> Optional[Meeting]:
        """Fetch a complete meeting instance by ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,))
            row = cursor.fetchone()
            if not row:
                return None

            transcript = None
            if row["transcript_json"]:
                transcript = Transcript(**json.loads(row["transcript_json"]))

            mom = None
            if row["mom_json"]:
                mom = MinutesOfMeeting(**json.loads(row["mom_json"]))

            chat_history = []
            if row["chat_history_json"]:
                chat_data = json.loads(row["chat_history_json"])
                chat_history = [ChatMessage(**m) for m in chat_data]

            return Meeting(
                id=row["id"],
                title=row["title"],
                created_at=row["created_at"],
                audio_file_path=row["audio_file_path"],
                audio_filename=row["audio_filename"],
                transcript=transcript,
                mom=mom,
                chat_history=chat_history,
            )

    def list_meetings(self) -> List[Dict[str, Any]]:
        """List all saved meetings ordered by creation date descending."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, title, created_at, audio_filename, duration_str,
                       CASE WHEN transcript_json IS NOT NULL THEN 1 ELSE 0 END as has_transcript,
                       CASE WHEN mom_json IS NOT NULL THEN 1 ELSE 0 END as has_mom
                FROM meetings ORDER BY created_at DESC
            """)
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def delete_meeting(self, meeting_id: str) -> bool:
        """Delete a meeting record and its associated local audio file if not shared."""
        meeting = self.get_meeting(meeting_id)
        if meeting and meeting.audio_file_path:
            try:
                audio_p = Path(meeting.audio_file_path)
                if audio_p.exists() and audio_p.is_file():
                    with self._get_connection() as conn:
                        cursor = conn.cursor()
                        cursor.execute(
                            "SELECT COUNT(*) FROM meetings WHERE audio_file_path = ? AND id != ?",
                            (meeting.audio_file_path, meeting_id),
                        )
                        other_refs = cursor.fetchone()[0]
                    if other_refs == 0:
                        audio_p.unlink(missing_ok=True)
            except Exception as e:
                logger.warning(f"Could not remove audio file {meeting.audio_file_path}: {e}")

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM meetings WHERE id = ?", (meeting_id,))
            conn.commit()
            deleted = cursor.rowcount > 0
            if deleted:
                logger.info(f"Meeting {meeting_id} deleted successfully from database.")
            return deleted

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Retrieve a system or application setting from the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM app_settings WHERE key = ?", (key,))
            row = cursor.fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        """Persist a system or application setting in the database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)",
                (key, value),
            )
            conn.commit()

    def update_action_item_status(self, meeting_id: str, task_id: str, new_status: str) -> bool:
        """Update the status of a specific action item in the saved MoM."""
        meeting = self.get_meeting(meeting_id)
        if not meeting or not meeting.mom:
            return False

        updated = False
        for item in meeting.mom.action_items:
            if item.task_id == task_id:
                item.status = new_status  # type: ignore
                updated = True
                break

        if updated:
            self.save_meeting(meeting)
            return True
        return False


# Singleton database instance
db = MeetingDatabase()
