"""Render the block model to PDF via reportlab Platypus."""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    HRFlowable,
    ListFlowable,
    ListItem,
    PageBreak as RLPageBreak,
    Paragraph as RLParagraph,
    SimpleDocTemplate,
    Table,
    TableStyle,
)

from .markdown_model import (
    Block,
    Blockquote,
    BulletList,
    Heading,
    HorizontalRule,
    NumberedList,
    PageBreak,
    Paragraph,
    Runs,
    TableBlock,
)


def runs_to_markup(runs: Runs) -> str:
    """Render runs as reportlab paragraph markup. All text is escaped."""
    parts: list[str] = []
    for run in runs:
        text = escape(run.text)
        if run.code:
            parts.append(f'<font face="Courier">{text}</font>')
            continue
        if run.bold:
            text = f"<b>{text}</b>"
        if run.italic:
            text = f"<i>{text}</i>"
        parts.append(text)
    return "".join(parts)


def _styles():
    sheet = getSampleStyleSheet()
    quote = ParagraphStyle(
        "RFQuote",
        parent=sheet["Normal"],
        leftIndent=18,
        textColor=colors.HexColor("#555555"),
        spaceBefore=6,
        spaceAfter=6,
    )
    cell = ParagraphStyle("RFCell", parent=sheet["Normal"], fontSize=9, leading=12)
    cell_header = ParagraphStyle(
        "RFCellHeader", parent=cell, fontName="Helvetica-Bold"
    )
    return sheet, quote, cell, cell_header


def _blocks_to_story(blocks: list[Block], styles) -> list:
    sheet, quote_style, cell_style, cell_header_style = styles
    story: list = []
    for block in blocks:
        if isinstance(block, Heading):
            level = max(1, min(block.level, 3))
            story.append(
                RLParagraph(runs_to_markup(block.runs), sheet[f"Heading{level}"])
            )
        elif isinstance(block, Paragraph):
            story.append(RLParagraph(runs_to_markup(block.runs), sheet["Normal"]))
        elif isinstance(block, (BulletList, NumberedList)):
            items = [
                ListItem(RLParagraph(runs_to_markup(item), sheet["Normal"]))
                for item in block.items
            ]
            bullet_type = "bullet" if isinstance(block, BulletList) else "1"
            story.append(ListFlowable(items, bulletType=bullet_type))
        elif isinstance(block, TableBlock):
            data = [
                [RLParagraph(runs_to_markup(c), cell_header_style) for c in block.header]
            ]
            for row in block.rows:
                data.append(
                    [RLParagraph(runs_to_markup(c), cell_style) for c in row]
                )
            table = Table(data, repeatRows=1, hAlign="LEFT")
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2F2F2")),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(table)
        elif isinstance(block, Blockquote):
            for inner in block.blocks:
                if isinstance(inner, Paragraph):
                    story.append(RLParagraph(runs_to_markup(inner.runs), quote_style))
                else:
                    story.extend(_blocks_to_story([inner], styles))
        elif isinstance(block, PageBreak):
            story.append(RLPageBreak())
        elif isinstance(block, HorizontalRule):
            story.append(
                HRFlowable(
                    width="100%",
                    thickness=0.5,
                    color=colors.HexColor("#999999"),
                    spaceBefore=6,
                    spaceAfter=6,
                )
            )
    return story


def render_pdf(blocks: list[Block], output_path: str | Path) -> None:
    """Build a PDF from blocks and save it to output_path."""
    styles = _styles()
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=LETTER,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
        title="Report",
        author="ReportForge",
    )
    doc.build(_blocks_to_story(blocks, styles))
