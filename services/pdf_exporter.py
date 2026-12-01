"""
AlgoEdge MeetMinutes AI — Institutional PDF Report Exporter
===========================================================
Generates formatted Minutes of Meeting (MoM) PDF documents using ReportLab,
matching corporate and institutional reporting standards.
"""

from __future__ import annotations

from pathlib import Path
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)
from reportlab.pdfgen import canvas
from loguru import logger

from config import EXPORTS_DIR
from core.models import MinutesOfMeeting


class NumberedCanvas(canvas.Canvas):
    """Canvas supporting page numbers and running header/footer."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_decorations(self, page_count):
        self.saveState()
        
        # Header (pages 2+)
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 7.5)
            self.setFillColor(colors.HexColor("#053762"))
            self.drawString(45, 755, "ALGOEDGE MEETMINUTES AI - MINUTES OF THE MEETING")
            self.setFont("Helvetica", 7.5)
            self.setFillColor(colors.HexColor("#718096"))
            self.drawRightString(567, 755, "EXECUTIVE REPORT")
            self.setStrokeColor(colors.HexColor("#CBD5E0"))
            self.setLineWidth(0.75)
            self.line(45, 748, 567, 748)

        # Footer (all pages)
        self.setStrokeColor(colors.HexColor("#CBD5E0"))
        self.setLineWidth(0.75)
        self.line(45, 38, 567, 38)
        
        self.setFont("Helvetica", 7.5)
        self.setFillColor(colors.HexColor("#718096"))
        self.drawString(45, 26, "Generated via AlgoEdge MeetMinutes AI Platform - Confidential")
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(567, 26, page_text)
        
        self.restoreState()


class PDFExporter:
    """Generates styled PDF Minutes of Meeting reports."""

    @staticmethod
    def export_mom_pdf(mom: MinutesOfMeeting, output_path: Path | None = None) -> Path:
        """Builds a complete PDF report from a MinutesOfMeeting model."""
        if output_path is None:
            clean_title = "".join(c for c in mom.title if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
            output_path = EXPORTS_DIR / f"{mom.meeting_id}_{clean_title}_MoM.pdf"

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=letter,
            leftMargin=45,
            rightMargin=45,
            topMargin=40,
            bottomMargin=45,
        )

        styles = getSampleStyleSheet()

        PRIMARY = colors.HexColor("#053762")
        SECONDARY = colors.HexColor("#1A365D")
        TEXT_DARK = colors.HexColor("#1A202C")
        TEXT_MUTED = colors.HexColor("#4A5568")
        BG_LIGHT = colors.HexColor("#F8FAFC")
        BORDER_COLOR = colors.HexColor("#E2E8F0")

        title_style = ParagraphStyle(
            "DocTitle",
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=PRIMARY,
            spaceAfter=3,
        )

        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=TEXT_MUTED,
            spaceAfter=8,
        )

        h1_style = ParagraphStyle(
            "SectionH1",
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            textColor=PRIMARY,
            spaceBefore=7,
            spaceAfter=3,
            keepWithNext=True,
        )

        body_style = ParagraphStyle(
            "BodyDark",
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=TEXT_DARK,
            spaceAfter=3,
        )

        bullet_style = ParagraphStyle(
            "BulletText",
            parent=body_style,
            leftIndent=10,
            firstLineIndent=-6,
            spaceAfter=1.5,
        )

        table_header_style = ParagraphStyle(
            "TableHeader",
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.white,
        )

        table_cell_style = ParagraphStyle(
            "TableCell",
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.5,
            textColor=TEXT_DARK,
        )

        table_cell_bold = ParagraphStyle(
            "TableCellBold",
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9.5,
            textColor=PRIMARY,
        )

        story = []

        # Header Title
        story.append(Paragraph(f"Minutes of Meeting: {mom.title}", title_style))
        story.append(Paragraph(f"Meeting Date: {mom.date} | Time: {mom.time} | Duration: {mom.duration_str}", subtitle_style))

        # Metadata Profile Box
        participants_str = ", ".join(mom.participants) if mom.participants else "Team"
        meta_data = [
            [
                Paragraph(f"<b>Meeting ID:</b> {mom.meeting_id}", body_style),
                Paragraph(f"<b>Duration:</b> {mom.duration_str}", body_style),
            ],
            [
                Paragraph(f"<b>Attendees:</b> {participants_str}", body_style),
                Paragraph(f"<b>Date:</b> {mom.date}", body_style),
            ],
        ]
        t_meta = Table(meta_data, colWidths=[260, 262])
        t_meta.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
            ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
            ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
            ('TOPPADDING', (0,0), (-1,-1), 3),
            ('BOTTOMPADDING', (0,0), (-1,-1), 3),
            ('LEFTPADDING', (0,0), (-1,-1), 6),
            ('RIGHTPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(t_meta)
        story.append(Spacer(1, 5))

        # Section 1: Executive Summary
        story.append(Paragraph("1. Executive Summary", h1_style))
        for p in mom.executive_summary.split("\n\n"):
            if p.strip():
                story.append(Paragraph(p.strip(), body_style))
        story.append(Spacer(1, 4))

        # Section 2: Action Items / Tasks by Person
        story.append(Paragraph("2. Action Items & Task Assignments (By Person)", h1_style))
        if mom.action_items:
            action_rows = [
                [
                    Paragraph("Task ID", table_header_style),
                    Paragraph("Action Item Description", table_header_style),
                    Paragraph("Assignee", table_header_style),
                    Paragraph("Deadline", table_header_style),
                    Paragraph("Priority", table_header_style),
                    Paragraph("Time", table_header_style),
                ]
            ]
            for item in mom.action_items:
                pri_color = "#c0392b" if item.priority == "HIGH" else ("#2b6cb0" if item.priority == "MEDIUM" else "#4a5568")
                action_rows.append([
                    Paragraph(f"<code>{item.task_id}</code>", table_cell_bold),
                    Paragraph(item.task_description, table_cell_style),
                    Paragraph(f"<b>{item.assignee}</b>", table_cell_style),
                    Paragraph(item.deadline or "TBD", table_cell_style),
                    Paragraph(f"<font color='{pri_color}'><b>{item.priority}</b></font>", table_cell_style),
                    Paragraph(item.timestamp or "-", table_cell_style),
                ])

            t_actions = Table(action_rows, colWidths=[65, 207, 95, 75, 50, 30])
            t_actions.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), PRIMARY),
                ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
                ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
                ('TOPPADDING', (0,0), (-1,-1), 2.5),
                ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
                ('LEFTPADDING', (0,0), (-1,-1), 4),
                ('RIGHTPADDING', (0,0), (-1,-1), 4),
            ]))
            story.append(t_actions)
        else:
            story.append(Paragraph("No explicit action items were assigned during this session.", body_style))
        story.append(Spacer(1, 5))

        # Section 3: Key Decisions
        story.append(Paragraph("3. Key Decisions & Agreements", h1_style))
        if mom.decisions:
            dec_rows = [
                [
                    Paragraph("Topic", table_header_style),
                    Paragraph("Decision Agreed", table_header_style),
                    Paragraph("Rationale / Background", table_header_style),
                    Paragraph("Proposed By", table_header_style),
                ]
            ]
            for d in mom.decisions:
                dec_rows.append([
                    Paragraph(f"<b>{d.topic}</b>", table_cell_bold),
                    Paragraph(d.decision, table_cell_style),
                    Paragraph(d.rationale or "-", table_cell_style),
                    Paragraph(d.proposed_by or "Team", table_cell_style),
                ])

            t_dec = Table(dec_rows, colWidths=[110, 180, 152, 80])
            t_dec.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), PRIMARY),
                ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
                ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
                ('TOPPADDING', (0,0), (-1,-1), 2.5),
                ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
                ('LEFTPADDING', (0,0), (-1,-1), 4),
                ('RIGHTPADDING', (0,0), (-1,-1), 4),
            ]))
            story.append(t_dec)
        else:
            story.append(Paragraph("No strategic decisions were recorded for this meeting.", body_style))
        story.append(Spacer(1, 5))

        # Section 4: Agenda Topics
        if mom.agenda_topics:
            story.append(Paragraph("4. Discussion by Agenda Topics", h1_style))
            for top in mom.agenda_topics:
                story.append(Paragraph(f"<b>{top.topic}</b> ({top.time_range})", ParagraphStyle("H2", parent=body_style, fontName="Helvetica-Bold", textColor=SECONDARY)))
                story.append(Paragraph(top.summary, body_style))
                for pt in top.key_points:
                    story.append(Paragraph(f"- {pt}", bullet_style))
                story.append(Spacer(1, 3))

        # Section 5: Speaker Engagement Stats
        if mom.speaker_stats:
            story.append(Paragraph("5. Participant Talk-Time & Engagement Analytics", h1_style))
            spk_rows = [
                [
                    Paragraph("Participant", table_header_style),
                    Paragraph("Talk Time (Sec)", table_header_style),
                    Paragraph("Share of Discussion (%)", table_header_style),
                    Paragraph("Utterances", table_header_style),
                    Paragraph("Assigned Tasks", table_header_style),
                ]
            ]
            for s in mom.speaker_stats:
                spk_rows.append([
                    Paragraph(f"<b>{s.speaker_name}</b>", table_cell_bold),
                    Paragraph(f"{s.talk_time_seconds:.1f}s", table_cell_style),
                    Paragraph(f"{s.talk_percentage:.1f}%", table_cell_style),
                    Paragraph(str(s.utterance_count), table_cell_style),
                    Paragraph(str(s.assigned_tasks_count), table_cell_style),
                ])

            t_spk = Table(spk_rows, colWidths=[152, 90, 110, 80, 90])
            t_spk.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), PRIMARY),
                ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
                ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
                ('TOPPADDING', (0,0), (-1,-1), 2.5),
                ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
                ('LEFTPADDING', (0,0), (-1,-1), 4),
                ('RIGHTPADDING', (0,0), (-1,-1), 4),
            ]))
            story.append(t_spk)

        # Build Document
        doc.build(story, canvasmaker=NumberedCanvas)
        logger.info(f"Generated PDF Minutes of Meeting report at {output_path}")
        return output_path

    def generate_pdf_bytes(self, mom: MinutesOfMeeting) -> bytes:
        """Builds and returns PDF report as raw bytes in memory."""
        import io
        buffer = io.BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=45,
            rightMargin=45,
            topMargin=40,
            bottomMargin=45,
        )

        styles = getSampleStyleSheet()

        PRIMARY = colors.HexColor("#053762")
        SECONDARY = colors.HexColor("#1A365D")
        TEXT_DARK = colors.HexColor("#1A202C")
        TEXT_MUTED = colors.HexColor("#4A5568")
        BG_LIGHT = colors.HexColor("#F8FAFC")
        BORDER_COLOR = colors.HexColor("#E2E8F0")

        title_style = ParagraphStyle(
            "DocTitle",
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=PRIMARY,
            spaceAfter=3,
        )

        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=TEXT_MUTED,
            spaceAfter=8,
        )

        h1_style = ParagraphStyle(
            "SectionH1",
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            textColor=PRIMARY,
            spaceBefore=7,
            spaceAfter=3,
            keepWithNext=True,
        )

        body_style = ParagraphStyle(
            "BodyDark",
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=TEXT_DARK,
            spaceAfter=3,
        )

        table_header_style = ParagraphStyle(
            "TableHeader",
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.white,
            alignment=0,
        )

        table_cell_style = ParagraphStyle(
            "TableCell",
            fontName="Helvetica",
            fontSize=7,
            leading=9,
            textColor=TEXT_DARK,
            alignment=0,
        )

        table_cell_bold = ParagraphStyle(
            "TableCellBold",
            fontName="Helvetica-Bold",
            fontSize=7,
            leading=9,
            textColor=TEXT_DARK,
            alignment=0,
        )

        story = []

        # Header Title
        story.append(Paragraph(f"MINUTES OF THE MEETING: {mom.title.upper()}", title_style))
        meta_str = f"Date: <b>{mom.date}</b> &nbsp;|&nbsp; Time: <b>{mom.time}</b> &nbsp;|&nbsp; Duration: <b>{mom.duration_str}</b> &nbsp;|&nbsp; Meeting ID: <b>{mom.meeting_id}</b>"
        story.append(Paragraph(meta_str, subtitle_style))
        story.append(Spacer(1, 4))

        # Participants Table
        if mom.participants:
            p_text = ", ".join(mom.participants)
            t_part = Table([[Paragraph("<b>ATTENDEES / PARTICIPANTS:</b>", table_cell_bold), Paragraph(p_text, table_cell_style)]], colWidths=[140, 382])
            t_part.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
                ('BOX', (0,0), (-1,-1), 0.5, BORDER_COLOR),
                ('TOPPADDING', (0,0), (-1,-1), 4),
                ('BOTTOMPADDING', (0,0), (-1,-1), 4),
                ('LEFTPADDING', (0,0), (-1,-1), 6),
                ('RIGHTPADDING', (0,0), (-1,-1), 6),
            ]))
            story.append(t_part)
            story.append(Spacer(1, 6))

        # 1. Executive Summary
        story.append(Paragraph("1. Executive Summary", h1_style))
        story.append(Paragraph(mom.executive_summary.replace("\n", "<br/>"), body_style))
        story.append(Spacer(1, 5))

        # 2. Key Decisions
        if mom.decisions:
            story.append(Paragraph("2. Strategic Decisions Made", h1_style))
            dec_rows = [
                [
                    Paragraph("Topic / Area", table_header_style),
                    Paragraph("Decision Agreed", table_header_style),
                    Paragraph("Rationale / Impact", table_header_style),
                    Paragraph("Proposer", table_header_style),
                    Paragraph("Time", table_header_style),
                ]
            ]
            for d in mom.decisions:
                dec_rows.append([
                    Paragraph(f"<b>{d.topic}</b>", table_cell_bold),
                    Paragraph(d.decision, table_cell_style),
                    Paragraph(d.rationale, table_cell_style),
                    Paragraph(d.proposed_by or "Consensus", table_cell_style),
                    Paragraph(d.timestamp, table_cell_style),
                ])

            t_dec = Table(dec_rows, colWidths=[100, 160, 162, 65, 35])
            t_dec.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), PRIMARY),
                ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
                ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
                ('TOPPADDING', (0,0), (-1,-1), 3),
                ('BOTTOMPADDING', (0,0), (-1,-1), 3),
                ('LEFTPADDING', (0,0), (-1,-1), 4),
                ('RIGHTPADDING', (0,0), (-1,-1), 4),
            ]))
            story.append(t_dec)
            story.append(Spacer(1, 6))

        # 3. Action Items Segregated by Person
        if mom.action_items:
            story.append(Paragraph("3. Action Items & Task Allocations (Segregated by Person)", h1_style))
            task_rows = [
                [
                    Paragraph("Assignee", table_header_style),
                    Paragraph("Action Item Description", table_header_style),
                    Paragraph("Deadline", table_header_style),
                    Paragraph("Priority", table_header_style),
                    Paragraph("Time", table_header_style),
                ]
            ]
            for a in mom.action_items:
                task_rows.append([
                    Paragraph(f"<b>{a.assignee}</b>", table_cell_bold),
                    Paragraph(a.task_description, table_cell_style),
                    Paragraph(f"<b>{a.deadline}</b>", table_cell_style),
                    Paragraph(a.priority, table_cell_style),
                    Paragraph(a.timestamp, table_cell_style),
                ])

            t_task = Table(task_rows, colWidths=[110, 232, 90, 50, 40])
            t_task.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), SECONDARY),
                ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
                ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
                ('TOPPADDING', (0,0), (-1,-1), 3),
                ('BOTTOMPADDING', (0,0), (-1,-1), 3),
                ('LEFTPADDING', (0,0), (-1,-1), 4),
                ('RIGHTPADDING', (0,0), (-1,-1), 4),
            ]))
            story.append(t_task)
            story.append(Spacer(1, 6))

        # 4. Open Questions & Next Steps
        if mom.open_questions or mom.next_steps:
            story.append(Paragraph("4. Open Questions & Next Steps", h1_style))
            if mom.open_questions:
                story.append(Paragraph("<b>Unresolved Questions:</b>", table_cell_bold))
                for q in mom.open_questions:
                    story.append(Paragraph(f"- {q}", body_style))
            if mom.next_steps:
                story.append(Spacer(1, 2))
                story.append(Paragraph("<b>Next Milestones:</b>", table_cell_bold))
                for n in mom.next_steps:
                    story.append(Paragraph(f"- {n}", body_style))
            story.append(Spacer(1, 5))

        # Build Document
        doc.build(story, canvasmaker=NumberedCanvas)
        buffer.seek(0)
        return buffer.getvalue()

