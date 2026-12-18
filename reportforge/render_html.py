"""Render the block model to one self-contained HTML file."""

from __future__ import annotations

import html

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
    runs_text,
)

CSS = """\
body { font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
       max-width: 760px; margin: 2rem auto; padding: 0 1rem;
       line-height: 1.55; color: #1a1a1a; }
h1, h2, h3 { line-height: 1.25; }
table { border-collapse: collapse; margin: 1rem 0; }
th, td { border: 1px solid #ccc; padding: 0.35rem 0.6rem; text-align: left; }
th { background: #f2f2f2; }
code { background: #f4f4f4; padding: 0.1em 0.3em; border-radius: 3px;
       font-family: ui-monospace, Consolas, monospace; }
blockquote { border-left: 3px solid #ccc; margin-left: 0;
             padding-left: 1rem; color: #555; }
hr.page-break { border: none; page-break-after: always; }
"""


def runs_to_html(runs: Runs) -> str:
    """Render runs as HTML. All text is escaped; markup comes only from flags."""
    parts: list[str] = []
    for run in runs:
        text = html.escape(run.text)
        if run.code:
            parts.append(f"<code>{text}</code>")
        elif run.bold and run.italic:
            parts.append(f"<strong><em>{text}</em></strong>")
        elif run.bold:
            parts.append(f"<strong>{text}</strong>")
        elif run.italic:
            parts.append(f"<em>{text}</em>")
        else:
            parts.append(text)
    return "".join(parts)


def _blocks_to_html(blocks: list[Block]) -> str:
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, Heading):
            level = min(block.level, 6)
            parts.append(f"<h{level}>{runs_to_html(block.runs)}</h{level}>")
        elif isinstance(block, Paragraph):
            parts.append(f"<p>{runs_to_html(block.runs)}</p>")
        elif isinstance(block, BulletList):
            items = "".join(f"<li>{runs_to_html(item)}</li>" for item in block.items)
            parts.append(f"<ul>{items}</ul>")
        elif isinstance(block, NumberedList):
            items = "".join(f"<li>{runs_to_html(item)}</li>" for item in block.items)
            parts.append(f"<ol>{items}</ol>")
        elif isinstance(block, TableBlock):
            head = "".join(f"<th>{runs_to_html(c)}</th>" for c in block.header)
            rows = "".join(
                "<tr>" + "".join(f"<td>{runs_to_html(c)}</td>" for c in row) + "</tr>"
                for row in block.rows
            )
            parts.append(f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>")
        elif isinstance(block, Blockquote):
            parts.append(f"<blockquote>{_blocks_to_html(block.blocks)}</blockquote>")
        elif isinstance(block, PageBreak):
            parts.append('<hr class="page-break">')
        elif isinstance(block, HorizontalRule):
            parts.append("<hr>")
    return "\n".join(parts)


def render_html(blocks: list[Block], title: str | None = None) -> str:
    """Render blocks as a complete HTML document with inline CSS."""
    if title is None:
        title = "Report"
        for block in blocks:
            if isinstance(block, Heading):
                title = runs_text(block.runs) or title
                break
    body = _blocks_to_html(blocks)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{html.escape(title)}</title>\n"
        f"<style>\n{CSS}</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n"
    )
