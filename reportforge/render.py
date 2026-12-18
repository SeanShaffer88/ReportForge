"""Dispatch rendering by output file extension."""

from __future__ import annotations

from pathlib import Path

from .errors import ReportForgeError
from .markdown_model import Block
from .render_docx import render_docx
from .render_html import render_html
from .render_md import render_markdown
from .render_pdf import render_pdf

SUPPORTED_EXTENSIONS = (".md", ".html", ".docx", ".pdf")


def render_to_file(blocks: list[Block], output_path: str | Path) -> None:
    """Render blocks to output_path; the format comes from the extension."""
    path = Path(output_path)
    ext = path.suffix.lower()
    if ext == ".md":
        path.write_text(render_markdown(blocks), encoding="utf-8")
    elif ext == ".html":
        path.write_text(render_html(blocks), encoding="utf-8")
    elif ext == ".docx":
        render_docx(blocks, path)
    elif ext == ".pdf":
        render_pdf(blocks, path)
    else:
        raise ReportForgeError(
            f"Unsupported output format '{ext or '(no extension)'}' for {path}. "
            f"Use one of: {', '.join(SUPPORTED_EXTENSIONS)}."
        )
