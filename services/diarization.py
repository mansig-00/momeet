"""
AlgoEdge MeetMinutes AI — Speaker Diarization & Name Resolution Service
========================================================================
Refines speaker labels, maps participant names from verbal context and LLM,
and calculates speaker talk-time analytics.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional
from core.models import Transcript, SpeakerStat, ActionItem


class DiarizationService:
    """Enhances raw speaker labels and computes talk-time metrics."""

    @staticmethod
    def resolve_speaker_names(
        transcript: Transcript,
        known_participants: Optional[List[str]] = None,
        speaker_mapping: Optional[Dict[str, str]] = None,
    ) -> Transcript:
        """
        Maps generic 'Speaker 1', 'Speaker 2' labels to real human names
        using explicit mapping, introduction patterns, and dialogue context.
        """
        if not transcript.utterances:
            return transcript

        mapping: Dict[str, str] = {}

        # 1. Apply explicit speaker mapping if provided (e.g. from LLM)
        if speaker_mapping:
            for k, v in speaker_mapping.items():
                if v and v.strip() and v.strip().lower() != k.strip().lower():
                    mapping[k.strip()] = v.strip()

        # Build lookup of clean participant names if known
        clean_known: Dict[str, str] = {}  # first_name_lower -> full_participant_name
        if known_participants:
            for p in known_participants:
                p_clean = p.strip()
                if not p_clean:
                    continue
                # Extract first name / core name (e.g. "Aisha" from "Aisha (Team Leader)")
                first_name = re.split(r"[\s\(\[\-]", p_clean)[0].strip()
                if first_name:
                    clean_known[first_name.lower()] = p_clean

        # 2. Look for self-introductions in utterances
        # e.g., "This is Aisha", "I am Rahul", "My name is Priya", "Aisha speaking"
        for u in transcript.utterances:
            if u.speaker in mapping:
                continue
            text = u.text
            match = re.search(
                r"(?:this is|i am|i'm|my name is|here is)\s+([A-Za-z]+)",
                text,
                re.IGNORECASE,
            )
            if match:
                raw_name = match.group(1).strip()
                resolved = clean_known.get(raw_name.lower(), raw_name.capitalize())
                mapping[u.speaker] = resolved

        # 3. Look for conversational address & response patterns
        # e.g., Speaker 1: "Rahul, how is the marketing work going?" -> Speaker 2 replies -> Speaker 2 is Rahul
        for i in range(len(transcript.utterances) - 1):
            curr_u = transcript.utterances[i]
            next_u = transcript.utterances[i + 1]

            if next_u.speaker in mapping or next_u.speaker == curr_u.speaker:
                continue

            # Check if curr_u addresses someone at the start or end of a sentence
            # e.g., "Priya, did you get the auditorium?" or "How is the venue, Priya?"
            addr_match = re.search(
                r"(?:^|[.?!]\s+)(?:hey|hi|hello|so|well)?\s*([A-Za-z]+)[,\?]\s+(?:how|what|can you|could you|did you|will you|where|are you|is the|please)",
                curr_u.text,
                re.IGNORECASE,
            )
            if not addr_match:
                addr_match = re.search(
                    r"(?:work going|update on that|status of that|thoughts)[,\s]+([A-Za-z]+)\?",
                    curr_u.text,
                    re.IGNORECASE,
                )

            if addr_match:
                addressed_name = addr_match.group(1).strip()
                if addressed_name.lower() in clean_known:
                    mapping[next_u.speaker] = clean_known[addressed_name.lower()]
                elif len(addressed_name) > 2 and addressed_name.capitalize() not in ["What", "How", "When", "Where", "Why", "Can", "Could"]:
                    mapping[next_u.speaker] = addressed_name.capitalize()

        # 4. Fallback: if known_participants exist and exactly match the number of unique generic speakers
        generic_speakers = sorted(list(set(
            u.speaker for u in transcript.utterances if u.speaker.startswith("Speaker") and u.speaker not in mapping
        )))
        if known_participants and generic_speakers:
            unassigned_known = [p for p in known_participants if p not in mapping.values()]
            if len(generic_speakers) <= len(unassigned_known):
                for idx, g_spk in enumerate(generic_speakers):
                    mapping[g_spk] = unassigned_known[idx]

        # 5. Apply the mapping to all utterances and update speaker list
        if mapping:
            for u in transcript.utterances:
                if u.speaker in mapping:
                    u.speaker = mapping[u.speaker]
            transcript.speakers = list(dict.fromkeys(u.speaker for u in transcript.utterances))

        return transcript

    @staticmethod
    def calculate_speaker_stats(transcript: Transcript, action_items: List[ActionItem] | None = None) -> List[SpeakerStat]:
        """Calculates talk time duration, percentage, and assigned task count per speaker."""
        if not transcript.utterances:
            return []

        stats_dict: Dict[str, Dict[str, float]] = {}
        total_duration = max(transcript.duration_seconds, 1.0)

        for u in transcript.utterances:
            spk = u.speaker
            if spk not in stats_dict:
                stats_dict[spk] = {"talk_time": 0.0, "count": 0}

            dur = max(0.0, u.end_seconds - u.start_seconds)
            stats_dict[spk]["talk_time"] += dur
            stats_dict[spk]["count"] += 1

        # Count assigned tasks per person
        task_counts: Dict[str, int] = {}
        if action_items:
            for item in action_items:
                assignee = item.assignee or ""
                assignee_core = re.split(r"[\s\(\[\-]", assignee)[0].strip().lower()
                for spk in stats_dict.keys():
                    spk_core = re.split(r"[\s\(\[\-]", spk)[0].strip().lower()
                    if (
                        assignee.lower() in spk.lower()
                        or spk.lower() in assignee.lower()
                        or (assignee_core and assignee_core == spk_core)
                    ):
                        task_counts[spk] = task_counts.get(spk, 0) + 1

        result = []
        for spk, data in stats_dict.items():
            t_sec = data["talk_time"]
            pct = round((t_sec / total_duration) * 100.0, 1)
            result.append(
                SpeakerStat(
                    speaker_name=spk,
                    talk_time_seconds=round(t_sec, 1),
                    talk_percentage=pct,
                    utterance_count=int(data["count"]),
                    assigned_tasks_count=task_counts.get(spk, 0),
                )
            )

        result.sort(key=lambda x: x.talk_time_seconds, reverse=True)
        return result

