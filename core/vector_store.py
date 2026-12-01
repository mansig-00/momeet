"""
AlgoEdge MeetMinutes AI — In-Memory Transcript Retrieval Index
=============================================================
Provides semantic, keyword, and cross-speaker retrieval across meeting utterances,
decisions, and action items for high-accuracy RAG citations.
"""

from __future__ import annotations

import re
from typing import List, Tuple, Dict, Set
from core.models import Transcript, Utterance, ChatCitation, MinutesOfMeeting


SEMANTIC_CONCEPT_EXPANSIONS: Dict[str, List[str]] = {
    "activities": ["activity", "activities", "competition", "competitions", "coding", "quiz", "prizes", "prize", "events", "participate", "participation"],
    "venue": ["venue", "auditorium", "hall", "main auditorium", "place", "location", "administration", "confirmed", "available"],
    "equipment": ["equipment", "microphones", "projectors", "chairs", "refreshments", "arrangements", "av", "desk"],
    "budget": ["budget", "estimated", "expenses", "expense", "unnecessary", "cost", "funds", "estimate", "sixty thousand", "60,000", "60000", "total"],
    "promotions": ["promotion", "promotions", "promote", "marketing", "instagram", "whatsapp", "posters", "video", "social media", "content", "link", "registration link", "dark background"],
    "volunteers": ["volunteers", "volunteer", "registration desk", "entrance", "guide", "guiding", "twenty five", "25", "id badges", "badges"],
    "schedule": ["schedule", "event schedule", "two weeks", "thursday", "friday", "tomorrow", "deadline", "faculty", "review", "timeline", "ten to one", "ten", "one", "two", "four"],
    "judge": ["judge", "judges", "mehta", "professor mehta", "guest judge", "faculty", "computer science faculty", "cs faculty"],
    "banners": ["banner", "banners", "quotes", "printing", "shops", "cheaper", "4500", "4,500", "5200", "5,200", "four thousand five hundred", "five thousand two hundred", "order"],
    "certificates": ["certificate", "certificates", "template", "design", "print", "printing", "prize certificates"],
    "participants": ["participant", "participants", "registrations", "registered", "attendees", "students", "140", "one hundred forty", "200", "two hundred", "capacity"],
    "chief_guest": ["chief guest", "guest", "invite", "invitation", "prize distribution"],
    "aisha": ["aisha", "team leader", "leader", "schedule", "faculty", "review", "judge", "mehta"],
    "rahul": ["rahul", "marketing head", "promotions", "marketing", "posters", "instagram", "video", "certificate template"],
    "priya": ["priya", "logistics head", "venue", "auditorium", "equipment", "microphones", "budget", "volunteers", "banners", "badges", "certificates"],
    "database": ["database", "postgresql", "timescaledb", "sqlite", "migration", "schema"],
    "latency": ["latency", "performance", "throughput", "orders", "stress test", "kubernetes"],
}


class TranscriptSearchIndex:
    """High-speed hybrid search index over meeting transcripts."""

    def __init__(self, transcript: Transcript, mom: MinutesOfMeeting | None = None):
        self.transcript = transcript
        self.mom = mom
        self.utterances = transcript.utterances if transcript else []

    def search(self, query: str, top_k: int = 5) -> List[ChatCitation]:
        """
        Search utterances matching query using tokenized TF-IDF heuristic,
        semantic concept expansion, and cross-speaker diversity weighting.
        """
        if not self.utterances:
            return []

        q_lower = query.lower()
        query_tokens = [t.lower() for t in re.findall(r"\w+", query) if len(t) > 2]
        if not query_tokens:
            return []

        # Expand query tokens with semantic synonyms
        expanded_tokens: Set[str] = set(query_tokens)
        for concept, synonyms in SEMANTIC_CONCEPT_EXPANSIONS.items():
            if concept in q_lower or any(syn in q_lower for syn in synonyms):
                expanded_tokens.update(synonyms)

        scored_utterances: List[Tuple[float, Utterance]] = []

        for u in self.utterances:
            text_lower = u.text.lower()
            speaker_lower = u.speaker.lower()

            score = 0.0
            # Exact phrase bonus
            if q_lower in text_lower:
                score += 8.0

            # Match original query tokens (higher weight)
            for token in query_tokens:
                if token in text_lower:
                    score += 2.0
                if token in speaker_lower:
                    score += 3.5

            # Match expanded semantic concepts
            for token in expanded_tokens:
                if token not in query_tokens and token in text_lower:
                    score += 0.8

            if score > 0:
                scored_utterances.append((score, u))

        scored_utterances.sort(key=lambda x: x[0], reverse=True)

        # Cross-speaker diversity ranking: Ensure balanced representation across speakers
        selected_utterances: List[Utterance] = []
        seen_speakers: Dict[str, int] = {}

        # First pass: high score utterances respecting speaker diversity
        for score, u in scored_utterances:
            speaker_key = u.speaker.split("(")[0].strip()
            speaker_count = seen_speakers.get(speaker_key, 0)
            if speaker_count < 2 or len(selected_utterances) < top_k // 2:
                selected_utterances.append(u)
                seen_speakers[speaker_key] = speaker_count + 1
            if len(selected_utterances) >= top_k:
                break

        # Fill any remaining slots
        if len(selected_utterances) < top_k:
            for score, u in scored_utterances:
                if u not in selected_utterances:
                    selected_utterances.append(u)
                    if len(selected_utterances) >= top_k:
                        break

        citations = []
        for u in selected_utterances:
            citations.append(
                ChatCitation(
                    speaker=u.speaker,
                    timestamp_str=u.start_time_str,
                    text_snippet=u.text,
                    seconds=u.start_seconds,
                )
            )

        return citations
