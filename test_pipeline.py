"""
AlgoEdge MeetMinutes AI — Automated End-to-End Pipeline Verification Test
========================================================================
Validates database storage, demo meetings, transcript indexing, MoM generation,
Meeting Agent Person Y queries, and ReportLab PDF export.
"""

from __future__ import annotations

import os
import sys

# Ensure UTF-8 output on Windows console
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from config import settings
from core.models import Meeting, ActionItem
from core.database import MeetingDatabase
from core.vector_store import TranscriptSearchIndex
from services.mom_generator import MoMGenerator
from services.meeting_agent import MeetingAgent
from services.pdf_exporter import PDFExporter
from sample_data.demo_meetings import load_all_demo_meetings


def test_pipeline():
    print("=" * 60)
    print("RUNNING MEETMINUTES AI END-TO-END VERIFICATION")
    print("=" * 60)

    # 1. Database & Demo Data
    print("\n[Step 1] Initializing SQLite Database & Demo Meetings...")
    db = MeetingDatabase(db_path=os.path.join(settings.data_dir, "test_meetings.db"))
    demos = load_all_demo_meetings(base_dir=os.path.dirname(__file__))
    assert len(demos) >= 2, "Expected at least 2 demo meetings"
    for d in demos:
        db.save_meeting(d)
    print(f"[PASS] Saved {len(demos)} demo meetings to SQLite database.")

    # 2. Retrieve Meeting
    print("\n[Step 2] Retrieving active meeting TECH-FEST-001...")
    meeting = db.get_meeting("TECH-FEST-001")
    assert meeting is not None, "TECH-FEST-001 not found"
    assert meeting.mom is not None, "MoM is missing"
    assert len(meeting.mom.action_items) > 0, "Action items empty"
    print(f"[PASS] Loaded Meeting: '{meeting.title}' with {len(meeting.mom.action_items)} action items.")

    # 3. Vector / Keyword Search Index
    print("\n[Step 3] Testing Transcript Search Index...")
    index = TranscriptSearchIndex(meeting.transcript)
    results = index.search("competition", top_k=3)
    assert len(results) > 0, "Expected search results for 'competition'"
    print(f"[PASS] Found {len(results)} search matches for 'competition':")
    for r in results:
        print(f"   [{r.timestamp_str}] {r.speaker}: {r.text_snippet[:60]}...")

    # 4. Meeting Agent Person Y Query Test
    print("\n[Step 4] Testing AI Meeting Agent (Person Y Task Query)...")
    agent = MeetingAgent(meeting=meeting)
    
    # Query: "What task was Rahul assigned?"
    query = "What task was Rahul assigned?"
    response = agent.ask(query)
    print(f"\nQ: {query}")
    print(f"A:\n{response.content}")
    assert "Rahul" in response.content, "Response should mention Rahul"
    assert len(response.citations) > 0, "Expected citations"
    print(f"[PASS] Received answer with {len(response.citations)} verified citation(s).")

    # Query: "What decisions were made?"
    query_dec = "What decisions were made?"
    response_dec = agent.ask(query_dec)
    print(f"\nQ: {query_dec}")
    print(f"A:\n{response_dec.content}")
    assert "competition" in response_dec.content.lower() or "decisions" in response_dec.content.lower(), "Should mention decisions"
    print("[PASS] Decision query answered correctly.")

    # 5. ReportLab PDF MoM Generation
    print("\n[Step 5] Testing Institutional PDF MoM Exporter...")
    pdf_exporter = PDFExporter()
    pdf_bytes = pdf_exporter.generate_pdf_bytes(meeting.mom)
    assert len(pdf_bytes) > 1000, "PDF bytes too small"
    assert pdf_bytes.startswith(b"%PDF"), "Invalid PDF header signature"
    
    test_pdf_path = os.path.join(settings.data_dir, "test_output_mom.pdf")
    with open(test_pdf_path, "wb") as f:
        f.write(pdf_bytes)
    print(f"[PASS] Successfully generated {len(pdf_bytes):,} bytes valid PDF report at: {test_pdf_path}")

    # 6. College Tech Fest Planning RAG Cross-Answering Test
    print("\n[Step 6] Testing College Tech Fest Planning RAG Cross-Answering...")
    fest_meeting = db.get_meeting("TECH-FEST-001")
    assert fest_meeting is not None, "TECH-FEST-001 not found"
    fest_agent = MeetingAgent(meeting=fest_meeting)

    fest_q1 = "What activities are planned for the tech fest?"
    fest_r1 = fest_agent.ask(fest_q1)
    assert "coding competition" in fest_r1.content.lower() and "quiz" in fest_r1.content.lower()
    assert len(fest_r1.citations) > 0, "Expected citations for activities"
    print(f"[PASS] Cross-answered activities query with {len(fest_r1.citations)} citations.")

    fest_q2 = "What did Priya say about the budget and venue?"
    fest_r2 = fest_agent.ask(fest_q2)
    assert "auditorium" in fest_r2.content.lower() or "budget" in fest_r2.content.lower()
    print("[PASS] Cross-answered Priya budget and venue query correctly.")

    fest_q3 = "What task was Rahul assigned?"
    fest_r3 = fest_agent.ask(fest_q3)
    assert "poster" in fest_r3.content.lower() or "promot" in fest_r3.content.lower()
    print("[PASS] Person task query for Rahul answered correctly.")

    fest_q4 = "What are all the deadlines agreed upon?"
    fest_r4 = fest_agent.ask(fest_q4)
    assert "tomorrow" in fest_r4.content.lower() and "friday" in fest_r4.content.lower()
    print("[PASS] Master deadline matrix query cross-answered correctly.")

    # 7. Meeting Deletion & Settings Persistence Test
    print("\n[Step 7] Testing Meeting Deletion & Settings Persistence...")
    # Delete TECHSPARK-003 from test database
    assert db.get_meeting("TECHSPARK-003") is not None, "TECHSPARK-003 should exist before deletion"
    del_ok = db.delete_meeting("TECHSPARK-003")
    assert del_ok is True, "delete_meeting should return True"
    assert db.get_meeting("TECHSPARK-003") is None, "TECHSPARK-003 should be None after deletion"
    remaining_ids = [m["id"] for m in db.list_meetings()]
    assert "TECHSPARK-003" not in remaining_ids, "TECHSPARK-003 should not be in meeting list"
    assert "TECH-FEST-001" in remaining_ids, "TECH-FEST-001 should still be present"

    # Test settings persistence
    db.set_setting("demo_meetings_seeded", "true")
    assert db.get_setting("demo_meetings_seeded") == "true", "Settings persistence failed"
    print("[PASS] Successfully deleted meeting TECHSPARK-003 and verified app settings.")

    print("\n" + "=" * 60)
    print("ALL END-TO-END VERIFICATION CHECKS PASSED PERFECTLY!")
    print("=" * 60)


if __name__ == "__main__":
    test_pipeline()
