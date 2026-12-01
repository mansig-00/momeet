"""
AlgoEdge MeetMinutes AI — Core Data Models & Schemas
===================================================
Pydantic schemas for Meetings, Transcripts, Minutes of Meeting (MoM),
Action Items by Person, Key Decisions, and Agent Chat.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class Utterance(BaseModel):
    """Represents a single spoken segment by a participant."""
    speaker: str = Field(description="Name or label of the speaker (e.g. Alice, Bob, Speaker 1)")
    text: str = Field(description="Spoken text content")
    start_seconds: float = Field(description="Start time in seconds from meeting beginning")
    end_seconds: float = Field(description="End time in seconds from meeting beginning")
    start_time_str: str = Field(default="00:00", description="Formatted timestamp MM:SS or HH:MM:SS")
    end_time_str: str = Field(default="00:00", description="Formatted timestamp MM:SS or HH:MM:SS")
    confidence: float = Field(default=1.0, description="Transcription confidence score 0.0-1.0")


class Transcript(BaseModel):
    """Complete timestamped and diarized meeting transcript."""
    meeting_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    utterances: List[Utterance] = Field(default_factory=list)
    raw_text: str = Field(default="", description="Full unbroken transcript text")
    language: str = Field(default="en", description="Detected or configured meeting language")
    duration_seconds: float = Field(default=0.0)
    duration_str: str = Field(default="00:00")
    speakers: List[str] = Field(default_factory=list)

    def to_formatted_text(self) -> str:
        """Returns readable script formatted transcript."""
        lines = []
        for u in self.utterances:
            lines.append(f"[{u.start_time_str} - {u.end_time_str}] {u.speaker}: {u.text}")
        return "\n".join(lines)


class ActionItem(BaseModel):
    """A specific task or action item assigned to an individual person."""
    task_id: str = Field(default_factory=lambda: f"TASK-{str(uuid.uuid4())[:6].upper()}")
    task_description: str = Field(description="Clear, actionable task summary")
    assignee: str = Field(description="Person assigned to the task (e.g. 'Person Y', 'Alice', 'Bob')")
    deadline: Optional[str] = Field(default="TBD", description="Agreed deadline or timeline")
    priority: Literal["HIGH", "MEDIUM", "LOW"] = Field(default="MEDIUM")
    context: str = Field(default="", description="Discussion context or direct quote from meeting")
    timestamp: str = Field(default="", description="Timestamp where this assignment was discussed")
    status: Literal["TODO", "IN_PROGRESS", "DONE"] = Field(default="TODO")


class DecisionItem(BaseModel):
    """A strategic decision or agreement made during the meeting."""
    decision_id: str = Field(default_factory=lambda: f"DEC-{str(uuid.uuid4())[:6].upper()}")
    topic: str = Field(description="Subject or area of the decision")
    decision: str = Field(description="What was decided")
    rationale: str = Field(default="", description="Why this decision was made")
    proposed_by: Optional[str] = Field(default=None, description="Person who initiated or proposed it")
    timestamp: str = Field(default="", description="Timestamp in meeting")


class AgendaTopic(BaseModel):
    """A distinct agenda topic discussed during the meeting."""
    topic: str = Field(description="Topic title")
    summary: str = Field(description="Summary of discussion for this topic")
    key_points: List[str] = Field(default_factory=list, description="Bullet points of discussion")
    time_range: str = Field(default="", description="Time range (e.g. 02:15 - 12:40)")


class SpeakerStat(BaseModel):
    """Analytics on participant participation and engagement."""
    speaker_name: str
    talk_time_seconds: float = 0.0
    talk_percentage: float = 0.0
    utterance_count: int = 0
    assigned_tasks_count: int = 0


class MinutesOfMeeting(BaseModel):
    """Complete Structured Minutes of Meeting (MoM) schema."""
    meeting_id: str
    title: str = Field(default="Meeting Minutes")
    date: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    time: str = Field(default_factory=lambda: datetime.now().strftime("%H:%M"))
    duration_str: str = Field(default="00:00")
    participants: List[str] = Field(default_factory=list)
    executive_summary: str = Field(description="High-level 2-3 paragraph executive summary of the meeting")
    agenda_topics: List[AgendaTopic] = Field(default_factory=list)
    decisions: List[DecisionItem] = Field(default_factory=list)
    action_items: List[ActionItem] = Field(default_factory=list, description="All assigned tasks segregated by person")
    open_questions: List[str] = Field(default_factory=list, description="Unresolved topics or follow-ups")
    next_steps: List[str] = Field(default_factory=list)
    speaker_stats: List[SpeakerStat] = Field(default_factory=list)


class ChatCitation(BaseModel):
    """A citation referencing a specific utterance timestamp in the transcript."""
    speaker: str
    timestamp_str: str
    text_snippet: str
    seconds: float


class ChatMessage(BaseModel):
    """A conversational message in the AI Meeting Assistant chat."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))
    citations: List[ChatCitation] = Field(default_factory=list)


class Meeting(BaseModel):
    """Top-level Meeting Entity encapsulating audio, transcript, MoM, and chat."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str = Field(default="Untitled Meeting")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    audio_file_path: Optional[str] = None
    audio_filename: Optional[str] = None
    transcript: Optional[Transcript] = None
    mom: Optional[MinutesOfMeeting] = None
    chat_history: List[ChatMessage] = Field(default_factory=list)
