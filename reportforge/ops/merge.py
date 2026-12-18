"""merge: join Markdown files with a page break between them."""

from __future__ import annotations

from ..errors import ReportForgeError
from ..markdown_model import Block, PageBreak, parse_markdown
from ..render import render_to_file
from ..util import ensure_not_in_place, read_text


def run(input_paths: list[str], output_path: str, quiet: bool = False) -> None:
    """Join INPUTS in order into OUTPUT, with a page break between files.

    Page breaks render as a real page break in DOCX and PDF, and as a
    horizontal rule in HTML and Markdown.
    """
    if len(input_paths) < 2:
        raise ReportForgeError("merge needs at least two input files.")
    ensure_not_in_place(input_paths, output_path)
    blocks: list[Block] = []
    for index, path in enumerate(input_paths):
        if index:
            blocks.append(PageBreak())
        blocks.extend(parse_markdown(read_text(path)))
    render_to_file(blocks, output_path)
    if not quiet:
        print(f"Wrote {output_path}")
