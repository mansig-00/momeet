# MoMeet — Human-Grade Meeting Intelligence Studio

> **Human-crafted Google Meet Intelligence, Structured Minutes of Meeting (MoM), Person-by-Person Task Allocation, Grounded Copilot with Timestamp Citations, and Boardroom-Ready Exports.**

---

## Key Capabilities

1. **Speech-to-Text & Ingestion**:
   - Ingests Google Meet recordings (`.mp4`, `.webm`, `.mp3`, `.wav`, `.m4a`) or direct Google Meet captions (`.vtt`, `.srt`, raw text).
   - Multilingual support (Whisper 99+ languages, including **Hindi & Hinglish** code-mixing).

2. **Automated Structured Minutes of the Meeting (MoM)**:
   - **Executive Summary**: High-level synthesis of discussion.
   - **Agenda Breakdown**: Topics, summaries, and key takeaways.
   - **Strategic Decisions Matrix**: Decision topic, rationale, proposer, and timestamp.
   - **Speaker Talk-Time Analytics**: Visual participation percentages and turn metrics.

3. **Person-by-Person Task & Action Item Allocation**:
   - Automatically maps every task to its specific assignee (e.g. *Person Y*, *Rahul*, *Priya*, *Vikram*).
   - Captures deadline, priority (High/Medium/Low), direct discussion context quote, and meeting timestamp.
   - Filterable task board by Assignee, Priority, and Status (`TODO`, `IN_PROGRESS`, `DONE`).

4. **Interactive AI Meeting Intelligence Agent**:
   - Answers specific meeting questions such as:
     - *"What task was Person Y assigned?"*
     - *"What were the key decisions made?"*
     - *"What deadlines were agreed upon?"*
     - *"Draft a follow-up email to all attendees"*
   - Provides **Timestamp Citations** linking answers back to the exact speaker and second in the transcript.

5. **Institutional Export Center**:
   - **Institutional PDF Report**: Built with ReportLab featuring branding, structured tables, metrics, and task matrices.
   - **Markdown Export (`.md`)** for Notion/Obsidian.
   - **Structured JSON Schema (`.json`)** for Jira / Linear / Asana task syncing.
   - **Ready-to-Send Email Draft** formatted for one-click copy into Gmail/Outlook.

---

## Cost & Constraints Breakdown

| Feature / Dimension | 100% Free / Local Mode | Ultra-Fast Cloud Acceleration |
| :--- | :--- | :--- |
| **Speech-to-Text (STT)** | Local `faster-whisper` (Free, offline) | Groq Whisper / OpenAI Whisper ($0.006 / min) |
| **LLM Intelligence** | Local `ollama` (Llama 3 / Mistral) or Offline Rule-Based Engine | Groq LLaMA-3.3-70B (~$0.001 / meet) or GPT-4o-mini |
| **Audio Cost for 45-min Meet** | **$0.00** | **~$0.02 - $0.05** |
| **Language Support** | 99+ Languages + Hinglish | 99+ Languages + Hinglish |
| **Internet Requirement** | Offline capable | Internet required for Cloud API |

---

## How to Run on a New Device

### Prerequisites (Only needed once)
- Install **Python 3.10, 3.11, or 3.12** from [python.org](https://www.python.org/downloads/).
- **Important:** During installation, check the box **"Add Python to PATH"**.

---

### Step-by-Step Instructions

#### Option A: 1-Click Launch on Windows (Recommended)
1. Extract `momeet.zip` to any folder on the new computer.
2. Open the extracted `momeet` folder.
3. Double-click **`run_app.bat`**.
   *(It automatically verifies dependencies, installs any missing packages, and opens the app in your browser at `http://localhost:8501`).*

---

#### Option B: Terminal / Command Prompt (Windows, Mac, Linux)
1. Extract `momeet.zip` and open a terminal inside the extracted folder:
   ```bash
   cd momeet
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the application:
   ```bash
   streamlit run app.py
   ```
4. The application will open automatically at:
   ```
   http://localhost:8501
   ```

---

### Ready-to-Use Features Out-of-the-Box
- **Zero Configuration Required:** The app comes pre-seeded with all 3 TechSpark meetings (Kickoff, Progress Check, Friday Review) complete with full audio recordings, transcripts, resolved speaker names, and action items.
- **AI Copilot & PDF Export:** Ask grounded questions with citations or download boardroom-ready PDF reports immediately.
- **Optional (Live Transcription):** To transcribe brand-new audio recordings or videos, enter a free Groq API key in the sidebar **Settings** tab. (You can also paste transcripts without any API key).

---

## Architecture & File Layout

```
meet-minutes-ai/
├── app.py                     # Streamlit multi-tab interactive web dashboard
├── config.py                  # Settings, API keys, paths, and model selectors
├── requirements.txt           # Python package dependencies
├── run_app.bat                # 1-click Windows startup script
├── core/
│   ├── models.py              # Pydantic data schemas (Utterance, Transcript, MoM, ActionItem)
│   ├── database.py            # SQLite meeting persistence manager
│   ├── vector_store.py        # Hybrid transcript search & retrieval index
│   └── prompts.py             # System prompts for MoM extraction & Meeting Agent
├── services/
│   ├── audio_processor.py     # FFmpeg & PySoundFile audio extraction
│   ├── transcription.py       # Whisper STT & Caption parser
│   ├── diarization.py         # Speaker talk-time analytics & participant tagging
│   ├── mom_generator.py       # MoM, Decision, and Task extraction engine
│   ├── meeting_agent.py       # Q&A agent with citation timestamps
│   └── pdf_exporter.py        # ReportLab institutional PDF generator
├── sample_data/
│   ├── demo_meetings.py       # Pre-configured demo datasets for zero-key instant testing
│   ├── sprint_42_sync.wav     # Synthetic test audio file
│   └── q4_broker_expansion.wav# Synthetic test audio file
└── data/                      # SQLite database & uploaded audio storage
```

---

## Testing Person Y Task Queries

1. Open the **"AI Meeting Agent"** tab.
2. Click the quick button: `[What task was Rahul assigned?]` or type:
   > *"What task was Priya assigned and what are her deadlines?"*
3. The agent will return:
   - **Assignee**: Priya (Frontend Lead)
   - **Task**: Complete Multi-Factor Authentication (MFA) UI and integrate PDF export for Strategy Tear Sheet.
   - **Deadline**: Thursday 2:00 PM (Priority: HIGH).
   - **Verified Citation**: `[01:43] Priya (Frontend Lead): "I will finalize the multi-factor authentication UI and integrate the PDF export button..."`
