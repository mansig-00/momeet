"""
MoMeet — Meeting Notes & Intelligence
=====================================
Clean, high-signal interface for Google Meet recordings in royal blue and white.
Structured minutes, person-by-person action items, grounded Q&A, and document exports.
"""

from __future__ import annotations

import os
import re
import json
import time
import html
from pathlib import Path
from datetime import datetime
from typing import Dict, List

import streamlit as st
from loguru import logger

from config import settings
from core.models import (
    Meeting,
    Transcript,
    MinutesOfMeeting,
    ActionItem,
    ChatMessage,
)
from core.database import MeetingDatabase
from services.transcription import TranscriptionService
from services.diarization import DiarizationService
from services.mom_generator import MoMGenerator
from services.meeting_agent import MeetingAgent
from services.pdf_exporter import PDFExporter
from sample_data.demo_meetings import load_all_demo_meetings, generate_synthetic_audio


# ==============================================================================
# 1. PAGE CONFIG
# ==============================================================================
st.set_page_config(
    page_title="MoMeet — Meeting Notes",
    page_icon=":material/description:",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==============================================================================
# 2. DESIGN SYSTEM===========================================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    /* Strict Light Theme Enforcements */
    :root {
        color-scheme: light !important;
        --background-color: #FFFFFF !important;
        --secondary-background-color: #F0F4FA !important;
        --primary-color: #1D4ED8 !important;
        --text-color: #0F172A !important;
    }

    /* Global reset & typography */
    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"],
    [data-testid="stHeader"],
    .main {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
        background-color: #F8FAFC !important;
        color: #0F172A !important;
        color-scheme: light !important;
    }

    /* Force Light Mode across native Streamlit text & labels */
    p, span, label, div, h1, h2, h3, h4, h5, h6 {
        color-scheme: light !important;
    }

    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label {
        color: #334155 !important;
        font-weight: 500 !important;
    }

    /* Input fields and textareas */
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 8px !important;
        padding: 8px 12px !important;
    }
    [data-testid="stTextInput"] input:focus,
    [data-testid="stTextArea"] textarea:focus {
        border-color: #1D4ED8 !important;
        box-shadow: 0 0 0 2px rgba(29, 78, 216, 0.15) !important;
    }

    /* Chat Input Bar & Comfortable Typing Spacing */
    [data-testid="stChatInput"] {
        background-color: #FFFFFF !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 12px !important;
        padding: 4px 8px !important;
        margin-top: 18px !important;
        margin-bottom: 22px !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
    }
    [data-testid="stChatInput"]:focus-within {
        border-color: #1D4ED8 !important;
        box-shadow: 0 0 0 2px rgba(29, 78, 216, 0.15) !important;
    }
    [data-testid="stChatInput"] textarea {
        background-color: transparent !important;
        color: #0F172A !important;
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
        padding: 10px 14px !important;
        line-height: 1.5 !important;
        font-size: 0.92rem !important;
    }
    [data-testid="stChatInput"] textarea:focus {
        border: none !important;
        outline: none !important;
        box-shadow: none !important;
    }
    [data-testid="stBottomBlockContainer"] {
        padding-bottom: 24px !important;
    }

    /* Chat Messages in Q&A */
    [data-testid="stChatMessage"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 10px !important;
        color: #0F172A !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03) !important;
    }
    [data-testid="stChatMessage"] p {
        color: #1E293B !important;
    }

    /* Expanders & Accordions */
    [data-testid="stExpander"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 10px !important;
    }
    [data-testid="stExpander"] details {
        background-color: #FFFFFF !important;
        border-radius: 10px !important;
    }
    [data-testid="stExpander"] summary {
        color: #0F172A !important;
    }
    [data-testid="stExpander"] summary:hover {
        color: #1D4ED8 !important;
    }

    /* Selectbox & Popovers */
    [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border-color: #CBD5E1 !important;
    }
    [data-baseweb="popover"],
    [data-baseweb="menu"],
    ul[data-baseweb="menu"] {
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1px solid #E2E8F0 !important;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08) !important;
    }
    [data-baseweb="menu"] li {
        color: #0F172A !important;
    }
    [data-baseweb="menu"] li:hover {
        background-color: #EFF6FF !important;
        color: #1D4ED8 !important;
    }

    [data-testid="stIconMaterial"],
    .material-symbols-rounded,
    .material-symbols-outlined {
        font-family: "Material Symbols Rounded" !important;
    }

    [data-testid="stAppDeployButton"] {
        display: none !important;
    }
    [data-testid="stToolbar"] {
        display: none !important;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    /* Constrained max reading width */
    .main .block-container {
        max-width: 1120px;
        padding-top: 1.4rem;
        padding-bottom: 3.5rem;
    }

    /* Royal Blue-tinted Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #F0F4FA !important;
        border-right: 1px solid #E2E8F0 !important;
    }
    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.3rem;
    }
    section[data-testid="stSidebar"] hr {
        border-color: #E2E8F0;
        margin: 0.8rem 0;
    }

    /* Sidebar Brand */
    .mm-brand {
        display: flex;
        align-items: center;
        gap: 9px;
        margin-bottom: 12px;
    }
    .mm-logo-mark {
        width: 28px;
        height: 28px;
        border-radius: 7px;
        background: #1D4ED8;
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        box-shadow: 0 2px 6px rgba(29, 78, 216, 0.25);
    }
    .mm-wordmark {
        font-family: 'Inter', sans-serif;
        font-size: 1.15rem;
        font-weight: 700;
        letter-spacing: -0.03em;
        color: #0F172A;
        line-height: 1;
    }
    .mm-sb-label {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #64748B;
        margin: 12px 0 6px 2px;
    }

    /* Sidebar Navigation Items */
    [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {
        border-radius: 8px;
        font-size: 0.84rem;
        font-weight: 500;
        text-align: left;
        justify-content: flex-start;
        padding: 7px 10px;
        border: 1px solid transparent;
        background-color: transparent;
        color: #334155;
        box-shadow: none;
        transition: all 0.15s ease;
    }
    [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover {
        background-color: #E2E8F0;
        color: #0F172A;
    }
    [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {
        border-radius: 8px;
        font-size: 0.84rem;
        font-weight: 600;
        text-align: left;
        justify-content: flex-start;
        padding: 7px 10px;
        background-color: #FFFFFF !important;
        color: #1D4ED8 !important;
        border: 1px solid #BFDBFE !important;
        box-shadow: 0 1px 3px rgba(29, 78, 216, 0.1) !important;
    }

    /* Document Header */
    .mm-doc-meta {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.76rem;
        color: #64748B;
        letter-spacing: 0.01em;
        margin-bottom: 4px;
    }
    .mm-doc-title {
        font-size: 1.95rem !important;
        font-weight: 700 !important;
        letter-spacing: -0.025em !important;
        color: #0F172A !important;
        line-height: 1.2 !important;
        margin: 0 0 12px 0 !important;
    }
    .mm-attendee-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 12px;
        padding-bottom: 12px;
    }
    .mm-person-chip {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        font-size: 0.84rem;
        font-weight: 500;
        color: #1E293B;
    }
    .mm-avatar {
        width: 24px;
        height: 24px;
        border-radius: 999px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 0.68rem;
        font-weight: 600;
        letter-spacing: 0.01em;
        flex-shrink: 0;
    }

    /* Royal Blue Underline Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 20px;
        background: transparent;
        border-bottom: 1px solid #E2E8F0;
        padding: 0;
        margin-bottom: 20px;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        border: none;
        border-bottom: 2.5px solid transparent;
        border-radius: 0;
        padding: 9px 2px 10px 2px;
        font-size: 0.89rem;
        font-weight: 500;
        color: #64748B;
        transition: color 0.15s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #1D4ED8;
        background: transparent;
    }
    .stTabs [aria-selected="true"] {
        color: #1D4ED8 !important;
        font-weight: 600 !important;
        border-bottom: 2.5px solid #1D4ED8 !important;
        background: transparent !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none;
    }

    /* Section Headings & Clean White Sheets */
    .mm-section-head {
        font-size: 0.74rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #64748B;
        margin: 0 0 10px 0;
    }
    .mm-sheet {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 18px 22px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
        margin-bottom: 18px;
    }
    .mm-prose {
        font-size: 0.94rem;
        line-height: 1.68;
        color: #1E293B;
        margin: 0 0 10px 0;
    }
    .mm-prose:last-child {
        margin-bottom: 0;
    }

    /* Agenda Timeline */
    .mm-agenda-item {
        padding: 14px 0;
        border-bottom: 1px solid #F1F5F9;
    }
    .mm-agenda-item:first-child {
        padding-top: 2px;
    }
    .mm-agenda-item:last-child {
        border-bottom: none;
        padding-bottom: 2px;
    }
    .mm-time-tag {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 500;
        color: #1D4ED8;
        background: #EFF6FF;
        border: 1px solid #BFDBFE;
        padding: 2px 7px;
        border-radius: 5px;
        display: inline-block;
        margin-bottom: 5px;
    }
    .mm-agenda-title {
        font-size: 0.98rem;
        font-weight: 600;
        color: #0F172A;
        margin: 0 0 4px 0;
    }
    .mm-agenda-summary {
        font-size: 0.88rem;
        line-height: 1.55;
        color: #334155;
        margin: 0 0 6px 0;
    }
    .mm-kp-list {
        margin: 0;
        padding-left: 18px;
        color: #475569;
        font-size: 0.85rem;
        line-height: 1.5;
    }
    .mm-kp-list li {
        margin-bottom: 3px;
    }

    /* Decision Cards */
    .mm-decision {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 14px 16px;
        margin-bottom: 10px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
    }
    .mm-decision-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 8px;
        margin-bottom: 5px;
    }
    .mm-decision-topic {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #1D4ED8;
    }
    .mm-decision-body {
        font-size: 0.91rem;
        font-weight: 600;
        color: #0F172A;
        line-height: 1.4;
        margin-bottom: 5px;
    }
    .mm-decision-why {
        font-size: 0.83rem;
        color: #475569;
        line-height: 1.45;
        margin-bottom: 6px;
    }
    .mm-decision-foot {
        font-size: 0.76rem;
        color: #64748B;
    }

    /* Who Spoke Proportions */
    .mm-stacked-bar {
        display: flex;
        height: 7px;
        width: 100%;
        border-radius: 99px;
        overflow: hidden;
        gap: 2px;
        margin: 4px 0 12px 0;
        background: #E2E8F0;
    }
    .mm-speaker-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 6px 0;
        border-bottom: 1px solid #F1F5F9;
        font-size: 0.83rem;
    }
    .mm-speaker-row:last-child {
        border-bottom: none;
        padding-bottom: 0;
    }

    /* Action Item Row Cards */
    .mm-task-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 14px 16px;
        margin-bottom: 8px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
    }
    .mm-task-card.is-done {
        background: #F8FAFC;
        border-color: #E2E8F0;
    }
    .mm-task-meta {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-bottom: 7px;
    }
    .mm-badge {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 2px 7px;
        border-radius: 5px;
        font-size: 0.72rem;
        font-weight: 600;
    }
    .mm-prio-high { background: #FEF2F2; color: #DC2626; border: 1px solid #FECACA; }
    .mm-prio-medium { background: #FFFBEB; color: #D97706; border: 1px solid #FDE68A; }
    .mm-prio-low { background: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE; }
    .mm-due-pill { background: #F8FAFC; color: #334155; border: 1px solid #E2E8F0; }
    .mm-task-text {
        font-size: 0.94rem;
        font-weight: 600;
        color: #0F172A;
        line-height: 1.4;
        margin-bottom: 6px;
    }
    .mm-task-card.is-done .mm-task-text {
        text-decoration: line-through;
        color: #64748B;
        font-weight: 500;
    }
    .mm-task-quote {
        font-size: 0.82rem;
        color: #475569;
        border-left: 2px solid #BFDBFE;
        padding-left: 9px;
        line-height: 1.45;
    }

    /* Royal Blue Progress Fill */
    .mm-prog-track {
        width: 100%;
        height: 5px;
        background: #E2E8F0;
        border-radius: 99px;
        overflow: hidden;
        margin: 6px 0 16px 0;
    }
    .mm-prog-fill {
        height: 100%;
        background: #1D4ED8;
        border-radius: 99px;
        transition: width 0.3s ease;
    }

    /* Script-style Transcript Sheet */
    .mm-transcript-sheet {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 4px 20px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
    }
    .mm-turn {
        display: grid;
        grid-template-columns: 180px 1fr;
        gap: 16px;
        padding: 13px 0;
        border-bottom: 1px solid #F1F5F9;
        align-items: start;
    }
    .mm-turn:last-child {
        border-bottom: none;
    }
    .mm-turn-speaker {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 0.84rem;
        font-weight: 600;
        color: #0F172A;
    }
    .mm-turn-time {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        color: #64748B;
        margin-top: 3px;
        padding-left: 32px;
    }
    .mm-turn-text {
        font-size: 0.92rem;
        line-height: 1.6;
        color: #1E293B;
    }
    mark.mm-hl {
        background: #FEF08A;
        color: #0F172A;
        padding: 0 3px;
        border-radius: 3px;
    }
    @media (max-width: 720px) {
        .mm-turn { grid-template-columns: 1fr; gap: 4px; }
        .mm-turn-time { padding-left: 0; }
    }

    /* Citation Chips */
    .mm-cit-chip {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        padding: 7px 11px;
        margin-top: 5px;
        font-size: 0.82rem;
        color: #334155;
        line-height: 1.45;
    }
    .mm-cit-time {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 600;
        color: #1D4ED8;
        background: #EFF6FF;
        border: 1px solid #BFDBFE;
        padding: 1px 5px;
        border-radius: 4px;
        margin-right: 5px;
    }

    /* Export Cards */
    .mm-export-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 16px 18px;
        min-height: 110px;
        margin-bottom: 8px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
    }
    .mm-export-title {
        font-size: 0.96rem;
        font-weight: 600;
        color: #0F172A;
        margin-bottom: 4px;
        display: flex;
        align-items: center;
        gap: 7px;
    }
    .mm-export-desc {
        font-size: 0.83rem;
        color: #64748B;
        line-height: 1.45;
        margin: 0;
    }

    /* Royal Blue Primary Buttons */
    div.stButton > button {
        border-radius: 8px;
        font-size: 0.84rem;
        font-weight: 500;
        border: 1px solid #CBD5E1;
        background: #FFFFFF;
        color: #0F172A;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        transition: all 0.15s ease;
    }
    div.stButton > button:hover {
        border-color: #94A3B8;
        background: #F8FAFC;
        color: #0F172A;
    }
    div.stButton > button[kind="primary"] {
        background: #1D4ED8 !important;
        color: #FFFFFF !important;
        border-color: #1D4ED8 !important;
        box-shadow: 0 2px 4px rgba(29, 78, 216, 0.2) !important;
    }
    div.stButton > button[kind="primary"]:hover {
        background: #1E40AF !important;
        border-color: #1E40AF !important;
        color: #FFFFFF !important;
    }
    div.stDownloadButton > button {
        border-radius: 8px;
        font-size: 0.84rem;
        font-weight: 600;
        border: 1px solid #CBD5E1;
        background: #FFFFFF;
        color: #0F172A;
    }
    div.stDownloadButton > button:hover {
        border-color: #1D4ED8;
        color: #1D4ED8;
        background: #EFF6FF;
    }
    div.stDownloadButton > button[kind="primary"] {
        background: #1D4ED8 !important;
        border-color: #1D4ED8 !important;
        color: #FFFFFF !important;
        box-shadow: 0 2px 4px rgba(29, 78, 216, 0.2) !important;
    }
    div.stDownloadButton > button[kind="primary"]:hover {
        background: #1E40AF !important;
        border-color: #1E40AF !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# 3. ROYAL BLUE-COMPATIBLE SPEAKER PALETTE & HELPERS
# ==============================================================================
SPEAKER_PALETTE = [
    {"bg": "#DBEAFE", "text": "#1D4ED8", "dot": "#2563EB"},  # Royal Blue
    {"bg": "#CCFBF1", "text": "#0F766E", "dot": "#0D9488"},  # Teal
    {"bg": "#FEF3C7", "text": "#B45309", "dot": "#D97706"},  # Amber
    {"bg": "#FFE4E6", "text": "#BE123C", "dot": "#E11D48"},  # Rose
    {"bg": "#EDE9FE", "text": "#6D28D9", "dot": "#7C3AED"},  # Violet
    {"bg": "#E0E7FF", "text": "#3730A3", "dot": "#4F46E5"},  # Indigo
    {"bg": "#D1FAE5", "text": "#065F46", "dot": "#10B981"},  # Emerald
    {"bg": "#F1F5F9", "text": "#334155", "dot": "#64748B"},  # Slate
]


def render_html(markup: str) -> None:
    """Render HTML cleanly without 4-space code block conversion."""
    cleaned = "\n".join(line.lstrip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def get_speaker_palette(name: str, known_speakers: List[str] | None = None) -> dict:
    if not name:
        return SPEAKER_PALETTE[0]
    if known_speakers:
        norm = name.split("(")[0].strip().lower()
        for idx, spk in enumerate(known_speakers):
            if spk == name or spk.split("(")[0].strip().lower() == norm:
                return SPEAKER_PALETTE[idx % len(SPEAKER_PALETTE)]
    idx = sum(ord(ch) for ch in name) % len(SPEAKER_PALETTE)
    return SPEAKER_PALETTE[idx]


def get_initials(name: str) -> str:
    clean = re.sub(r"\(.*?\)", "", name or "").strip()
    parts = clean.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    if len(parts) == 1 and len(parts[0]) >= 2:
        return parts[0][:2].upper()
    return (clean[:2] or "SP").upper()


def render_avatar(name: str, known_speakers: List[str] | None = None) -> str:
    pal = get_speaker_palette(name, known_speakers)
    ini = get_initials(name)
    return f'<span class="mm-avatar" style="background:{pal["bg"]}; color:{pal["text"]};">{ini}</span>'


def format_duration_human(dur_str: str) -> str:
    if not dur_str or ":" not in dur_str:
        return dur_str or "0m"
    parts = dur_str.split(":")
    try:
        if len(parts) == 2:
            m, s = int(parts[0]), int(parts[1])
            return f"{m}m {s:02d}s"
        if len(parts) == 3:
            h, m, s = int(parts[0]), int(parts[1]), int(parts[2])
            return f"{h}h {m}m" if h else f"{m}m {s:02d}s"
    except ValueError:
        pass
    return dur_str


def format_date_human(date_str: str) -> str:
    try:
        dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
        return dt.strftime("%b %d, %Y")
    except Exception:
        return date_str


def get_playable_audio_path(meeting: Meeting) -> Optional[str]:
    """Resolves existing playable audio path for meeting across standard dirs."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = []

    if meeting.audio_file_path:
        candidates.append(meeting.audio_file_path)
        candidates.append(os.path.join(base_dir, meeting.audio_file_path))

    if meeting.audio_filename:
        candidates.append(os.path.join(base_dir, "data", "audio", meeting.audio_filename))
        candidates.append(os.path.join(base_dir, "sample_data", meeting.audio_filename))
        candidates.append(os.path.join(settings.audio_upload_dir, meeting.audio_filename))

    demo_map = {
        "TECH-FEST-001": "techspark_meeting_1.mp3",
        "TECHSPARK-002": "techspark_meeting_2.mp3",
        "TECHSPARK-003": "techspark_meeting_3.mp3",
    }
    if meeting.id in demo_map:
        mapped_name = demo_map[meeting.id]
        candidates.append(os.path.join(base_dir, "data", "audio", mapped_name))
        candidates.append(os.path.join(base_dir, "sample_data", mapped_name))

    for c in candidates:
        if c and os.path.exists(c) and os.path.getsize(c) > 1000:
            return os.path.abspath(c)
    return None


def _on_task_status_change(meeting_id: str, task_id: str, widget_key: str) -> None:
    new_status = st.session_state.get(widget_key)
    if new_status in ("TODO", "IN_PROGRESS", "DONE"):
        st.session_state.db.update_action_item_status(meeting_id, task_id, new_status)


# ==============================================================================
# 4. SESSION STATE & DEMO SEEDING
# ==============================================================================
if "db" not in st.session_state:
    st.session_state.db = MeetingDatabase(db_path=settings.db_path)

# Restore saved API keys from DB if not already set via environment
for k_name, set_attr in [("groq_api_key", "groq_api_key"), ("openai_api_key", "openai_api_key"), ("gemini_api_key", "gemini_api_key")]:
    saved_val = st.session_state.db.get_setting(k_name)
    if saved_val and not getattr(settings, set_attr):
        setattr(settings, set_attr, saved_val)

if not st.session_state.db.get_setting("demo_meetings_seeded"):
    demos = load_all_demo_meetings(base_dir=os.path.dirname(__file__))
    for d in demos:
        if not st.session_state.db.get_meeting(d.id):
            st.session_state.db.save_meeting(d)
    from sample_data.demo_meetings import get_demo_meeting_college_tech_fest
    fest_meeting = get_demo_meeting_college_tech_fest()
    if not st.session_state.db.get_meeting(fest_meeting.id):
        st.session_state.db.save_meeting(fest_meeting)
    st.session_state.db.set_setting("demo_meetings_seeded", "true")

all_meetings = st.session_state.db.list_meetings()
curr_id = st.session_state.get("active_meeting_id")
if curr_id != "UPLOAD_NEW":
    if not curr_id or not st.session_state.db.get_meeting(curr_id):
        if any(m["id"] == "TECH-FEST-001" for m in all_meetings):
            st.session_state.active_meeting_id = "TECH-FEST-001"
        elif all_meetings:
            st.session_state.active_meeting_id = all_meetings[0]["id"]
        else:
            st.session_state.active_meeting_id = "UPLOAD_NEW"


# ==============================================================================
# 5. SIDEBAR: CLEAN & UNCLUTTERED
# ==============================================================================
with st.sidebar:
    render_html(
        """
        <div class="mm-brand">
            <div class="mm-logo-mark">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path>
                    <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
                    <line x1="12" y1="19" x2="12" y2="22"></line>
                </svg>
            </div>
            <div class="mm-wordmark">momeet</div>
        </div>
        """
    )

    is_upload_active = st.session_state.active_meeting_id == "UPLOAD_NEW"
    if st.button(
        "+ New meeting",
        key="sb_new_meeting",
        type="primary" if is_upload_active else "secondary",
        use_container_width=True,
    ):
        st.session_state.active_meeting_id = "UPLOAD_NEW"
        st.rerun()

    render_html('<div class="mm-sb-label">Meetings</div>')

    all_meetings = st.session_state.db.list_meetings()
    if all_meetings:
        for m in all_meetings:
            is_active = st.session_state.active_meeting_id == m["id"]
            if st.button(
                m["title"],
                key=f"sb_nav_{m['id']}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
                help=f"{format_date_human(m['created_at'])} · {format_duration_human(m.get('duration_str') or '')}",
            ):
                st.session_state.active_meeting_id = m["id"]
                st.rerun()
    else:
        st.caption("No saved meetings.")
        if st.button("Load sample meetings", key="sb_load_empty", use_container_width=True):
            demos = load_all_demo_meetings(base_dir=os.path.dirname(__file__))
            for d in demos:
                st.session_state.db.save_meeting(d)
            from sample_data.demo_meetings import get_demo_meeting_college_tech_fest
            st.session_state.db.save_meeting(get_demo_meeting_college_tech_fest())
            st.session_state.active_meeting_id = "TECH-FEST-001"
            st.rerun()

    st.markdown("---")

    with st.expander("Settings", expanded=False):
        st.selectbox(
            "Appearance theme",
            ["Light (Royal Blue & White)"],
            index=0,
            help="Crisp high-contrast human-designed light theme with Royal Blue accents.",
        )
        stt_provider = st.selectbox(
            "Speech engine",
            ["groq", "openai", "faster-whisper", "rule-based-mock"],
            index=0,
            help="faster-whisper for offline local mode; Groq/OpenAI for cloud.",
        )
        llm_provider = st.selectbox(
            "Summary engine",
            ["groq", "openai", "gemini", "ollama", "rule-based"],
            index=0,
            help="Falls back to rule-based automatically when no API key is provided.",
        )
        groq_k = st.text_input("Groq API key", value=settings.groq_api_key, type="password")
        if groq_k != settings.groq_api_key:
            settings.groq_api_key = groq_k
            st.session_state.db.set_setting("groq_api_key", groq_k)
        openai_k = st.text_input("OpenAI API key", value=settings.openai_api_key, type="password")
        if openai_k != settings.openai_api_key:
            settings.openai_api_key = openai_k
            st.session_state.db.set_setting("openai_api_key", openai_k)
        gemini_k = st.text_input("Gemini API key", value=settings.gemini_api_key, type="password")
        if gemini_k != settings.gemini_api_key:
            settings.gemini_api_key = gemini_k
            st.session_state.db.set_setting("gemini_api_key", gemini_k)

        st.markdown("---")
        if st.button("Reset sample meetings", key="mgr_restore_demos", use_container_width=True):
            demos = load_all_demo_meetings(base_dir=os.path.dirname(__file__))
            for d in demos:
                st.session_state.db.save_meeting(d)
            from sample_data.demo_meetings import get_demo_meeting_college_tech_fest
            st.session_state.db.save_meeting(get_demo_meeting_college_tech_fest())
            st.session_state.active_meeting_id = "TECH-FEST-001"
            st.rerun()


# ==============================================================================
# 6. NEW MEETING INGESTION VIEW
# ==============================================================================
if st.session_state.active_meeting_id == "UPLOAD_NEW":
    render_html(
        """
        <h1 class="mm-doc-title">New meeting recording</h1>
        <p style="color:#64748B; font-size:0.92rem; margin-bottom:20px;">
            Upload audio/video (.mp4, .webm, .mp3, .wav, .m4a, .vtt, .srt) or paste captions.
        </p>
        """
    )

    has_stt_key = bool(settings.groq_api_key or settings.openai_api_key)
    if not has_stt_key:
        st.info(
            "**Live Audio Transcription:** To transcribe real audio from any meeting, enter a free Groq API key in the sidebar **Settings**.\n\n"
            "*(You can also use the **Paste transcript** tab to process any meeting text or captions immediately without an API key).* "
        )

    c1, c2 = st.columns([2, 1])
    with c1:
        new_title = st.text_input("Meeting title", value=f"Meeting — {datetime.now().strftime('%b %d, %Y')}")
    with c2:
        new_lang = st.selectbox(
            "Language",
            ["en (English)", "hi (Hindi / Hinglish)", "es (Spanish)", "fr (French)", "de (German)", "auto (Auto-detect)"],
        )

    attendees_raw = st.text_input(
        "Expected attendees (optional, comma-separated)",
        placeholder="e.g. Aisha, Rahul, Priya",
        help="Helps the AI accurately attribute speech to the right individuals, especially when people do not introduce themselves.",
    )

    tab_file, tab_paste = st.tabs(["Upload file", "Paste transcript"])

    uploaded_file = None
    with tab_file:
        uploaded_file = st.file_uploader(
            "Choose recording or caption file",
            type=["mp4", "webm", "mp3", "wav", "m4a", "mpeg", "vtt", "srt", "txt"],
        )

    pasted_text = ""
    with tab_paste:
        pasted_text = st.text_area(
            "Transcript text",
            height=200,
            placeholder="[00:05] Alice: Reviewing deployment checklist.\n[00:20] Bob: I'll complete migration by Friday.",
        )

    if st.button("Process meeting", type="primary"):
        if not uploaded_file and not pasted_text.strip():
            st.error("Please provide a recording file or transcript text.")
        else:
            with st.status("Processing notes...", expanded=True) as status:
                try:
                    st.write("Transcribing and diarizing...")
                    time.sleep(0.3)

                    audio_path = None
                    audio_name = None
                    if uploaded_file:
                        audio_name = uploaded_file.name
                        audio_path = os.path.join(settings.audio_upload_dir, f"{int(time.time())}_{audio_name}")
                        os.makedirs(settings.audio_upload_dir, exist_ok=True)
                        with open(audio_path, "wb") as f:
                            f.write(uploaded_file.getbuffer())

                    stt_service = TranscriptionService(provider=stt_provider if "stt_provider" in locals() else None)
                    if pasted_text.strip():
                        transcript = stt_service.transcribe_text(pasted_text)
                    elif audio_path:
                        if audio_path.endswith((".vtt", ".srt", ".txt")):
                            with open(audio_path, "r", encoding="utf-8", errors="ignore") as f:
                                transcript = stt_service.transcribe_text(f.read())
                        else:
                            transcript = stt_service.transcribe_audio(Path(audio_path), language=new_lang.split()[0])
                    else:
                        transcript = stt_service._get_fallback_mock_transcript(None)

                    attendees_list = [p.strip() for p in attendees_raw.split(",") if p.strip()] if attendees_raw and attendees_raw.strip() else None

                    st.write("Extracting summary, decisions, and tasks...")
                    time.sleep(0.3)
                    mom_gen = MoMGenerator(provider=llm_provider if "llm_provider" in locals() else "groq")
                    mom = mom_gen.generate_mom(transcript, meeting_title=new_title, known_participants=attendees_list)

                    # Ensure transcript speakers are synced with resolved names
                    p_to_use = attendees_list or mom.participants
                    if p_to_use:
                        transcript = DiarizationService.resolve_speaker_names(transcript, known_participants=p_to_use)

                    new_meeting = Meeting(
                        title=new_title,
                        audio_file_path=str(audio_path) if audio_path else None,
                        audio_filename=audio_name,
                        transcript=transcript,
                        mom=mom,
                    )
                    st.session_state.db.save_meeting(new_meeting)
                    st.session_state.active_meeting_id = new_meeting.id
                    status.update(label="Notes ready.", state="complete", expanded=False)
                    st.rerun()
                except Exception as e:
                    logger.exception("Meeting ingestion error")
                    status.update(label="Processing failed", state="error", expanded=True)
                    st.error(f"Error processing meeting: {e}")

    st.stop()


# ==============================================================================
# 7. LOAD ACTIVE MEETING
# ==============================================================================
active_meeting = st.session_state.db.get_meeting(st.session_state.active_meeting_id)
if not active_meeting:
    remaining = st.session_state.db.list_meetings()
    if remaining:
        st.session_state.active_meeting_id = remaining[0]["id"]
        st.rerun()
    st.info("No meetings found. Add a meeting from the sidebar.")
    st.stop()

transcript = active_meeting.transcript or Transcript()
mom = active_meeting.mom or MinutesOfMeeting(
    meeting_id=active_meeting.id,
    executive_summary="No summary available.",
)

# If transcript has generic 'Speaker X' labels, auto-resolve with known participants
if transcript and transcript.utterances and any(u.speaker.startswith("Speaker") for u in transcript.utterances):
    known_p = mom.participants if mom and mom.participants else None
    if known_p and not all(p.startswith("Speaker") for p in known_p):
        transcript = DiarizationService.resolve_speaker_names(transcript, known_participants=known_p)
        mom.speaker_stats = DiarizationService.calculate_speaker_stats(transcript, mom.action_items)
        active_meeting.transcript = transcript
        active_meeting.mom = mom
        st.session_state.db.save_meeting(active_meeting)

duration_raw = mom.duration_str or transcript.duration_str or "02:38"
duration_human = format_duration_human(duration_raw)
date_human = format_date_human(mom.date)
total_tasks = len(mom.action_items)
done_tasks = len([t for t in mom.action_items if t.status == "DONE"])
known_speakers = list(dict.fromkeys((mom.participants or []) + (transcript.speakers or []) + [a.assignee for a in mom.action_items]))


# ==============================================================================
# 8. CLEAN DOCUMENT HEADER
# ==============================================================================
hdr_left, hdr_actions = st.columns([5.2, 2.8])
with hdr_left:
    render_html(
        f'<div class="mm-doc-meta">{html.escape(date_human)}  ·  {html.escape(duration_human)}</div>'
        f'<h1 class="mm-doc-title">{html.escape(active_meeting.title)}</h1>'
    )

with hdr_actions:
    st.write("")
    act_col1, act_col2, act_col3 = st.columns([1, 1.25, 1])
    with act_col1:
        with st.popover("Rename", use_container_width=True):
            st.caption("Rename this meeting")
            renamed_title = st.text_input(
                "Title",
                value=active_meeting.title,
                key=f"rename_title_{active_meeting.id}",
            )
            if st.button("Save", type="primary", key=f"save_title_{active_meeting.id}", use_container_width=True):
                if renamed_title.strip() and renamed_title.strip() != active_meeting.title:
                    active_meeting.title = renamed_title.strip()
                    if active_meeting.mom:
                        active_meeting.mom.title = renamed_title.strip()
                    st.session_state.db.save_meeting(active_meeting)
                    st.toast("Meeting title updated!")
                    st.rerun()

    with act_col2:
        with st.popover("Change file", use_container_width=True):
            st.caption("Replace recording file")
            new_file = st.file_uploader(
                "Upload recording",
                type=["mp4", "webm", "mp3", "wav", "m4a", "mpeg"],
                key=f"hdr_repl_audio_{active_meeting.id}",
            )
            if new_file and st.button("Update File", type="primary", key=f"hdr_btn_repl_{active_meeting.id}", use_container_width=True):
                dest_name = f"{int(time.time())}_{new_file.name}"
                dest_path = os.path.join(settings.audio_upload_dir, dest_name)
                os.makedirs(settings.audio_upload_dir, exist_ok=True)
                with open(dest_path, "wb") as f:
                    f.write(new_file.getbuffer())
                active_meeting.audio_file_path = os.path.abspath(dest_path)
                active_meeting.audio_filename = new_file.name
                st.session_state.db.save_meeting(active_meeting)
                st.toast("Recording file updated!")
                st.rerun()

    with act_col3:
        with st.popover("Delete", use_container_width=True):
            st.caption(f"Delete '{active_meeting.title}'?")
            confirm_del = st.checkbox("Confirm", key=f"hdr_conf_del_{active_meeting.id}")
            if st.button(
                "Delete",
                type="primary",
                disabled=not confirm_del,
                key=f"hdr_btn_del_{active_meeting.id}",
                use_container_width=True,
            ):
                st.session_state.db.delete_meeting(active_meeting.id)
                rem = st.session_state.db.list_meetings()
                st.session_state.active_meeting_id = rem[0]["id"] if rem else "UPLOAD_NEW"
                st.rerun()

attendees_html = "".join(
    f'<span class="mm-person-chip">{render_avatar(p, known_speakers)}<span>{html.escape(p)}</span></span>'
    for p in mom.participants
)

render_html(f'<div class="mm-attendee-bar">{attendees_html}</div>')


# ==============================================================================
# 9. UNDERLINE TABS
# ==============================================================================
tab_summary, tab_tasks, tab_ask, tab_transcript, tab_export = st.tabs([
    "Summary",
    f"Action items ({total_tasks})",
    "Ask about call",
    "Transcript",
    "Export",
])


# ------------------------------------------------------------------------------
# TAB 1: SUMMARY
# ------------------------------------------------------------------------------
with tab_summary:
    col_main, col_side = st.columns([1.55, 1], gap="large")

    with col_main:
        render_html('<div class="mm-section-head">Overview</div>')
        paragraphs = [p.strip() for p in mom.executive_summary.split("\n") if p.strip()]
        prose_html = "".join(f'<p class="mm-prose">{html.escape(p)}</p>' for p in paragraphs)
        render_html(f'<div class="mm-sheet">{prose_html}</div>')

        render_html('<div class="mm-section-head">Topics discussed</div>')
        if mom.agenda_topics:
            agenda_blocks = []
            for ag in mom.agenda_topics:
                kps = "".join(f"<li>{html.escape(kp)}</li>" for kp in ag.key_points)
                kps_html = f'<ul class="mm-kp-list">{kps}</ul>' if kps else ""
                time_badge = f'<span class="mm-time-tag">{html.escape(ag.time_range)}</span>' if ag.time_range else ""
                agenda_blocks.append(
                    f'<div class="mm-agenda-item">'
                    f'{time_badge}'
                    f'<div class="mm-agenda-title">{html.escape(ag.topic)}</div>'
                    f'<p class="mm-agenda-summary">{html.escape(ag.summary)}</p>'
                    f'{kps_html}'
                    f'</div>'
                )
            render_html(f'<div class="mm-sheet">{"".join(agenda_blocks)}</div>')

        # Only render Open Questions or Next Steps if they actually contain items
        has_oq = bool(mom.open_questions)
        has_ns = bool(mom.next_steps)

        if has_oq or has_ns:
            if has_oq and has_ns:
                oq_col, ns_col = st.columns(2, gap="medium")
                with oq_col:
                    render_html('<div class="mm-section-head">Open questions</div>')
                    items = "".join(f'<li style="margin-bottom:6px; color:#334155; font-size:0.87rem;">{html.escape(q)}</li>' for q in mom.open_questions)
                    render_html(f'<div class="mm-sheet" style="padding:15px 18px;"><ul style="margin:0; padding-left:16px;">{items}</ul></div>')
                with ns_col:
                    render_html('<div class="mm-section-head">Next steps</div>')
                    items = "".join(f'<li style="margin-bottom:6px; color:#334155; font-size:0.87rem;">{html.escape(ns)}</li>' for ns in mom.next_steps)
                    render_html(f'<div class="mm-sheet" style="padding:15px 18px;"><ul style="margin:0; padding-left:16px;">{items}</ul></div>')
            elif has_oq:
                render_html('<div class="mm-section-head">Open questions</div>')
                items = "".join(f'<li style="margin-bottom:6px; color:#334155; font-size:0.87rem;">{html.escape(q)}</li>' for q in mom.open_questions)
                render_html(f'<div class="mm-sheet" style="padding:15px 18px;"><ul style="margin:0; padding-left:16px;">{items}</ul></div>')
            elif has_ns:
                render_html('<div class="mm-section-head">Next steps</div>')
                items = "".join(f'<li style="margin-bottom:6px; color:#334155; font-size:0.87rem;">{html.escape(ns)}</li>' for ns in mom.next_steps)
                render_html(f'<div class="mm-sheet" style="padding:15px 18px;"><ul style="margin:0; padding-left:16px;">{items}</ul></div>')

    with col_side:
        if mom.speaker_stats:
            render_html('<div class="mm-section-head">Who spoke</div>')
            bar_segments = []
            legend_rows = []
            for spk in mom.speaker_stats:
                pal = get_speaker_palette(spk.speaker_name, known_speakers)
                pct = max(2.0, spk.talk_percentage)
                bar_segments.append(
                    f'<div style="width:{pct:.1f}%; background:{pal["dot"]}; height:100%;" title="{html.escape(spk.speaker_name)}: {spk.talk_percentage:.1f}%"></div>'
                )
                legend_rows.append(
                    f'<div class="mm-speaker-row">'
                    f'<span style="display:inline-flex; align-items:center; gap:8px; color:#0F172A; font-weight:500;">'
                    f'<span style="width:8px; height:8px; border-radius:99px; background:{pal["dot"]}; display:inline-block;"></span>'
                    f'{html.escape(spk.speaker_name)}'
                    f'</span>'
                    f'<span style="color:#64748B; font-size:0.8rem;">'
                    f'<strong style="color:#0F172A;">{spk.talk_percentage:.0f}%</strong> · {spk.talk_time_seconds:.0f}s · {spk.assigned_tasks_count} tasks'
                    f'</span>'
                    f'</div>'
                )
            render_html(
                f'<div class="mm-sheet" style="padding:15px 18px;">'
                f'<div class="mm-stacked-bar">{"".join(bar_segments)}</div>'
                f'{"".join(legend_rows)}'
                f'</div>'
            )


# ------------------------------------------------------------------------------
# TAB 2: ACTION ITEMS
# ------------------------------------------------------------------------------
with tab_tasks:
    pct_done = int((done_tasks / total_tasks) * 100) if total_tasks else 0
    render_html(
        f"""
        <div style="display:flex; justify-content:space-between; align-items:baseline;">
            <div style="font-size:0.88rem; font-weight:600; color:#0F172A;">{done_tasks} of {total_tasks} completed</div>
            <div style="font-family:'JetBrains Mono', monospace; font-size:0.76rem; color:#64748B;">{pct_done}%</div>
        </div>
        <div class="mm-prog-track"><div class="mm-prog-fill" style="width:{pct_done}%;"></div></div>
        """
    )

    assignees_list = ["All team members"] + sorted(list(set(a.assignee for a in mom.action_items)))
    status_list = ["All statuses", "TODO", "IN_PROGRESS", "DONE"]

    fc1, fc2 = st.columns([1.5, 1])
    with fc1:
        sel_assignee = st.selectbox("Owner", assignees_list, key=f"flt_owner_{active_meeting.id}")
    with fc2:
        sel_status = st.selectbox(
            "Status",
            status_list,
            format_func=lambda s: {"All statuses": "All statuses", "TODO": "To do", "IN_PROGRESS": "In progress", "DONE": "Done"}[s],
            key=f"flt_stat_{active_meeting.id}",
        )

    filtered_tasks = mom.action_items
    if sel_assignee != "All team members":
        filtered_tasks = [t for t in filtered_tasks if t.assignee == sel_assignee]
    if sel_status != "All statuses":
        filtered_tasks = [t for t in filtered_tasks if t.status == sel_status]

    if not filtered_tasks:
        st.info("No action items match the selected filters.")
    else:
        grouped: Dict[str, List[ActionItem]] = {}
        for t in filtered_tasks:
            grouped.setdefault(t.assignee, []).append(t)

        for assignee, tasks in grouped.items():
            render_html(
                f"""
                <div style="display:flex; align-items:center; gap:8px; margin:18px 0 8px 0;">
                    {render_avatar(assignee, known_speakers)}
                    <span style="font-size:0.98rem; font-weight:600; color:#0F172A;">{html.escape(assignee)}</span>
                    <span style="font-size:0.76rem; color:#64748B;">· {len(tasks)} {'task' if len(tasks) == 1 else 'tasks'}</span>
                </div>
                """
            )

            for task in tasks:
                prio_cls = {"HIGH": "mm-prio-high", "MEDIUM": "mm-prio-medium", "LOW": "mm-prio-low"}.get(task.priority, "mm-prio-low")
                prio_label = {"HIGH": "High", "MEDIUM": "Medium", "LOW": "Low"}.get(task.priority, task.priority)
                done_cls = "is-done" if task.status == "DONE" else ""
                quote_html = (
                    f'<div class="mm-task-quote">“{html.escape(task.context)}”'
                    + (f' <span style="color:#94A3B8; font-family:\'JetBrains Mono\', monospace; font-size:0.72rem;">· {html.escape(task.timestamp)}</span>' if task.timestamp else "")
                    + "</div>"
                    if task.context
                    else ""
                )

                c_task, c_ctrl = st.columns([3.6, 1.7], vertical_alignment="center")
                with c_task:
                    render_html(
                        f"""
                        <div class="mm-task-card {done_cls}">
                            <div class="mm-task-meta">
                                <span class="mm-badge {prio_cls}">{prio_label}</span>
                                <span class="mm-badge mm-due-pill">Due: {html.escape(task.deadline or 'TBD')}</span>
                            </div>
                            <div class="mm-task-text">{html.escape(task.task_description)}</div>
                            {quote_html}
                        </div>
                        """
                    )
                with c_ctrl:
                    w_key = f"seg_{active_meeting.id}_{task.task_id}"
                    st.segmented_control(
                        "Status",
                        options=["TODO", "IN_PROGRESS", "DONE"],
                        default=task.status,
                        required=True,
                        format_func=lambda s: {"TODO": "To do", "IN_PROGRESS": "Active", "DONE": "Done"}[s],
                        label_visibility="collapsed",
                        key=w_key,
                        on_change=_on_task_status_change,
                        args=(active_meeting.id, task.task_id, w_key),
                    )


# ------------------------------------------------------------------------------
# TAB 3: ASK ABOUT CALL
# ------------------------------------------------------------------------------
with tab_ask:
    qa_head, qa_clr = st.columns([5, 1])
    with qa_head:
        render_html('<div class="mm-section-head">Ask about this meeting</div>')
        st.caption(f"Grounded in {active_meeting.title} with exact transcript citations.")
    with qa_clr:
        if st.button("Clear chat", key=f"clr_chat_{active_meeting.id}", use_container_width=True):
            active_meeting.chat_history = []
            st.session_state.db.save_meeting(active_meeting)
            st.rerun()

    agent = MeetingAgent(meeting=active_meeting)
    sample_person = mom.participants[1] if len(mom.participants) > 1 else (mom.participants[0] if mom.participants else "Rahul")
    short_person = sample_person.split("(")[0].strip()

    suggestions = [
        ("Planned activities", "What activities and competitions are planned?"),
        (f"{short_person}'s tasks", f"What task was {sample_person} assigned?"),
        ("Key decisions", "What were the key decisions agreed upon in this meeting?"),
        ("All deadlines", "List all the deadlines and milestones agreed upon by each person."),
        ("Follow-up email", "Draft a formal follow-up email summarizing the meeting for all attendees."),
    ]

    # Filter out initial robotic greeting boilerplate from demo if present
    filtered_history = [
        m for m in active_meeting.chat_history
        if not (m.role == "assistant" and "Meeting Intelligence AI Agent" in m.content)
    ]

    if not filtered_history:
        render_html(
            """
            <div class="mm-sheet" style="text-align:center; padding:28px 20px; color:#64748B;">
                <div style="font-weight:600; color:#0F172A; margin-bottom:4px;">Ask anything about this call</div>
                <div style="font-size:0.84rem;">Click a prompt below or type a question to inspect tasks, decisions, or quotes.</div>
            </div>
            """
        )
    else:
        with st.container(height=410, border=False):
            for msg in filtered_history:
                msg_avatar = ":material/graphic_eq:" if msg.role == "assistant" else ":material/person:"
                with st.chat_message(msg.role, avatar=msg_avatar):
                    st.markdown(msg.content)
                    if msg.citations:
                        with st.expander(f"Sources ({len(msg.citations)} citations)", expanded=False):
                            for cit in msg.citations:
                                render_html(
                                    f"""
                                    <div class="mm-cit-chip">
                                        <span class="mm-cit-time">{html.escape(cit.timestamp_str)}</span>
                                        <strong>{html.escape(cit.speaker)}:</strong>
                                        “{html.escape(cit.text_snippet)}”
                                    </div>
                                    """
                                )

    quick_prompt = None
    p_cols = st.columns(len(suggestions))
    for idx, (short_lbl, full_q) in enumerate(suggestions):
        with p_cols[idx]:
            if st.button(short_lbl, key=f"qbtn_{active_meeting.id}_{idx}", use_container_width=True):
                quick_prompt = full_q

    render_html('<div style="height: 16px;"></div>')
    user_question = st.chat_input(f"Ask about {active_meeting.title}...")

    prompt_to_run = quick_prompt or user_question
    if prompt_to_run:
        active_meeting.chat_history.append(ChatMessage(role="user", content=prompt_to_run))
        with st.spinner("Searching transcript..."):
            response_msg = agent.ask(prompt_to_run)
        active_meeting.chat_history.append(response_msg)
        st.session_state.db.save_meeting(active_meeting)
        st.rerun()


# ------------------------------------------------------------------------------
# TAB 4: TRANSCRIPT
# ------------------------------------------------------------------------------
with tab_transcript:
    render_html('<div class="mm-section-head">Recording</div>')
    playable_audio = get_playable_audio_path(active_meeting)
    if playable_audio:
        if active_meeting.audio_file_path != playable_audio:
            active_meeting.audio_file_path = playable_audio
            st.session_state.db.save_meeting(active_meeting)
        st.audio(playable_audio)
    else:
        demo_audio_path = os.path.join(settings.audio_upload_dir, f"{active_meeting.id}_sample.wav")
        generate_synthetic_audio(demo_audio_path, duration_sec=18)
        active_meeting.audio_file_path = demo_audio_path
        st.session_state.db.save_meeting(active_meeting)
        st.audio(demo_audio_path)

    render_html('<div class="mm-section-head" style="margin-top:18px;">Transcript</div>')

    # Quick interactive speaker rename tool
    if transcript.utterances:
        unique_spks = list(dict.fromkeys(u.speaker for u in transcript.utterances))
        with st.expander("Rename / map speakers (e.g. Speaker 1 -> Rahul)"):
            st.caption("Replaces the selected speaker label across all transcript turns, talk-time analytics, and assigned tasks in this meeting.")
            r_c1, r_c2, r_c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
            with r_c1:
                spk_to_rename = st.selectbox("Current speaker label", unique_spks, key=f"spk_from_{active_meeting.id}")
            with r_c2:
                new_spk_name = st.text_input("New name (e.g. Rahul Sharma)", key=f"spk_to_{active_meeting.id}")
            with r_c3:
                if st.button("Apply", key=f"btn_rename_{active_meeting.id}", type="primary", use_container_width=True):
                    if new_spk_name.strip() and spk_to_rename:
                        old_val = spk_to_rename.strip()
                        new_val = new_spk_name.strip()
                        for u in transcript.utterances:
                            if u.speaker == old_val:
                                u.speaker = new_val
                        transcript.speakers = list(dict.fromkeys(u.speaker for u in transcript.utterances))
                        if mom.participants:
                            mom.participants = [new_val if p == old_val else p for p in mom.participants]
                        if mom.action_items:
                            for a in mom.action_items:
                                if a.assignee == old_val:
                                    a.assignee = new_val
                        mom.speaker_stats = DiarizationService.calculate_speaker_stats(transcript, mom.action_items)
                        active_meeting.transcript = transcript
                        active_meeting.mom = mom
                        st.session_state.db.save_meeting(active_meeting)
                        st.toast(f"Updated '{old_val}' to '{new_val}' across all records!")
                        st.rerun()

    search_query = st.text_input(
        "Search transcript",
        placeholder="Filter by keyword or speaker...",
        label_visibility="collapsed",
        key=f"tr_search_{active_meeting.id}",
    )

    if transcript.utterances:
        turns_html = []
        q_clean = search_query.strip()
        for u in transcript.utterances:
            safe_text = html.escape(u.text)
            if q_clean:
                if q_clean.lower() not in u.text.lower() and q_clean.lower() not in u.speaker.lower():
                    continue
                pattern = re.compile(re.escape(html.escape(q_clean)), re.IGNORECASE)
                safe_text = pattern.sub(lambda m: f'<mark class="mm-hl">{m.group(0)}</mark>', safe_text)

            turns_html.append(
                f'<div class="mm-turn">'
                f'<div>'
                f'<div class="mm-turn-speaker">{render_avatar(u.speaker, known_speakers)}<span>{html.escape(u.speaker)}</span></div>'
                f'<div class="mm-turn-time">{html.escape(u.start_time_str)} – {html.escape(u.end_time_str)}</div>'
                f'</div>'
                f'<div class="mm-turn-text">{safe_text}</div>'
                f'</div>'
            )

        if q_clean:
            st.caption(f"Showing {len(turns_html)} of {len(transcript.utterances)} segments matching '{q_clean}'")

        if turns_html:
            render_html(f'<div class="mm-transcript-sheet">{"".join(turns_html)}</div>')
        else:
            st.info(f"No spoken segments matched '{q_clean}'.")
    else:
        st.info("No transcript available.")


# ------------------------------------------------------------------------------
# TAB 5: EXPORT
# ------------------------------------------------------------------------------
with tab_export:
    render_html('<div class="mm-section-head">Download</div>')

    exp1, exp2, exp3 = st.columns(3, gap="medium")

    with exp1:
        pdf_exporter = PDFExporter()
        pdf_bytes = pdf_exporter.generate_pdf_bytes(mom)
        size_kb = len(pdf_bytes) / 1024
        render_html(
            """
            <div class="mm-export-card">
                <div class="mm-export-title">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#1D4ED8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                        <polyline points="14 2 14 8 20 8"></polyline>
                    </svg>
                    PDF report
                </div>
                <p class="mm-export-desc">Formatted minutes with executive summary, decisions, and action items.</p>
            </div>
            """
        )
        st.download_button(
            label=f"Download PDF ({size_kb:.0f} KB)",
            data=pdf_bytes,
            file_name=f"MoMeet_{active_meeting.id}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )

    with exp2:
        md_lines = [
            f"# {mom.title}",
            f"**Date:** {mom.date} | **Duration:** {mom.duration_str} | **Participants:** {', '.join(mom.participants)}",
            "",
            "## Summary",
            mom.executive_summary,
            "",
            "## Decisions",
        ]
        for d in mom.decisions:
            md_lines.append(f"- **{d.topic}**: {d.decision} *(Rationale: {d.rationale} · {d.timestamp})*")
        md_lines.append("\n## Action Items")
        for a in mom.action_items:
            mark = "x" if a.status == "DONE" else " "
            md_lines.append(f"- [{mark}] **{a.assignee}**: {a.task_description} (Due: {a.deadline})")
        md_text = "\n".join(md_lines)

        render_html(
            """
            <div class="mm-export-card">
                <div class="mm-export-title">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#1D4ED8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                        <polyline points="14 2 14 8 20 8"></polyline>
                        <line x1="16" y1="13" x2="8" y2="13"></line>
                        <line x1="16" y1="17" x2="8" y2="17"></line>
                    </svg>
                    Markdown (.md)
                </div>
                <p class="mm-export-desc">Formatted text notes ready for Notion, Obsidian, or GitHub.</p>
            </div>
            """
        )
        st.download_button(
            label="Download Markdown",
            data=md_text,
            file_name=f"MoMeet_{active_meeting.id}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with exp3:
        json_str = json.dumps(mom.model_dump(), indent=2)
        render_html(
            """
            <div class="mm-export-card">
                <div class="mm-export-title">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#1D4ED8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                        <polyline points="16 18 22 12 16 6"></polyline>
                        <polyline points="8 6 2 12 8 18"></polyline>
                    </svg>
                    JSON schema
                </div>
                <p class="mm-export-desc">Structured JSON payload for Linear, Jira, or custom API automations.</p>
            </div>
            """
        )
        st.download_button(
            label="Download JSON",
            data=json_str,
            file_name=f"MoMeet_{active_meeting.id}.json",
            mime="application/json",
            use_container_width=True,
        )

    st.markdown("---")
    render_html('<div class="mm-section-head">Follow-up email draft</div>')

    email_lines = [
        f"Subject: Notes & Action Items — {mom.title} ({date_human})",
        "",
        "Hi team,",
        "",
        "Here is a recap of our meeting and the agreed next steps.",
        "",
        "SUMMARY",
        mom.executive_summary,
        "",
        "DECISIONS",
    ]
    for d in mom.decisions:
        email_lines.append(f"- {d.topic}: {d.decision}")
    email_lines.append("")
    email_lines.append("ACTION ITEMS")
    for a in mom.action_items:
        email_lines.append(f"- {a.assignee}: {a.task_description} (Due: {a.deadline})")
    email_lines.extend(["", "Best,", "Sent via MoMeet"])

    st.text_area(
        "Email draft",
        value="\n".join(email_lines),
        height=220,
        label_visibility="collapsed",
        key=f"email_draft_{active_meeting.id}",
    )
