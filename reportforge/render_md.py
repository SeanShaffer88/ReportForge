"""Render the block model back to Markdown text."""

from __future__ import annotations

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


def runs_to_markdown(runs: Runs) -> str:
    """Render a run list as Markdown inline text."""
    parts: list[str] = []
    for run in runs:
        if run.code:
            parts.append(f"`{run.text}`")
        elif run.bold and run.italic:
            parts.append(f"***{run.text}***")
        elif run.bold:
            parts.append(f"**{run.text}**")
        elif run.italic:
            parts.append(f"*{run.text}*")
        else:
            parts.append(run.text)
    return "".join(parts)


def _cell_to_markdown(runs: Runs) -> str:
    return runs_to_markdown(runs).replace("|", "\\|")


def render_markdown(blocks: list[Block]) -> str:
    """Render blocks as a normalized Markdown document."""
    chunks: list[str] = []
    for block in blocks:
        if isinstance(block, Heading):
            chunks.append("#" * block.level + " " + runs_to_markdown(block.runs))
        elif isinstance(block, Paragraph):
            chunks.append(runs_to_markdown(block.runs))
        elif isinstance(block, BulletList):
            chunks.append("\n".join("- " + runs_to_markdown(item) for item in block.items))
        elif isinstance(block, NumberedList):
            chunks.append(
                "\n".join(
                    f"{index}. " + runs_to_markdown(item)
                    for index, item in enumerate(block.items, start=1)
                )
            )
        elif isinstance(block, TableBlock):
            header = "| " + " | ".join(_cell_to_markdown(c) for c in block.header) + " |"
            separator = "| " + " | ".join("---" for _ in block.header) + " |"
            rows = [
                "| " + " | ".join(_cell_to_markdown(c) for c in row) + " |"
                for row in block.rows
            ]
            chunks.append("\n".join([header, separator, *rows]))
        elif isinstance(block, Blockquote):
            inner = render_markdown(block.blocks).rstrip("\n")
            quoted = "\n".join(
                "> " + line if line.strip() else ">" for line in inner.splitlines()
            )
            chunks.append(quoted)
        elif isinstance(block, (HorizontalRule, PageBreak)):
            chunks.append("---")
    return "\n\n".join(chunks) + "\n"
