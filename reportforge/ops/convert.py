"""convert: convert one Markdown file to HTML, DOCX, PDF, or normalized MD."""

from __future__ import annotations

from ..markdown_model import parse_markdown
from ..render import render_to_file
from ..util import ensure_not_in_place, read_text


def run(input_path: str, output_path: str, quiet: bool = False) -> None:
    """Convert INPUT (Markdown) to OUTPUT; format comes from the extension."""
    ensure_not_in_place([input_path], output_path)
    blocks = parse_markdown(read_text(input_path))
    render_to_file(blocks, output_path)
    if not quiet:
        print(f"Wrote {output_path}")
