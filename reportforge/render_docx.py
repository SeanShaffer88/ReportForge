"""Render the block model to a Word (.docx) document via python-docx."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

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

CODE_FONT = "Consolas"


def _add_runs(paragraph, runs: Runs, force_bold: bool = False) -> None:
    for run_data in runs:
        run = paragraph.add_run(run_data.text)
        run.bold = run_data.bold or force_bold
        run.italic = run_data.italic
        if run_data.code:
            run.font.name = CODE_FONT


def _set_repeat_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def _add_horizontal_rule(doc: Document) -> None:
    paragraph = doc.add_paragraph()
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "999999")
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def _add_blocks(doc: Document, blocks: list[Block]) -> None:
    for block in blocks:
        if isinstance(block, Heading):
            level = max(1, min(block.level, 3))
            paragraph = doc.add_paragraph(style=f"Heading {level}")
            _add_runs(paragraph, block.runs)
        elif isinstance(block, Paragraph):
            paragraph = doc.add_paragraph()
            _add_runs(paragraph, block.runs)
        elif isinstance(block, BulletList):
            for item in block.items:
                paragraph = doc.add_paragraph(style="List Bullet")
                _add_runs(paragraph, item)
        elif isinstance(block, NumberedList):
            for item in block.items:
                paragraph = doc.add_paragraph(style="List Number")
                _add_runs(paragraph, item)
        elif isinstance(block, TableBlock):
            table = doc.add_table(rows=1, cols=len(block.header))
            table.style = "Table Grid"
            header_row = table.rows[0]
            _set_repeat_header(header_row)
            for cell, runs in zip(header_row.cells, block.header):
                paragraph = cell.paragraphs[0]
                _add_runs(paragraph, runs, force_bold=True)
            for row_data in block.rows:
                row = table.add_row()
                for cell, runs in zip(row.cells, row_data):
                    paragraph = cell.paragraphs[0]
                    _add_runs(paragraph, runs)
        elif isinstance(block, Blockquote):
            for inner in block.blocks:
                if isinstance(inner, Paragraph):
                    try:
                        paragraph = doc.add_paragraph(style="Quote")
                    except KeyError:
                        paragraph = doc.add_paragraph()
                    _add_runs(paragraph, inner.runs)
                else:
                    _add_blocks(doc, [inner])
        elif isinstance(block, PageBreak):
            doc.add_page_break()
        elif isinstance(block, HorizontalRule):
            _add_horizontal_rule(doc)


def render_docx(blocks: list[Block], output_path: str | Path) -> None:
    """Build a Word document from blocks and save it to output_path."""
    doc = Document()
    _add_blocks(doc, blocks)
    doc.save(str(output_path))
