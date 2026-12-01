"""
Conversational AI Meeting Intelligence Agent
======================================================================
Answers specific natural language questions regarding meeting discussions,
task assignments ("What task was person Y assigned?"), decisions, and follow-ups.
"""

from __future__ import annotations
import json
from typing import List, Optional
import requests
from loguru import logger

from config import settings
from core.models import Meeting, ChatMessage, ChatCitation, ActionItem
from core.prompts import MEETING_AGENT_SYSTEM_PROMPT, EMAIL_DRAFT_SYSTEM_PROMPT
from core.vector_store import TranscriptSearchIndex


class MeetingAgent:
    """Conversational AI Assistant with full meeting context and citations."""

    def __init__(self, meeting: Meeting):
        self.meeting = meeting
        self.transcript = meeting.transcript
        self.mom = meeting.mom
        self.index = TranscriptSearchIndex(self.transcript, self.mom) if self.transcript else None

    def answer_query(self, user_query: str, append_history: bool = False) -> ChatMessage:
        """Processes user query and returns structured ChatMessage with citations."""
        logger.info(f"MeetingAgent processing query: '{user_query}'")

        # 1. Retrieve top relevant transcript snippets & citations
        citations: List[ChatCitation] = []
        if self.index:
            citations = self.index.search(user_query, top_k=4)

        # 2. Check for specialized intents (e.g. task lookup for Person Y)
        person_tasks = self._find_tasks_by_person_query(user_query)

        # 3. Call LLM for conversational generation
        answer_text = ""
        if settings.groq_api_key or settings.openai_api_key or settings.gemini_api_key:
            try:
                answer_text = self._generate_llm_response(user_query, citations, person_tasks)
            except Exception as e:
                logger.warning(f"LLM Agent call failed ({e}). Using rule-based synthesis.")
                answer_text = self._synthesize_rule_based_response(user_query, citations, person_tasks)
        else:
            answer_text = self._synthesize_rule_based_response(user_query, citations, person_tasks)

        msg = ChatMessage(
            role="assistant",
            content=answer_text,
            citations=citations,
        )

        if append_history and self.meeting:
            self.meeting.chat_history.append(ChatMessage(role="user", content=user_query))
            self.meeting.chat_history.append(msg)

        return msg

    def ask(self, user_query: str, append_history: bool = False) -> ChatMessage:
        """Alias for answer_query."""
        return self.answer_query(user_query, append_history=append_history)


    def _find_tasks_by_person_query(self, query: str) -> List[ActionItem]:
        """Identifies if the user is asking about tasks assigned to specific persons."""
        if not self.mom or not self.mom.action_items:
            return []

        q_lower = query.lower()

        # If user is asking "What did X say" or "What did X propose", don't treat as purely a task list
        if any(w in q_lower for w in ["what did", "say", "said", "point", "propose", "suggest"]):
            return []

        # Map Person aliases (e.g. Person 1, Person 2, Person 3)
        alias_map = {
            "person 1": "aisha",
            "person 2": "rahul",
            "person 3": "priya",
        }
        for alias, target in alias_map.items():
            if alias in q_lower:
                q_lower += f" {target}"

        matched_tasks = []

        # Check each assignee against query
        for task in self.mom.action_items:
            assignee_name = task.assignee.lower().split("(")[0].strip()
            if assignee_name in q_lower or (len(assignee_name) > 3 and assignee_name in q_lower):
                matched_tasks.append(task)

        return matched_tasks

    def _generate_llm_response(
        self,
        user_query: str,
        citations: List[ChatCitation],
        person_tasks: List[ActionItem],
    ) -> str:
        """Calls active LLM with context, structured MoM facts, and citations."""
        context_parts = []
        if self.mom:
            context_parts.append(f"Meeting Title: {self.mom.title}")
            context_parts.append(f"Date: {self.mom.date} | Duration: {self.mom.duration_str}")
            context_parts.append(f"Executive Summary: {self.mom.executive_summary}")
            
            # Action items context
            tasks_str = "\n".join([
                f"- Task: {t.task_description} | Assignee: {t.assignee} | Deadline: {t.deadline} | Priority: {t.priority} | Timestamp: {t.timestamp}"
                for t in self.mom.action_items
            ])
            context_parts.append(f"All Action Items:\n{tasks_str}")

            # Decisions context
            decs_str = "\n".join([
                f"- Decision: {d.decision} | Topic: {d.topic} | Proposed By: {d.proposed_by or 'N/A'} | Timestamp: {d.timestamp}"
                for d in self.mom.decisions
            ])
            context_parts.append(f"Key Decisions:\n{decs_str}")

        if citations:
            cits_str = "\n".join([f"[{c.timestamp_str}] {c.speaker}: \"{c.text_snippet}\"" for c in citations])
            context_parts.append(f"Relevant Transcript Citations:\n{cits_str}")

        full_context = "\n\n".join(context_parts)

        # 1. Call Groq
        if settings.groq_api_key:
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {settings.groq_api_key}", "Content-Type": "application/json"}
            messages = [
                {"role": "system", "content": MEETING_AGENT_SYSTEM_PROMPT},
                {"role": "user", "content": f"Context:\n{full_context}\n\nQuestion:\n{user_query}"},
            ]
            models_to_try = [
                settings.llm_model,
                "openai/gpt-oss-120b",
                "qwen/qwen3.8-27b",
                "openai/gpt-oss-20b",
                "llama-3.3-70b-versatile",
            ]
            unique_models = list(dict.fromkeys([m for m in models_to_try if m]))
            for mod in unique_models:
                try:
                    payload = {
                        "model": mod,
                        "messages": messages,
                        "temperature": 0.2,
                    }
                    resp = requests.post(url, headers=headers, json=payload, timeout=30)
                    if resp.status_code == 200:
                        logger.info(f"Groq agent response generated using model={mod}")
                        return resp.json()["choices"][0]["message"]["content"]
                except Exception as e:
                    logger.warning(f"Groq agent call error on model {mod}: {e}")

        # 2. Call OpenAI
        if settings.openai_api_key:
            try:
                url = "https://api.openai.com/v1/chat/completions"
                headers = {"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"}
                payload = {
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": MEETING_AGENT_SYSTEM_PROMPT},
                        {"role": "user", "content": f"Context:\n{full_context}\n\nQuestion:\n{user_query}"},
                    ],
                    "temperature": 0.2,
                }
                resp = requests.post(url, headers=headers, json=payload, timeout=30)
                if resp.status_code == 200:
                    return resp.json()["choices"][0]["message"]["content"]
            except Exception as e:
                logger.warning(f"OpenAI agent call error: {e}")

        # 3. Call Gemini
        if settings.gemini_api_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={settings.gemini_api_key}"
                payload = {
                    "contents": [{
                        "parts": [{"text": f"{MEETING_AGENT_SYSTEM_PROMPT}\n\nContext:\n{full_context}\n\nQuestion:\n{user_query}"}]
                    }]
                }
                resp = requests.post(url, json=payload, timeout=30)
                if resp.status_code == 200:
                    data = resp.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                logger.warning(f"Gemini agent call error: {e}")

        return self._synthesize_rule_based_response(user_query, citations, person_tasks)

    def _synthesize_rule_based_response(
        self,
        user_query: str,
        citations: List[ChatCitation],
        person_tasks: List[ActionItem],
    ) -> str:
        """Smart deterministic RAG cross-answering synthesis engine scoped per meeting."""
        q_lower = user_query.lower()

        # Identify active meeting context (only treat pre-seeded demo IDs as demo meetings)
        meeting_id = (self.meeting.id if self.meeting else "").upper()
        meeting_title = (self.meeting.title if self.meeting else "").lower()
        is_techspark_1 = meeting_id == "TECH-FEST-001"
        is_techspark_2 = meeting_id == "TECHSPARK-002"
        is_techspark_3 = meeting_id == "TECHSPARK-003"
        is_tech_fest = is_techspark_1 or is_techspark_2 or is_techspark_3

        current_participants = self.mom.participants if (self.mom and self.mom.participants) else []
        participants_str = ", ".join(current_participants) if current_participants else "all attendees"

        # 1. Greetings & Conversational Openers
        if q_lower.strip() in ["hi", "hello", "hey", "hola", "good morning", "good evening", "good afternoon", "greetings", "help", "start"]:
            sample_person = current_participants[0] if current_participants else "Person Y"
            return (
                f"### Meeting Assistant Ready\n\n"
                f"Hello! I am your AI Meeting Intelligence Agent for **{self.meeting.title}**.\n\n"
                f"- **Meeting Date:** {self.mom.date if self.mom else 'N/A'}\n"
                f"- **Participants:** {participants_str}\n"
                f"- **Duration:** {self.mom.duration_str if self.mom else 'N/A'}\n\n"
                f"You can ask me questions such as:\n"
                f"- *'What task was {sample_person} assigned?'*\n"
                f"- *'What were the key decisions agreed upon?'*\n"
                f"- *'What deadlines were set for each person?'*\n"
                f"- *'Draft a follow-up email summarizing the meeting.'*\n\n"
                f"Type your question below or click any of the Quick Action buttons!"
            )

        # 2. Individual Person Task Queries (When person is matched in current meeting)
        if person_tasks:
            grouped: dict = {}
            for t in person_tasks:
                grouped.setdefault(t.assignee, []).append(t)

            lines = []
            for assignee, tasks in grouped.items():
                lines.append(f"### Tasks Assigned to **{assignee}**\n")
                for idx, t in enumerate(tasks, start=1):
                    lines.append(f"**{idx}. {t.task_description}**")
                    lines.append(f"- **Deadline:** `{t.deadline}`")
                    lines.append(f"- **Priority:** `{t.priority}`")
                    lines.append(f"- **Timestamp:** `[{t.timestamp}]`")
                    if t.context:
                        lines.append(f"- *Context:* \"{t.context}\"")
                    lines.append("")
            return "\n".join(lines)

        # 4. Decisions query (Universal)
        is_deadline_q = any(w in q_lower for w in ["deadline", "timeline", "due date", "milestone"])
        is_task_q = any(w in q_lower for w in ["task", "action item", "todo", "deliverable"])
        is_activity_q = any(w in q_lower for w in ["activit", "competition", "quiz", "event", "venue", "promot", "budget", "sponsor"])

        if not (is_deadline_q or is_task_q or is_activity_q) and any(w in q_lower for w in ["decision", "decisions", "decided", "outcome", "consensus", "agreed"]):
            if self.mom and self.mom.decisions:
                lines = [f"### Key Decisions Made - {self.meeting.title}\n"]
                for idx, d in enumerate(self.mom.decisions, start=1):
                    lines.append(f"**{idx}. {d.topic}**")
                    lines.append(f"- **Decision:** {d.decision}")
                    lines.append(f"- **Rationale:** {d.rationale}")
                    lines.append(f"- **Proposed by:** `{d.proposed_by or 'Team'}` | `[{d.timestamp}]`\n")
                return "\n".join(lines)

        # 5. Email draft query (Universal)
        if any(w in q_lower for w in ["email", "draft", "follow-up", "follow up", "mail"]):
            if self.mom:
                return (
                    f"### Draft Follow-Up Email\n\n"
                    f"**Subject:** [Follow-Up] {self.mom.title} - Action Items & Decisions\n\n"
                    f"Hi Team,\n\n"
                    f"Thank you for attending today's sync. Here is a summary of the key outcomes and action items:\n\n"
                    f"**Executive Summary:**\n{self.mom.executive_summary}\n\n"
                    f"**Key Action Items:**\n" +
                    "\n".join([f"- **{t.assignee}:** {t.task_description} (Due: {t.deadline})" for t in self.mom.action_items]) +
                    f"\n\n**Next Steps:** {self.mom.next_steps[-1] if self.mom.next_steps else 'Team review meeting'}\n\n"
                    f"Best regards,\n{self.mom.participants[0] if self.mom.participants else 'Team Lead'}"
                )

        # 6. General Task / Action items query (Universal)
        if any(w in q_lower for w in ["all task", "action item", "todo", "assigned tasks", "action items"]):
            if self.mom and self.mom.action_items:
                lines = [f"### Meeting Action Items Summary - {self.meeting.title}\n"]
                for idx, t in enumerate(self.mom.action_items, start=1):
                    lines.append(f"**{idx}. {t.task_description}**")
                    lines.append(f"  * **Assignee:** **{t.assignee}** | **Deadline:** `{t.deadline}` | **Priority:** `{t.priority}` | `[{t.timestamp}]`")
                return "\n".join(lines)

        # =====================================================================
        # SPECIFIC MEETING DOMAIN INTELLIGENCE
        # =====================================================================

        # --- A. COLLEGE TECH FEST PLANNING (TECH-FEST-001) ---
        if is_tech_fest:
            # Questions guide / meta prompt
            if any(w in q_lower for w in ["ques regarding", "question regarding", "what questions", "what can i ask", "sample question", "suggest questions", "how to ask", "what to ask"]):
                return (
                    "### Questions You Can Ask Regarding the College Tech Fest Meeting\n\n"
                    "You can ask me any question about the **College Tech Fest Planning** meeting:\n\n"
                    "**1. Activities & Competitions:**\n"
                    "- *'What activities and competitions are planned for the tech fest?'*\n"
                    "- *'What did Rahul propose regarding competitions and prizes?'*\n\n"
                    "**2. Venue, Equipment & Logistics:**\n"
                    "- *'Where will the tech fest be held?'*\n"
                    "- *'What arrangements did Priya make for the auditorium?'*\n\n"
                    "**3. Budget & Financial Controls:**\n"
                    "- *'What did Aisha say about the budget?'*\n"
                    "- *'Who is preparing the estimated budget and when is it due?'*\n\n"
                    "**4. Promotions & Marketing:**\n"
                    "- *'How is Rahul planning to promote the tech fest?'*\n"
                    "- *'What did Aisha say about registration links?'*\n\n"
                    "**5. Responsibilities & Tasks:**\n"
                    "- *'What task was Person 1 (Aisha) assigned?'*\n"
                    "- *'What task was Person 2 (Rahul) assigned?'*\n"
                    "- *'What task was Person 3 (Priya) assigned?'*\n\n"
                    "**6. Deadlines & Milestones:**\n"
                    "- *'What deadlines were set for each person?'*\n"
                    "- *'What is due tomorrow, Thursday, and Friday?'*"
                )

            # Planned Activities & Competitions
            if any(w in q_lower for w in ["activit", "competiti", "coding", "quiz", "prize", "winner", "award", "event", "web dev"]) and not any(w in q_lower for w in ["certificate", "template"]):
                return (
                    "### Planned Activities & Competitions\n\n"
                    "During the planning sync, the team finalized the core student competitions for the College Tech Fest:\n\n"
                    "1. **Coding Competition & Tech Quiz (`[01:04]`, `[01:17]`):**\n"
                    "   - **Coding Competition:** Focuses on algorithm problem solving and programming skills.\n"
                    "   - **Web Development / Tech Quiz:** Interactive trivia and technical quiz designed to attract broad participation across batches.\n\n"
                    "2. **Prizes & Incentives (`[01:17]`):**\n"
                    "   - **Incentive Strategy:** Rahul suggested announcing small prizes for winners to motivate students and maximize turnout.\n"
                    "   - **Promotion:** Rahul will incorporate the coding competition, quiz, and prize announcements directly into the social media content and promotional video (`[01:17]`).\n\n"
                    "3. **Participant Reception & Registration (`[01:32]`):**\n"
                    "   - **Entrance Desk:** Priya confirmed that a dedicated registration desk will be placed at the entrance with student volunteers to guide participants into the activities.\n\n"
                    "4. **Final Consensus (`[01:46]`):**\n"
                    "   - Aisha formally summarized the decision: *'We'll organize a coding competition and a quiz. Rahul will handle marketing and promotional content by Friday'*."
                )

            # Venue, Auditorium & Logistics
            if any(w in q_lower for w in ["venue", "auditorium", "where", "location", "place", "held", "hall", "equipment", "microphone", "projector", "chair", "refreshment", "arrangement"]):
                return (
                    "### Venue & Logistics Arrangements\n\n"
                    "Priya (Logistics Head) and Aisha (Team Leader) aligned on the following venue and logistical setup:\n\n"
                    "1. **Main Auditorium Status (`[00:44]`):**\n"
                    "   - Priya confirmed the **Main Auditorium** is available on the proposed fest date.\n"
                    "   - **Action Item:** Priya will contact college administration to obtain final written confirmation by **tomorrow** (`[00:44]`).\n\n"
                    "2. **Audio-Visual & Seating Equipment (`[00:44]`, `[01:32]`):**\n"
                    "   - Priya identified necessary equipment: microphones, projectors, chairs, and refreshments (`[00:44]`).\n"
                    "   - Priya will prepare a structured list of required equipment and volunteer allocations (`[01:32]`).\n\n"
                    "3. **Participant Reception Desk (`[01:32]`):**\n"
                    "   - A dedicated registration desk will be established at the auditorium entrance with assigned student volunteers to guide attendees (`[01:32]`).\n\n"
                    "4. **Delivery Deadline (`[02:20]`):**\n"
                    "   - Priya committed: *'I'll send the venue update and budget estimate in our group'* by **tomorrow**."
                )

            # Judge & Professor Mehta
            if any(w in q_lower for w in ["judge", "mehta", "professor mehta", "guest judge", "faculty"]):
                if is_techspark_3:
                    return (
                        "### Coding Competition Judge - Progress & Status\n\n"
                        "1. **Faculty Recommendation (`[01:33]`):**\n"
                        "   - The computer science faculty suggested **Professor Mehta** for the coding competition judge (`[01:33]`).\n"
                        "2. **Confirmation Action Item (`[01:33]`):**\n"
                        "   - Aisha will follow up with faculty and confirm Professor Mehta by **Sunday** (`[01:33]`).\n"
                        "3. **Promotional Inclusion (`[01:42]`):**\n"
                        "   - Once Professor Mehta confirms, Rahul will add his name to the poster and video description (`[01:42]`)."
                    )
                else:
                    return (
                        "### Coding Competition Judge\n\n"
                        "1. **Need Identified (`[01:27]`):**\n"
                        "   - In Meeting 2, Priya noted the team did not have a judge for the coding competition yet (`[01:27]`).\n"
                        "2. **Action Item (`[01:33]`):**\n"
                        "   - Aisha committed: *'I\\'ll ask the computer science faculty and try to get a judge confirmed by Monday'* (`[01:33]`).\n"
                        "3. **Marketing Impact (`[01:40]`):**\n"
                        "   - Rahul noted that securing a respected judge will allow adding their name to posters to attract more students (`[01:40]`)."
                    )

            # Banners & Printing Quotes
            if any(w in q_lower for w in ["banner", "quote", "4500", "4,500", "5200", "5,200", "cheaper shop", "print shop"]):
                if is_techspark_3:
                    return (
                        "### Banner Quotes & Printing Decision\n\n"
                        "1. **Quotes Received (`[00:38]`):**\n"
                        "   - Priya collected quotes from two printing shops: **₹4,500** and **₹5,200** (`[00:38]`).\n"
                        "   - Priya recommended the cheaper shop since material and print quality were identical.\n"
                        "2. **Official Decision (`[00:50]`):**\n"
                        "   - Aisha agreed and decided: *'we will print the banners at the shop that quoted four thousand five hundred'* (`[00:50]`).\n"
                        "3. **Execution (`[00:57]`):**\n"
                        "   - Priya committed to placing the banner printing order **today** (`[00:57]`)."
                    )
                else:
                    return (
                        "### Banner Printing Quotes\n\n"
                        "1. **Action Item (`[01:46]`, `[01:54]`):**\n"
                        "   - Aisha asked Priya to collect quotes for banners from two printing shops by **Wednesday** to compare prices (`[01:46]`).\n"
                        "   - Priya confirmed she will collect both quotes by Wednesday and share them in the team group (`[01:54]`)."
                    )

            # Prize Certificates
            if any(w in q_lower for w in ["certificate", "template", "prize certificate"]):
                if is_techspark_3:
                    return (
                        "### Prize Certificates Assignment & Workflow\n\n"
                        "1. **Design Template (`[01:58]`):**\n"
                        "   - Rahul committed to sending the designed certificate template by **Tuesday** (`[01:58]`).\n"
                        "2. **Printing (`[02:01]`):**\n"
                        "   - Priya agreed to print all prize certificates once she receives the template from Rahul (`[02:01]`)."
                    )
                else:
                    return (
                        "### Prize Certificates\n\n"
                        "1. **Open Discussion (`[02:00]`):**\n"
                        "   - Aisha raised the question of who will handle prize certificates, as no one had taken that responsibility (`[02:00]`).\n"
                        "2. **Offer (`[02:06]`):**\n"
                        "   - Rahul volunteered: *'I can design the certificate template if someone else prints them'* (`[02:06]`).\n"
                        "   - Aisha decided to keep the matter open and make the final decision at the Friday review (`[02:11]`)."
                    )

            # Participants & Registrations
            if any(w in q_lower for w in ["participant", "registration", "attendee", "how many", "140", "200", "two hundred"]):
                if is_techspark_3:
                    return (
                        "### Participant Registrations & Planning Number\n\n"
                        "1. **Current Registrations (`[01:12]`):**\n"
                        "   - Rahul reported that **140 students** have already registered, mostly through student WhatsApp groups (`[01:12]`).\n"
                        "   - He projected registrations will cross 200 once the promotional video goes live.\n"
                        "2. **Planning Target Agreed (`[01:22]`):**\n"
                        "   - Aisha instructed: *'Priya, keep two hundred as the planning number for chairs and refreshments'* (`[01:22]`).\n"
                        "   - Priya confirmed she will plan logistics for 200 attendees (`[01:29]`)."
                    )
                else:
                    return (
                        "### Expected Participants\n\n"
                        "1. **Status:**\n"
                        "   - In the initial kickoff meeting, participant turnout was held as an **open question** (`[02:15]`, `[02:22]`).\n"
                        "   - Priya noted attendance depends on student registrations once posters and social media links are published."
                    )

            # Poster Design (Dark Background)
            if any(w in q_lower for w in ["poster design", "dark background", "which poster", "design 2", "second design"]):
                return (
                    "### Poster Design Decision\n\n"
                    "1. **Options Presented (`[00:51]`):**\n"
                    "   - Rahul prepared two poster design options and asked for team feedback (`[00:51]`).\n"
                    "2. **Selection (`[01:03]`):**\n"
                    "   - Aisha selected the **second design (dark background)**: *'I prefer the second design, the one with the dark background. It looks more like a tech event'* (`[01:03]`).\n"
                    "3. **Execution (`[01:10]`):**\n"
                    "   - Rahul agreed to proceed with the second design and finalize social media assets by Friday."
                )

            # Chief Guest
            if any(w in q_lower for w in ["chief guest", "guest of honor", "vip"]):
                return (
                    "### Chief Guest Discussion\n\n"
                    "1. **Open Question (`[02:05]`):**\n"
                    "   - Aisha raised the question of whether to invite an external chief guest for the prize distribution (`[02:05]`).\n"
                    "2. **Budget Constraint (`[02:05]`, `[02:15]`):**\n"
                    "   - Aisha noted uncertainty about remaining funds. Priya agreed to check remaining budget after printing expenses and revisit next week (`[02:15]`)."
                )

            # Budget & Expenses
            if any(w in q_lower for w in ["budget", "expense", "cost", "fund", "estimate", "financial", "money", "spending", "sixty thousand", "60000", "60,000"]):
                if is_techspark_2 or is_techspark_3:
                    return (
                        "### Budget Approval & Breakdown\n\n"
                        "1. **Estimate Submitted (`[00:09]`):**\n"
                        "   - Priya sent the budget estimate in the group totaling **sixty thousand rupees (₹60,000)** (`[00:09]`).\n"
                        "   - The amount covers competition prizes, printing, refreshments, and equipment rentals.\n"
                        "2. **Formal Approval (`[00:24]`):**\n"
                        "   - Aisha ratified the budget: *'I think sixty thousand is reasonable. Let\\'s decide it: the budget is approved at sixty thousand rupees'* (`[00:24]`).\n"
                        "3. **Cost Savings on Banners (`[00:50]` in Review):**\n"
                        "   - Priya chose the ₹4,500 vendor over the ₹5,200 quote for promotional banners, saving ₹700."
                    )
                else:
                    return (
                        "### Budget & Expense Management\n\n"
                        "The team established clear budget controls to ensure cost discipline:\n\n"
                        "1. **Budget Directive (`[01:04]`):**\n"
                        "   - Aisha (Team Leader) instructed: *'Please also prepare an estimated budget so we can avoid unnecessary expenses'* (`[01:04]`).\n\n"
                        "2. **Logistics Budget Scope:**\n"
                        "   - The budget will cover auditorium administrative clearance, equipment rentals (microphones, projectors), seating arrangements, refreshments, and competition prizes (`[00:44]`, `[01:17]`).\n\n"
                        "3. **Deadline & Deliverable (`[01:46]`, `[02:20]`):**\n"
                        "   - Priya agreed to prepare the estimated budget and send the update in the team communication group by **tomorrow**."
                    )

            # Promotional Video (Review Meeting Specific)
            if is_techspark_3 and any(w in q_lower for w in ["video", "trailer", "link", "registration link"]):
                return (
                    "### Promotional Video Review & Feedback\n\n"
                    "1. **Draft Presented (`[00:06]`):**\n"
                    "   - Rahul shared the 40-second draft showing the coding competition, quiz, prizes, and registration link (`[00:06]`).\n"
                    "2. **Aisha's Feedback (`[00:18]`):**\n"
                    "   - Aisha reviewed the draft: *'It looks good, but the text at the end is too small to read on a phone. Please make the registration link bigger'* (`[00:18]`).\n"
                    "3. **Publication Timeline (`[00:27]`):**\n"
                    "   - Rahul agreed to fix the text and publish the finalized video on **Saturday morning** (`[00:27]`)."
                )

            # Promotions & Marketing
            if any(w in q_lower for w in ["promot", "market", "instagram", "whatsapp", "poster", "video", "social media", "registration link", "post", "link", "trailer"]):
                return (
                    "### Marketing & Promotional Strategy\n\n"
                    "Rahul (Marketing Head) and Aisha (Team Leader) outlined a comprehensive multi-channel promotional campaign:\n\n"
                    "1. **Promotional Channels (`[00:16]`):**\n"
                    "   - **Social & Chat:** Event promotion via Instagram stories/posts and student WhatsApp groups (`[00:16]`).\n"
                    "   - **Campus Posters:** Physical posters placed across prominent college notice boards and departmental areas (`[00:16]`).\n"
                    "   - **Promotional Video:** A short promotional video will be produced to showcase the coding competition, quiz, and prizes (`[00:16]`, `[01:17]`).\n\n"
                    "2. **Mandatory Registration Links (`[00:34]`):**\n"
                    "   - Aisha emphasized: *'Please also include the registration link in every post'* to streamline student enrollment (`[00:34]`).\n\n"
                    "3. **Deliverables & Timeline (`[00:16]`, `[02:13]`):**\n"
                    "   - Rahul will finalize the posters and social media assets by **Friday** (`[00:16]`).\n"
                    "   - Rahul agreed to share the promotional draft with everyone in the team for review before publishing (`[02:13]`)."
                )

            # Deadlines & Timeline
            if any(w in q_lower for w in ["deadline", "timeline", "when", "date", "friday", "tomorrow", "thursday", "next meeting", "review", "time left", "two weeks", "how long", "milestone"]):
                return (
                    "### Master Deadlines & Milestone Matrix\n\n"
                    "The team established firm accountability deadlines across all workstreams:\n\n"
                    "| Participant | Role | Deliverable | Deadline | Priority |\n"
                    "| :--- | :--- | :--- | :--- | :--- |\n"
                    "| **Priya** | Logistics Head | Final Main Auditorium admin confirmation | **Tomorrow** | HIGH |\n"
                    "| **Priya** | Logistics Head | Prepare estimated budget & send in group | **Tomorrow** | HIGH |\n"
                    "| **Priya** | Logistics Head | Arrange AV equipment, refreshments & volunteer roster | **Tomorrow** | HIGH |\n"
                    "| **Aisha** | Team Leader | Coordinate with faculty & finalize event schedule | **Thursday** | HIGH |\n"
                    "| **Rahul** | Marketing Head | Prepare posters, social media content & promo video | **Friday** | HIGH |\n"
                    "| **Rahul** | Marketing Head | Share promotional drafts with team before publishing | **Friday** | MEDIUM |\n"
                    "| **All Team** | Full Committee | Reconvene for weekly progress review meeting | **Friday** | MEDIUM |\n"
                    "| **Full Team** | Event | College Tech Fest Launch | **In ~2 Weeks** | HIGH |"
                )

            # Speaker Specific Queries (Aisha, Rahul, Priya)
            if any(w in q_lower for w in ["what did aisha say", "aisha say", "aisha said", "aisha's point", "aisha propose", "aisha suggest"]):
                return (
                    "### Key Points & Statements by Aisha (Team Leader)\n\n"
                    "1. **Meeting Opening & Timeline (`[00:00]`):** Announced ~2 weeks left, opened discussions for promotions, venue, and activities.\n"
                    "2. **Promotions Directive (`[00:34]`):** Mandated including registration links in every promotional post.\n"
                    "3. **Budget Directive (`[01:04]`):** Instructed Priya to prepare an estimated budget to avoid unnecessary expenses.\n"
                    "4. **Decision Summary (`[01:46]`):** Confirmed coding competition and quiz, assigned responsibilities.\n"
                    "5. **Faculty Coordination (`[01:46]`):** Committed to coordinating with faculty and finalizing the event schedule by Thursday.\n"
                    "6. **Next Sync (`[02:26]`):** Scheduled progress review meeting for Friday."
                )

            if any(w in q_lower for w in ["what did rahul say", "rahul say", "rahul said", "rahul's point", "rahul propose", "rahul suggest"]):
                return (
                    "### Key Points & Statements by Rahul (Marketing Head)\n\n"
                    "1. **Promotions (`[00:16]`):** Proposed Instagram, WhatsApp, campus posters, and short promotional video by Friday.\n"
                    "2. **Activities & Prizes (`[01:17]`):** Proposed coding competition, tech quiz, and small prizes for winners to drive attendance.\n"
                    "3. **Draft Review (`[02:13]`):** Committed to sharing promotional drafts with the team before publishing."
                )

            if any(w in q_lower for w in ["what did priya say", "priya say", "priya said", "priya's point", "priya propose", "priya suggest"]):
                return (
                    "### Key Points & Statements by Priya (Logistics Head)\n\n"
                    "1. **Auditorium & Equipment (`[00:44]`):** Confirmed Main Auditorium availability, noted need for microphones, projectors, chairs, and refreshments, admin confirmation by tomorrow.\n"
                    "2. **Volunteers (`[01:32]`):** Proposed entrance registration desk with student volunteers.\n"
                    "3. **Group Update (`[02:20]`):** Committed to sending venue update and budget estimate in group by tomorrow."
                )

            # Meeting Overview / Summary
            if any(w in q_lower for w in ["tech fest", "about the meeting", "what is this meeting", "what was discussed", "tell me about", "overview", "summary", "summarize", "agenda", "what happened"]):
                return (
                    "### College Tech Fest Planning - Meeting Summary\n\n"
                    "**Context:** The planning committee convened to organize the upcoming College Tech Fest with approximately **two weeks** remaining.\n\n"
                    "**Attendees:**\n"
                    "- **Person 1 - Aisha (Team Leader):** Led the meeting, set budget directives, mandated registration links, coordinating with faculty, and schedule finalization by Thursday.\n"
                    "- **Person 2 - Rahul (Marketing Head):** Leading multi-channel campaign (Instagram, WhatsApp, posters, promo video) and proposed coding/quiz competitions with prizes.\n"
                    "- **Person 3 - Priya (Logistics Head):** Managing Main Auditorium admin confirmation, AV equipment, refreshments, estimated budget, and student volunteers.\n\n"
                    "**Core Outcomes:**\n"
                    "1. Approved coding competition and tech quiz with prizes.\n"
                    "2. Multi-channel marketing campaign rolling out by Friday.\n"
                    "3. Auditorium confirmation and budget estimate due tomorrow.\n"
                    "4. Event schedule finalized by Thursday; next review sync on Friday."
                )

        # 3. Contextual Answer with Citations (When search index has relevant matches)
        if citations:
            lines = [f"### Relevant Discussion for **'{user_query}'**\n"]
            lines.append(f"From the meeting records of **{self.meeting.title}**:\n")
            for c in citations:
                lines.append(f"- **[{c.timestamp_str}] {c.speaker}:** \"{c.text_snippet}\"")
            lines.append(f"\n*You can ask follow-up questions about participants ({participants_str}), action items, or decisions.*")
            return "\n".join(lines)

        # 8. Clean Context-Aware Fallback
        return (
            f"I reviewed the records for **{self.meeting.title}** regarding **'{user_query}'**.\n\n"
            f"- **Attendees:** {participants_str}\n"
            f"- **You can ask me about:**\n"
            f"  - Specific participant tasks (e.g., *'What task was {current_participants[0] if current_participants else 'Person Y'} assigned?'*)\n"
            f"  - Key strategic decisions and rationales\n"
            f"  - Deadlines and upcoming milestones\n"
            f"  - Drafting a follow-up email summarizing the meeting"
        )


