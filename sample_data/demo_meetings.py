"""
AlgoEdge MeetMinutes AI — Demo Meetings & Sample Datasets
=========================================================
Pre-configured realistic enterprise meeting datasets allowing immediate
zero-configuration testing of MoM generation, task allocation (e.g. Person Y queries),
AI Agent Q&A, and PDF exporting.
"""

from __future__ import annotations

import os
import wave
import struct
import math
from typing import List, Dict
from core.models import (
    Meeting,
    Transcript,
    Utterance,
    MinutesOfMeeting,
    ActionItem,
    DecisionItem,
    AgendaTopic,
    SpeakerStat,
    ChatMessage,
    ChatCitation,
)


def generate_synthetic_audio(output_path: str, duration_sec: int = 15) -> str:
    """Generates a clean synthetic audio wav file with tone cadence for demo playback."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    if os.path.exists(output_path):
        return output_path

    sample_rate = 16000
    n_samples = int(sample_rate * duration_sec)
    
    with wave.open(output_path, 'w') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        
        # Create subtle pitch variations simulating conversational cadence
        for i in range(n_samples):
            t = i / sample_rate
            # Base harmonic frequency modulation
            freq = 220.0 + 80.0 * math.sin(2 * math.pi * 0.5 * t) + 40.0 * math.sin(2 * math.pi * 1.8 * t)
            # Amplitude modulation for pauses between "words"
            envelope = 0.5 + 0.5 * math.sin(2 * math.pi * 1.2 * t)
            sample_val = int(32767.0 * 0.3 * envelope * math.sin(2 * math.pi * freq * t))
            wav_file.writeframes(struct.pack('<h', sample_val))
            
    return output_path


def get_demo_meeting_techspark_1() -> Meeting:
    """
    TechSpark Meeting 1: Kickoff
    Participants: Aisha (Team Leader), Rahul (Marketing Head), Priya (Logistics Head)
    Audio: techspark_meeting_1.mp3 (137s)
    """
    meeting_id = "TECH-FEST-001"
    utterances = [
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Good morning everyone. Let's start our first planning meeting for TechSpark. We're planning a coding competition, a quiz, and prizes. Today we decide promotion, venue, budget, and schedule. Rahul, how should we reach students?",
            start_seconds=0.0,
            end_seconds=18.2,
            start_time_str="00:00",
            end_time_str="00:18",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="I suggest we promote the event through Instagram, WhatsApp groups, and posters. I'll prepare posters and content by Friday. Every post will carry the registration link so students can sign up directly.",
            start_seconds=18.5,
            end_seconds=32.8,
            start_time_str="00:18",
            end_time_str="00:32",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="That sounds good, Rahul. Priya, what is the situation with the venue?",
            start_seconds=33.1,
            end_seconds=39.5,
            start_time_str="00:33",
            end_time_str="00:39",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="Main auditorium is available on the proposed date, but we don't have final approval yet. I'll contact administration and get final confirmation by tomorrow.",
            start_seconds=39.8,
            end_seconds=54.2,
            start_time_str="00:39",
            end_time_str="00:54",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Perfect. Please prepare an estimated budget so we can avoid unnecessary expenses. We should know the cost of prizes, printing and refreshments before we spend anything.",
            start_seconds=54.5,
            end_seconds=66.8,
            start_time_str="00:54",
            end_time_str="01:06",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="I'll send budget estimate in our group. I'll include all the major items so nothing surprises us later. You will have it tomorrow.",
            start_seconds=67.1,
            end_seconds=77.5,
            start_time_str="01:07",
            end_time_str="01:17",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Thank you. What else is pending on the logistics side?",
            start_seconds=77.8,
            end_seconds=82.2,
            start_time_str="01:17",
            end_time_str="01:22",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="We still need to arrange microphones, projectors, chairs, and refreshments. We also need an entrance registration desk and a volunteers list. I will handle all of this by tomorrow as well.",
            start_seconds=82.5,
            end_seconds=96.4,
            start_time_str="01:22",
            end_time_str="01:36",
            confidence=0.98,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="On volunteers, many juniors want to help, so getting enough names should not be difficult.",
            start_seconds=96.7,
            end_seconds=103.2,
            start_time_str="01:36",
            end_time_str="01:43",
            confidence=0.97,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="That's encouraging. Now the schedule. I'll coordinate with the faculty and finalize the event schedule by Thursday. My idea is coding in the morning, the quiz after lunch, and prizes at the end of the day.",
            start_seconds=103.5,
            end_seconds=119.8,
            start_time_str="01:43",
            end_time_str="01:59",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="That order works for the auditorium. The quiz needs the projector, so the afternoon is better anyway.",
            start_seconds=120.1,
            end_seconds=125.8,
            start_time_str="02:00",
            end_time_str="02:05",
            confidence=0.98,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="We can also create a short promotional video to attract more students. It would highlight the coding competition, the quiz, and the prizes. I'll share the promotional draft before publishing.",
            start_seconds=126.1,
            end_seconds=135.5,
            start_time_str="02:06",
            end_time_str="02:15",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Good idea, Rahul. Please don't publish anything until we have all seen it. One thing I don't know yet: how many participants should we expect?",
            start_seconds=135.8,
            end_seconds=142.2,
            start_time_str="02:15",
            end_time_str="02:22",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="I'm not sure. It depends on how many students register, so we'll know better after the posters go out.",
            start_seconds=142.5,
            end_seconds=148.8,
            start_time_str="02:22",
            end_time_str="02:28",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Okay, let's keep that as an open question. Everyone has their tasks. Let's meet again on Friday to review our progress. The meeting is concluded.",
            start_seconds=149.1,
            end_seconds=156.8,
            start_time_str="02:29",
            end_time_str="02:37",
            confidence=0.99,
        ),
    ]

    raw_text = " ".join([u.text for u in utterances])

    transcript = Transcript(
        meeting_id=meeting_id,
        utterances=utterances,
        raw_text=raw_text,
        language="en",
        duration_seconds=137.0,
        duration_str="02:17",
        speakers=["Aisha (Team Leader)", "Rahul (Marketing Head)", "Priya (Logistics Head)"],
    )

    mom = MinutesOfMeeting(
        meeting_id=meeting_id,
        title="TechSpark: Kickoff",
        date="2026-10-21",
        time="10:00",
        duration_str="02:17",
        participants=["Aisha (Team Leader)", "Rahul (Marketing Head)", "Priya (Logistics Head)"],
        executive_summary=(
            "The organising committee convened the first planning meeting for TechSpark, a college tech fest "
            "featuring a coding competition, a quiz, and winner prizes. The team aligned on promotional channels, "
            "venue booking, budget estimation, and event scheduling.\n\n"
            "Key outcomes include launching multi-channel promotions across Instagram, WhatsApp, and physical posters "
            "with mandatory registration links, securing the Main Auditorium with full AV and seating arrangements, "
            "enforcing budget preparation to avoid unnecessary expenses, and setting the schedule: coding in the morning, "
            "quiz in the afternoon, and prize distribution at the end of the day."
        ),
        agenda_topics=[
            AgendaTopic(
                topic="Promotions & Marketing Outreach",
                summary="Marketing strategy via Instagram, WhatsApp groups, posters with registration links, and promo video.",
                key_points=[
                    "Rahul proposed Instagram, WhatsApp, and on-campus posters",
                    "Aisha confirmed all promotional posts must carry the direct registration link",
                    "Rahul to share promotional video draft highlighting coding competition, quiz, and prizes before publishing",
                ],
                time_range="00:00 - 00:33",
            ),
            AgendaTopic(
                topic="Venue Booking & Budget Control",
                summary="Main Auditorium status assessment, equipment requirements, and expense control directive.",
                key_points=[
                    "Main auditorium available on proposed date; admin confirmation due tomorrow",
                    "Priya to send comprehensive budget estimate in group covering prizes, printing, refreshments",
                    "Aisha directed budget estimation to avoid unnecessary expenses before spending",
                ],
                time_range="00:33 - 01:17",
            ),
            AgendaTopic(
                topic="Logistics & Volunteer Coordination",
                summary="Arranging AV equipment, seating, entrance registration desk, and volunteer roster.",
                key_points=[
                    "Equipment required: microphones, projectors, chairs, refreshments",
                    "Entrance registration desk and volunteer list to be handled by Priya by tomorrow",
                    "Rahul noted high junior interest, facilitating volunteer recruitment",
                ],
                time_range="01:17 - 01:43",
            ),
            AgendaTopic(
                topic="Event Schedule & Faculty Coordination",
                summary="Structuring competitions across the day and faculty schedule sign-off.",
                key_points=[
                    "Aisha proposed coding in the morning, quiz after lunch, and prizes at end of day",
                    "Priya confirmed order fits auditorium projector availability for the quiz",
                    "Aisha to coordinate with faculty and finalize event schedule by Thursday",
                    "Team progress review scheduled for Friday",
                ],
                time_range="01:43 - 02:37",
            ),
        ],
        decisions=[
            DecisionItem(
                decision_id="DEC-TS1-01",
                topic="Event Structure & Competitions",
                decision="Organize a coding competition in the morning, a quiz after lunch, and prize distribution at the end of the day",
                rationale="Optimizes student participation and aligns with auditorium projector usage during the afternoon quiz",
                proposed_by="Aisha (Team Leader)",
                timestamp="01:44",
            ),
            DecisionItem(
                decision_id="DEC-TS1-02",
                topic="Marketing & Registration Strategy",
                decision="Promote tech fest through Instagram, WhatsApp groups, posters, and short promo video with mandatory registration links in every post",
                rationale="Ensures broad student awareness and seamless direct enrollment from social feeds and posters",
                proposed_by="Rahul (Marketing Head)",
                timestamp="00:19",
            ),
            DecisionItem(
                decision_id="DEC-TS1-03",
                topic="Venue Selection & Arrangements",
                decision="Utilize Main Auditorium with full AV setup (microphones, projectors, chairs, refreshments), registration desk, and volunteer guides",
                rationale="Provides sufficient capacity and structured reception flow for attendees",
                proposed_by="Priya (Logistics Head)",
                timestamp="00:40",
            ),
            DecisionItem(
                decision_id="DEC-TS1-04",
                topic="Budget Discipline",
                decision="Require estimated budget covering prizes, printing, and refreshments before committing any funds",
                rationale="Prevents unnecessary expenses and ensures financial accountability",
                proposed_by="Aisha (Team Leader)",
                timestamp="00:55",
            ),
        ],
        action_items=[
            ActionItem(
                task_id="TASK-TS1-01",
                task_description="Prepare posters and Instagram/WhatsApp promotional content with registration links",
                assignee="Rahul (Marketing Head)",
                deadline="Friday",
                priority="HIGH",
                context="Rahul: I suggest we promote the event through Instagram, WhatsApp groups, and posters. I'll prepare posters and content by Friday.",
                timestamp="00:19",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS1-02",
                task_description="Create short promotional video highlighting coding competition, quiz, and prizes, and share draft before publishing",
                assignee="Rahul (Marketing Head)",
                deadline="Friday",
                priority="MEDIUM",
                context="Rahul: We can also create a short promotional video... I'll share the promotional draft before publishing.",
                timestamp="02:06",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS1-03",
                task_description="Contact administration and obtain final confirmation for the Main Auditorium",
                assignee="Priya (Logistics Head)",
                deadline="Tomorrow",
                priority="HIGH",
                context="Priya: Main auditorium is available on the proposed date, but we don't have final approval yet. I'll contact administration and get final confirmation by tomorrow.",
                timestamp="00:40",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS1-04",
                task_description="Prepare and send estimated budget in group covering prizes, printing, and refreshments",
                assignee="Priya (Logistics Head)",
                deadline="Tomorrow",
                priority="HIGH",
                context="Priya: I'll send budget estimate in our group. I'll include all the major items so nothing surprises us later. You will have it tomorrow.",
                timestamp="01:07",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS1-05",
                task_description="Arrange microphones, projectors, chairs, refreshments, entrance registration desk, and volunteers list",
                assignee="Priya (Logistics Head)",
                deadline="Tomorrow",
                priority="HIGH",
                context="Priya: We still need to arrange microphones, projectors, chairs, and refreshments. We also need an entrance registration desk and a volunteers list.",
                timestamp="01:23",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS1-06",
                task_description="Coordinate with faculty and finalize the event schedule",
                assignee="Aisha (Team Leader)",
                deadline="Thursday",
                priority="HIGH",
                context="Aisha: I'll coordinate with the faculty and finalize the event schedule by Thursday.",
                timestamp="01:44",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS1-07",
                task_description="Lead team progress review meeting on Friday",
                assignee="Aisha (Team Leader)",
                deadline="Friday",
                priority="MEDIUM",
                context="Aisha: Everyone has their tasks. Let's meet again on Friday to review our progress.",
                timestamp="02:29",
                status="TODO",
            ),
        ],
        open_questions=[
            "How many participants should we expect for the event? (To be evaluated once posters and registration links are circulated)",
        ],
        next_steps=[
            "Priya: Send venue confirmation and budget estimate in team group by tomorrow",
            "Aisha: Coordinate with faculty to finalize event schedule by Thursday",
            "Rahul: Prepare posters and promotional video draft by Friday",
            "Team: Reconvene for progress review meeting on Friday",
        ],
        speaker_stats=[
            SpeakerStat(speaker_name="Aisha (Team Leader)", talk_time_seconds=58.0, talk_percentage=42.3, utterance_count=6, assigned_tasks_count=2),
            SpeakerStat(speaker_name="Rahul (Marketing Head)", talk_time_seconds=38.0, talk_percentage=27.7, utterance_count=3, assigned_tasks_count=2),
            SpeakerStat(speaker_name="Priya (Logistics Head)", talk_time_seconds=41.0, talk_percentage=30.0, utterance_count=5, assigned_tasks_count=3),
        ],
    )

    return Meeting(
        id=meeting_id,
        title="TechSpark: Kickoff",
        created_at="2026-10-21T10:00:00",
        audio_filename="techspark_meeting_1.mp3",
        transcript=transcript,
        mom=mom,
        chat_history=[
            ChatMessage(
                role="assistant",
                content=(
                    "Welcome! I am your AI assistant for **TechSpark: Kickoff**.\n\n"
                    "You can ask me questions such as:\n"
                    "- *'What task was Rahul assigned?'*\n"
                    "- *'What did Priya say about the budget and venue?'*\n"
                    "- *'What activities and competitions are planned?'*\n"
                    "- *'What are all the deadlines agreed upon?'*"
                )
            )
        ],
    )


def get_demo_meeting_techspark_2() -> Meeting:
    """
    TechSpark Meeting 2: Mid-Week Progress Check
    Participants: Aisha (Team Leader), Rahul (Marketing Head), Priya (Logistics Head)
    Audio: techspark_meeting_2.mp3 (118s)
    """
    meeting_id = "TECHSPARK-002"
    utterances = [
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Hi everyone, thanks for joining. This is a quick progress check before our Friday review. Priya, did you get the auditorium confirmed?",
            start_seconds=0.0,
            end_seconds=9.2,
            start_time_str="00:00",
            end_time_str="00:09",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="Yes, the administration confirmed the Main Auditorium for the event date. I also sent the budget estimate in our group yesterday. The total is sixty thousand rupees, including prizes, printing, refreshments and equipment.",
            start_seconds=9.5,
            end_seconds=24.5,
            start_time_str="00:09",
            end_time_str="00:24",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Great work. I think sixty thousand is reasonable. Let's decide it: the budget is approved at sixty thousand rupees.",
            start_seconds=24.8,
            end_seconds=33.2,
            start_time_str="00:24",
            end_time_str="00:33",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="Noted. Microphones and projectors are booked from the college store, and the maintenance team will set the chairs. The registration desk will be at the main entrance.",
            start_seconds=33.5,
            end_seconds=46.5,
            start_time_str="00:33",
            end_time_str="00:46",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Perfect. Rahul, how is the marketing work going?",
            start_seconds=46.8,
            end_seconds=51.2,
            start_time_str="00:46",
            end_time_str="00:51",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="The posters are almost done. I have two designs and I'd like your opinion. I will finish the final version and the social media content by Friday, as planned.",
            start_seconds=51.5,
            end_seconds=63.5,
            start_time_str="00:51",
            end_time_str="01:03",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="I prefer the second design, the one with the dark background. It looks more like a tech event.",
            start_seconds=63.8,
            end_seconds=70.5,
            start_time_str="01:03",
            end_time_str="01:10",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="Great, I'll go ahead with the second design.",
            start_seconds=70.8,
            end_seconds=75.2,
            start_time_str="01:10",
            end_time_str="01:15",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="On my side, I met the faculty yesterday and the schedule is final. Coding competition from ten to one, quiz at two, prize distribution at four in the afternoon.",
            start_seconds=75.5,
            end_seconds=86.8,
            start_time_str="01:15",
            end_time_str="01:26",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="That fits the auditorium booking. One thing though, we don't have a judge for the coding competition yet.",
            start_seconds=87.1,
            end_seconds=93.5,
            start_time_str="01:27",
            end_time_str="01:33",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="You're right. I'll ask the computer science faculty and try to get a judge confirmed by Monday.",
            start_seconds=93.8,
            end_seconds=100.5,
            start_time_str="01:33",
            end_time_str="01:40",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="Once we have a judge, I can add their name to the posters. It will attract more students.",
            start_seconds=100.8,
            end_seconds=106.2,
            start_time_str="01:40",
            end_time_str="01:46",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Good point. Priya, can you get quotes for banners from two printing shops by Wednesday? We should compare prices before choosing.",
            start_seconds=106.5,
            end_seconds=114.5,
            start_time_str="01:46",
            end_time_str="01:54",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="Sure, I will collect two quotes for the banners by Wednesday and share them in the group.",
            start_seconds=114.8,
            end_seconds=120.5,
            start_time_str="01:54",
            end_time_str="02:00",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Thanks. Another open question: who will handle the prize certificates? Nobody has taken that so far.",
            start_seconds=120.8,
            end_seconds=126.5,
            start_time_str="02:00",
            end_time_str="02:06",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="I can design the certificate template if someone else prints them.",
            start_seconds=126.8,
            end_seconds=131.2,
            start_time_str="02:06",
            end_time_str="02:11",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Let's keep that open and decide on Friday. That's all for today. See you both at the review. Thanks, everyone.",
            start_seconds=131.5,
            end_seconds=138.2,
            start_time_str="02:11",
            end_time_str="02:18",
            confidence=0.99,
        ),
    ]

    raw_text = " ".join([u.text for u in utterances])

    transcript = Transcript(
        meeting_id=meeting_id,
        utterances=utterances,
        raw_text=raw_text,
        language="en",
        duration_seconds=118.0,
        duration_str="01:58",
        speakers=["Aisha (Team Leader)", "Rahul (Marketing Head)", "Priya (Logistics Head)"],
    )

    mom = MinutesOfMeeting(
        meeting_id=meeting_id,
        title="TechSpark: Progress Check",
        date="2026-10-23",
        time="14:00",
        duration_str="01:58",
        participants=["Aisha (Team Leader)", "Rahul (Marketing Head)", "Priya (Logistics Head)"],
        executive_summary=(
            "The organising committee held a mid-week progress check ahead of the Friday review. "
            "Priya confirmed the Main Auditorium has been formally approved and the budget estimate was submitted. "
            "The team officially approved the ₹60,000 budget, selected poster design 2 (dark background), "
            "and finalized the event competition schedule with faculty.\n\n"
            "Key ongoing action items include Aisha confirming a coding judge from the computer science faculty by Monday, "
            "Priya collecting quotes from two banner printing shops by Wednesday, and Rahul completing final posters and "
            "social media content by Friday. The prize certificate printing responsibility remains open for finalization on Friday."
        ),
        agenda_topics=[
            AgendaTopic(
                topic="Auditorium Approval & Budget Ratification",
                summary="Confirmation of Main Auditorium booking and official budget approval.",
                key_points=[
                    "Main Auditorium confirmed by college administration for the event date",
                    "Budget estimate of ₹60,000 covering prizes, printing, refreshments, and equipment officially approved",
                    "Microphones and projectors booked from college store; maintenance setting chairs",
                ],
                time_range="00:00 - 00:46",
            ),
            AgendaTopic(
                topic="Marketing Creative Selection",
                summary="Review of poster designs and timeline for social media collateral.",
                key_points=[
                    "Rahul presented two design options for event posters",
                    "Aisha selected design 2 (dark background) for stronger tech event aesthetic",
                    "Rahul to finalize poster and social content by Friday as planned",
                ],
                time_range="00:46 - 01:15",
            ),
            AgendaTopic(
                topic="Final Event Schedule & Coding Competition Judge",
                summary="Locking in event day timeline and securing technical evaluation judges.",
                key_points=[
                    "Schedule finalized with faculty: Coding 10:00-13:00, Quiz at 14:00, Prizes at 16:00",
                    "Priya noted absence of coding competition judge",
                    "Aisha committed to consulting CS faculty and confirming a judge by Monday",
                    "Rahul noted guest judge name will be highlighted on posters to boost registrations",
                ],
                time_range="01:15 - 01:46",
            ),
            AgendaTopic(
                topic="Banner Quotes & Prize Certificates",
                summary="Price comparison for promotional banners and assigning certificate responsibilities.",
                key_points=[
                    "Priya assigned to collect quotes from two printing shops by Wednesday to compare prices",
                    "Aisha raised open question on prize certificates; Rahul offered to design template if someone prints them",
                    "Certificate printing decision deferred to Friday review",
                ],
                time_range="01:46 - 02:18",
            ),
        ],
        decisions=[
            DecisionItem(
                decision_id="DEC-TS2-01",
                topic="Budget Approval",
                decision="Budget approved at sixty thousand rupees (₹60,000) covering prizes, printing, refreshments and equipment",
                rationale="Comprehensive estimate provides sufficient funding across all operational requirements while maintaining cost discipline",
                proposed_by="Aisha (Team Leader)",
                timestamp="00:25",
            ),
            DecisionItem(
                decision_id="DEC-TS2-02",
                topic="Marketing Poster Design",
                decision="Poster design 2 (dark background) chosen as the official promotional visual",
                rationale="Dark background aesthetic aligns more authentically with a technical coding and tech fest identity",
                proposed_by="Aisha (Team Leader)",
                timestamp="01:04",
            ),
            DecisionItem(
                decision_id="DEC-TS2-03",
                topic="Event Timeline Finalization",
                decision="Event schedule finalized: coding competition from 10:00 to 13:00, quiz at 14:00, prize distribution at 16:00",
                rationale="Aligned with faculty approval and matches auditorium booking availability",
                proposed_by="Aisha (Team Leader)",
                timestamp="01:16",
            ),
        ],
        action_items=[
            ActionItem(
                task_id="TASK-TS2-01",
                task_description="Ask computer science faculty and confirm a coding competition judge",
                assignee="Aisha (Team Leader)",
                deadline="Monday",
                priority="HIGH",
                context="Aisha: I'll ask the computer science faculty and try to get a judge confirmed by Monday.",
                timestamp="01:34",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS2-02",
                task_description="Collect quotes for banners from two printing shops and share in group",
                assignee="Priya (Logistics Head)",
                deadline="Wednesday",
                priority="MEDIUM",
                context="Priya: Sure, I will collect two quotes for the banners by Wednesday and share them in the group.",
                timestamp="01:55",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS2-03",
                task_description="Finish final version of posters (dark background) and social media content",
                assignee="Rahul (Marketing Head)",
                deadline="Friday",
                priority="HIGH",
                context="Rahul: I will finish the final version and the social media content by Friday, as planned.",
                timestamp="00:52",
                status="IN_PROGRESS",
            ),
            ActionItem(
                task_id="TASK-TS2-C1",
                task_description="Contact administration and confirm Main Auditorium booking",
                assignee="Priya (Logistics Head)",
                deadline="Tomorrow",
                priority="HIGH",
                context="Priya: Yes, the administration confirmed the Main Auditorium for the event date.",
                timestamp="00:10",
                status="DONE",
            ),
            ActionItem(
                task_id="TASK-TS2-C2",
                task_description="Prepare estimated budget and send in team group",
                assignee="Priya (Logistics Head)",
                deadline="Tomorrow",
                priority="HIGH",
                context="Priya: I also sent the budget estimate in our group yesterday. The total is sixty thousand rupees.",
                timestamp="00:10",
                status="DONE",
            ),
            ActionItem(
                task_id="TASK-TS2-C3",
                task_description="Book microphones, projectors and arrange chairs and registration desk",
                assignee="Priya (Logistics Head)",
                deadline="Tomorrow",
                priority="HIGH",
                context="Priya: Microphones and projectors are booked from the college store, and the maintenance team will set the chairs.",
                timestamp="00:34",
                status="DONE",
            ),
            ActionItem(
                task_id="TASK-TS2-C4",
                task_description="Coordinate with faculty and finalize event schedule",
                assignee="Aisha (Team Leader)",
                deadline="Thursday",
                priority="HIGH",
                context="Aisha: On my side, I met the faculty yesterday and the schedule is final.",
                timestamp="01:16",
                status="DONE",
            ),
        ],
        open_questions=[
            "Who handles prize certificates (Rahul can design template, printing unassigned)",
            "How many participants to expect (pending poster circulation and online registration tracking)",
        ],
        next_steps=[
            "Aisha: Confirm coding competition judge with CS faculty by Monday",
            "Priya: Collect two banner quotes from printing shops by Wednesday",
            "Rahul: Complete final posters and social media content by Friday",
            "Team: Reconvene for Friday progress review",
        ],
        speaker_stats=[
            SpeakerStat(speaker_name="Aisha (Team Leader)", talk_time_seconds=52.0, talk_percentage=44.1, utterance_count=7, assigned_tasks_count=1),
            SpeakerStat(speaker_name="Rahul (Marketing Head)", talk_time_seconds=30.0, talk_percentage=25.4, utterance_count=4, assigned_tasks_count=1),
            SpeakerStat(speaker_name="Priya (Logistics Head)", talk_time_seconds=36.0, talk_percentage=30.5, utterance_count=4, assigned_tasks_count=1),
        ],
    )

    return Meeting(
        id=meeting_id,
        title="TechSpark: Progress Check",
        created_at="2026-10-23T14:00:00",
        audio_filename="techspark_meeting_2.mp3",
        transcript=transcript,
        mom=mom,
        chat_history=[
            ChatMessage(
                role="assistant",
                content=(
                    "Welcome! I am your AI assistant for **TechSpark: Progress Check**.\n\n"
                    "You can ask me questions such as:\n"
                    "- *'What budget was approved?'*\n"
                    "- *'Which poster design was chosen?'*\n"
                    "- *'What is the final competition schedule?'*\n"
                    "- *'What task does Aisha have regarding the judge?'*\n"
                    "- *'What banner quotes is Priya collecting?'*"
                )
            )
        ],
    )


def get_demo_meeting_techspark_3() -> Meeting:
    """
    TechSpark Meeting 3: Friday Review
    Participants: Aisha (Team Leader), Rahul (Marketing Head), Priya (Logistics Head)
    Audio: techspark_meeting_3.mp3 (130s)
    """
    meeting_id = "TECHSPARK-003"
    utterances = [
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Good afternoon everyone. This is our Friday progress review. Rahul, you first. Do you have the promotional video?",
            start_seconds=0.0,
            end_seconds=6.5,
            start_time_str="00:00",
            end_time_str="00:06",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="Yes, the draft is ready, about forty seconds long. It shows the coding competition, the quiz, and the prizes, and ends with the registration link. The posters and social content are finished too.",
            start_seconds=6.8,
            end_seconds=18.5,
            start_time_str="00:06",
            end_time_str="00:18",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="I watched the draft. It looks good, but the text at the end is too small to read on a phone. Please make the registration link bigger.",
            start_seconds=18.8,
            end_seconds=27.2,
            start_time_str="00:18",
            end_time_str="00:27",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="Understood. I will fix that and publish the video on Saturday morning.",
            start_seconds=27.5,
            end_seconds=33.5,
            start_time_str="00:27",
            end_time_str="00:33",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Good. Priya, what's the logistics update?",
            start_seconds=33.8,
            end_seconds=38.2,
            start_time_str="00:33",
            end_time_str="00:38",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="The banner quotes came in. One shop quoted four thousand five hundred and the other five thousand two hundred. I recommend the cheaper one, since the quality looked the same.",
            start_seconds=38.5,
            end_seconds=49.8,
            start_time_str="00:38",
            end_time_str="00:49",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Agreed. That's decided: we will print the banners at the shop that quoted four thousand five hundred.",
            start_seconds=50.1,
            end_seconds=57.5,
            start_time_str="00:50",
            end_time_str="00:57",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="I'll place the order today. The volunteers list is ready too, with twenty five names. I'll prepare ID badges for all volunteers by Monday.",
            start_seconds=57.8,
            end_seconds=67.5,
            start_time_str="00:57",
            end_time_str="01:07",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Thank you, Priya. How many registrations do we have so far?",
            start_seconds=67.8,
            end_seconds=72.2,
            start_time_str="01:07",
            end_time_str="01:12",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="About one hundred and forty, mostly from the WhatsApp groups. I expect it to cross two hundred once the video is out.",
            start_seconds=72.5,
            end_seconds=81.8,
            start_time_str="01:12",
            end_time_str="01:21",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="That answers our earlier question about participant numbers. Priya, keep two hundred as the planning number for chairs and refreshments.",
            start_seconds=82.1,
            end_seconds=88.8,
            start_time_str="01:22",
            end_time_str="01:28",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="Okay, I will plan for two hundred participants.",
            start_seconds=89.1,
            end_seconds=93.5,
            start_time_str="01:29",
            end_time_str="01:33",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Next, the judge. The faculty suggested Professor Mehta for the coding competition, but he hasn't confirmed. I'll follow up and confirm him by Sunday.",
            start_seconds=93.8,
            end_seconds=102.5,
            start_time_str="01:33",
            end_time_str="01:42",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="Once he confirms, I'll add his name to the poster and the video description.",
            start_seconds=102.8,
            end_seconds=108.2,
            start_time_str="01:42",
            end_time_str="01:48",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Yes please. Rahul, you offered to design the prize certificate template. Can you send it by Tuesday? Priya, can you print them after that?",
            start_seconds=108.5,
            end_seconds=117.8,
            start_time_str="01:48",
            end_time_str="01:57",
            confidence=0.99,
        ),
        Utterance(
            speaker="Rahul (Marketing Head)",
            text="I'll send the certificate template by Tuesday.",
            start_seconds=118.1,
            end_seconds=121.5,
            start_time_str="01:58",
            end_time_str="02:01",
            confidence=0.98,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="And I will print the certificates once I receive it.",
            start_seconds=121.8,
            end_seconds=125.5,
            start_time_str="02:01",
            end_time_str="02:05",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="One last open question: should we invite a chief guest for the prize distribution? I don't know if we have the budget. Let's think about it and discuss next week.",
            start_seconds=125.8,
            end_seconds=134.8,
            start_time_str="02:05",
            end_time_str="02:14",
            confidence=0.99,
        ),
        Utterance(
            speaker="Priya (Logistics Head)",
            text="Fine by me. We can check what is left in the budget after printing.",
            start_seconds=135.1,
            end_seconds=139.5,
            start_time_str="02:15",
            end_time_str="02:19",
            confidence=0.98,
        ),
        Utterance(
            speaker="Aisha (Team Leader)",
            text="Great. We're in good shape. Let's meet again next Friday for a final review. The meeting is concluded.",
            start_seconds=139.8,
            end_seconds=147.5,
            start_time_str="02:19",
            end_time_str="02:27",
            confidence=0.99,
        ),
    ]

    raw_text = " ".join([u.text for u in utterances])

    transcript = Transcript(
        meeting_id=meeting_id,
        utterances=utterances,
        raw_text=raw_text,
        language="en",
        duration_seconds=130.0,
        duration_str="02:10",
        speakers=["Aisha (Team Leader)", "Rahul (Marketing Head)", "Priya (Logistics Head)"],
    )

    mom = MinutesOfMeeting(
        meeting_id=meeting_id,
        title="TechSpark: Friday Review",
        date="2026-10-25",
        time="16:00",
        duration_str="02:10",
        participants=["Aisha (Team Leader)", "Rahul (Marketing Head)", "Priya (Logistics Head)"],
        executive_summary=(
            "The organising committee convened for the Friday progress review to audit deliverable completion and finalize remaining items. "
            "Rahul presented the 40-second promotional video draft and confirmed posters and social media content are completed. "
            "Aisha requested enlarging the registration link text at the end of the video, which Rahul will publish on Saturday morning.\n\n"
            "On logistics, Priya presented quotes from two banner printers; the team decided to print banners at the cheaper shop (₹4,500). "
            "Priya finalized the list of 25 volunteers and will prepare ID badges by Monday. With 140 students registered via WhatsApp, "
            "the team set 200 participants as the official planning target for chairs and refreshments. Aisha will follow up to confirm "
            "Professor Mehta as coding competition judge by Sunday. Rahul will deliver the certificate template by Tuesday, after which "
            "Priya will handle printing. The invitation of an external chief guest was placed as an open question for next week."
        ),
        agenda_topics=[
            AgendaTopic(
                topic="Promotional Video & Registration Link Audit",
                summary="Review of 40-second promotional video draft and mobile readability improvements.",
                key_points=[
                    "Rahul completed 40-second video draft showing coding competition, quiz, prizes, and registration link",
                    "Aisha requested making the registration link larger for mobile screen legibility",
                    "Rahul committed to updating and publishing the video on Saturday morning",
                    "Posters and social content confirmed finished",
                ],
                time_range="00:00 - 00:34",
            ),
            AgendaTopic(
                topic="Banner Vendor Decision & Volunteer Logistics",
                summary="Selection of printing vendor, placing order, and volunteer badge preparation.",
                key_points=[
                    "Two vendor quotes reviewed: ₹4,500 vs ₹5,200; team approved printing at ₹4,500 vendor",
                    "Priya to place order today",
                    "Volunteers roster finalized with 25 names; ID badges to be ready by Monday",
                ],
                time_range="00:34 - 01:08",
            ),
            AgendaTopic(
                topic="Registrations & Attendee Planning Target",
                summary="Registration metrics review and locking in attendance capacity.",
                key_points=[
                    "Current registrations reached 140 (primarily via WhatsApp groups)",
                    "Registrations projected to exceed 200 following promotional video launch",
                    "Aisha established 200 participants as official planning target for chairs and refreshments",
                ],
                time_range="01:08 - 01:34",
            ),
            AgendaTopic(
                topic="Judge Confirmation & Prize Certificate Delegation",
                summary="Securing coding judge and dividing certificate design and printing duties.",
                key_points=[
                    "Faculty proposed Professor Mehta for coding judge; Aisha to follow up and confirm by Sunday",
                    "Rahul to append Professor Mehta's name to posters and video description once confirmed",
                    "Rahul to send certificate design template by Tuesday",
                    "Priya to print certificates upon receiving template",
                    "Open question raised regarding inviting a chief guest for prize distribution",
                ],
                time_range="01:34 - 02:27",
            ),
        ],
        decisions=[
            DecisionItem(
                decision_id="DEC-TS3-01",
                topic="Banner Printing Vendor",
                decision="Print event banners at the cheaper shop that quoted four thousand five hundred (₹4,500)",
                rationale="Equal quality between vendors justifies selecting the lower cost option (₹4,500 vs ₹5,200), saving ₹700",
                proposed_by="Priya (Logistics Head) / Aisha (Team Leader)",
                timestamp="00:50",
            ),
            DecisionItem(
                decision_id="DEC-TS3-02",
                topic="Planning Capacity Target",
                decision="Planning number established at 200 participants for auditorium seating, refreshments, and logistics",
                rationale="Reflects strong initial momentum of 140 registrations and anticipated surge post-video launch",
                proposed_by="Aisha (Team Leader)",
                timestamp="01:22",
            ),
        ],
        action_items=[
            ActionItem(
                task_id="TASK-TS3-01",
                task_description="Enlarge registration link in promotional video and publish on Saturday morning",
                assignee="Rahul (Marketing Head)",
                deadline="Saturday",
                priority="HIGH",
                context="Rahul: Understood. I will fix that and publish the video on Saturday morning.",
                timestamp="00:28",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS3-02",
                task_description="Place banner printing order today at the ₹4,500 shop",
                assignee="Priya (Logistics Head)",
                deadline="Today",
                priority="HIGH",
                context="Priya: I'll place the order today.",
                timestamp="00:58",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS3-03",
                task_description="Prepare ID badges for all 25 volunteers by Monday",
                assignee="Priya (Logistics Head)",
                deadline="Monday",
                priority="MEDIUM",
                context="Priya: The volunteers list is ready too, with twenty five names. I'll prepare ID badges for all volunteers by Monday.",
                timestamp="00:58",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS3-04",
                task_description="Follow up and confirm Professor Mehta as coding competition judge by Sunday",
                assignee="Aisha (Team Leader)",
                deadline="Sunday",
                priority="HIGH",
                context="Aisha: The faculty suggested Professor Mehta for the coding competition, but he hasn't confirmed. I'll follow up and confirm him by Sunday.",
                timestamp="01:34",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS3-05",
                task_description="Send prize certificate design template by Tuesday",
                assignee="Rahul (Marketing Head)",
                deadline="Tuesday",
                priority="MEDIUM",
                context="Rahul: I'll send the certificate template by Tuesday.",
                timestamp="01:58",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS3-06",
                task_description="Print prize certificates once template is received from Rahul",
                assignee="Priya (Logistics Head)",
                deadline="TBD",
                priority="MEDIUM",
                context="Priya: And I will print the certificates once I receive it.",
                timestamp="02:02",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS3-07",
                task_description="Lead final progress review meeting next Friday",
                assignee="Aisha (Team Leader)",
                deadline="Next Friday",
                priority="MEDIUM",
                context="Aisha: Let's meet again next Friday for a final review. The meeting is concluded.",
                timestamp="02:20",
                status="TODO",
            ),
            ActionItem(
                task_id="TASK-TS3-C1",
                task_description="Finish posters and social media promotional content",
                assignee="Rahul (Marketing Head)",
                deadline="Friday",
                priority="HIGH",
                context="Rahul: The posters and social content are finished too.",
                timestamp="00:07",
                status="DONE",
            ),
            ActionItem(
                task_id="TASK-TS3-C2",
                task_description="Produce 40-second promotional video draft",
                assignee="Rahul (Marketing Head)",
                deadline="Friday",
                priority="MEDIUM",
                context="Rahul: Yes, the draft is ready, about forty seconds long.",
                timestamp="00:07",
                status="DONE",
            ),
            ActionItem(
                task_id="TASK-TS3-C3",
                task_description="Collect banner quotes from two printing shops",
                assignee="Priya (Logistics Head)",
                deadline="Wednesday",
                priority="MEDIUM",
                context="Priya: The banner quotes came in. One shop quoted four thousand five hundred and the other five thousand two hundred.",
                timestamp="00:39",
                status="DONE",
            ),
            ActionItem(
                task_id="TASK-TS3-C4",
                task_description="Prepare list of 25 student volunteers",
                assignee="Priya (Logistics Head)",
                deadline="Tomorrow",
                priority="HIGH",
                context="Priya: The volunteers list is ready too, with twenty five names.",
                timestamp="00:58",
                status="DONE",
            ),
        ],
        open_questions=[
            "Whether to invite a chief guest for the prize distribution (pending remaining budget review next week after printing)",
        ],
        next_steps=[
            "Rahul: Enlarge registration link in promotional video and publish on Saturday morning",
            "Priya: Place banner printing order today at ₹4,500 shop",
            "Aisha: Follow up and confirm Professor Mehta as judge by Sunday",
            "Priya: Prepare ID badges for all 25 volunteers by Monday",
            "Rahul: Send certificate template by Tuesday; Priya to print thereafter",
            "Team: Reconvene next Friday for final review",
        ],
        speaker_stats=[
            SpeakerStat(speaker_name="Aisha (Team Leader)", talk_time_seconds=58.0, talk_percentage=44.6, utterance_count=8, assigned_tasks_count=2),
            SpeakerStat(speaker_name="Rahul (Marketing Head)", talk_time_seconds=34.0, talk_percentage=26.2, utterance_count=5, assigned_tasks_count=2),
            SpeakerStat(speaker_name="Priya (Logistics Head)", talk_time_seconds=38.0, talk_percentage=29.2, utterance_count=7, assigned_tasks_count=3),
        ],
    )

    return Meeting(
        id=meeting_id,
        title="TechSpark: Friday Review",
        created_at="2026-10-25T16:00:00",
        audio_filename="techspark_meeting_3.mp3",
        transcript=transcript,
        mom=mom,
        chat_history=[
            ChatMessage(
                role="assistant",
                content=(
                    "Welcome! I am your AI assistant for **TechSpark: Friday Review**.\n\n"
                    "You can ask me questions such as:\n"
                    "- *'What decision was made about banner printing?'*\n"
                    "- *'How many participants are expected and registered?'*\n"
                    "- *'What was discussed regarding the judge Professor Mehta?'*\n"
                    "- *'Who is responsible for the certificates?'*\n"
                    "- *'What did Aisha say about the promotional video?'*"
                )
            )
        ],
    )


def get_demo_meeting_college_tech_fest() -> Meeting:
    """Backward compatibility alias for TechSpark Meeting 1."""
    return get_demo_meeting_techspark_1()


def load_all_demo_meetings(base_dir: str) -> List[Meeting]:
    """Loads all demo meetings and links their corresponding audio files."""
    base_dir = os.path.abspath(base_dir)
    audio_dir = os.path.join(base_dir, "sample_data")
    upload_audio_dir = os.path.join(base_dir, "data", "audio")
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs(upload_audio_dir, exist_ok=True)

    def find_audio(filename: str) -> str:
        candidates = [
            os.path.join(upload_audio_dir, filename),
            os.path.join(audio_dir, filename),
        ]
        for c in candidates:
            if os.path.exists(c) and os.path.getsize(c) > 1000:
                return os.path.abspath(c)
        return os.path.abspath(candidates[0])

    m_ts1 = get_demo_meeting_techspark_1()
    m_ts1.audio_file_path = find_audio("techspark_meeting_1.mp3")

    m_ts2 = get_demo_meeting_techspark_2()
    m_ts2.audio_file_path = find_audio("techspark_meeting_2.mp3")

    m_ts3 = get_demo_meeting_techspark_3()
    m_ts3.audio_file_path = find_audio("techspark_meeting_3.mp3")

    return [m_ts1, m_ts2, m_ts3]
