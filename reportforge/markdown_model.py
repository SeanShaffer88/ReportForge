"""Shared Markdown block model and parser.

One parser turns Markdown text (the ReportForge subset) into a list of
block objects. Every renderer walks this same model, so all output
formats agree on structure.

Supported subset: headings (# to ###), paragraphs, bold, italic, inline
code, bullet lists, numbered lists, GitHub-style tables, horizontal
rules, and blockquotes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Union


@dataclass
class Run:
    """A span of inline text with simple formatting flags."""

    text: str
    bold: bool = False
    italic: bool = False
    code: bool = False


# One line of inline content is a list of runs.
Runs = list[Run]


@dataclass
class Heading:
    level: int
    runs: Runs


@dataclass
class Paragraph:
    runs: Runs


@dataclass
class BulletList:
    items: list[Runs]


@dataclass
class NumberedList:
    items: list[Runs]


@dataclass
class TableBlock:
    header: list[Runs]
    rows: list[list[Runs]]


@dataclass
class Blockquote:
    blocks: list["Block"]


@dataclass
class HorizontalRule:
    pass


@dataclass
class PageBreak:
    pass


Block = Union[
    Heading,
    Paragraph,
    BulletList,
    NumberedList,
    TableBlock,
    Blockquote,
    HorizontalRule,
    PageBreak,
]


# ---------------------------------------------------------------------------
# Inline parsing
# ---------------------------------------------------------------------------


def parse_inline(text: str, bold: bool = False, italic: bool = False) -> Runs:
    """Parse inline markup (``**bold**``, ``*italic*``, ```code```) into runs."""
    runs: Runs = []
    buf: list[str] = []

    def flush() -> None:
        if buf:
            runs.append(Run("".join(buf), bold=bold, italic=italic))
            buf.clear()

    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "`":
            j = text.find("`", i + 1)
            if j == -1:
                buf.append(ch)
                i += 1
                continue
            flush()
            runs.append(Run(text[i + 1 : j], code=True))
            i = j + 1
        elif text.startswith("***", i) or text.startswith("___", i):
            marker = text[i : i + 3]
            j = text.find(marker, i + 3)
            if j == -1:
                buf.append(ch)
                i += 1
                continue
            flush()
            runs.extend(parse_inline(text[i + 3 : j], bold=True, italic=True))
            i = j + 3
        elif text.startswith("**", i) or text.startswith("__", i):
            marker = text[i : i + 2]
            j = text.find(marker, i + 2)
            if j == -1:
                buf.append(ch)
                i += 1
                continue
            flush()
            runs.extend(parse_inline(text[i + 2 : j], bold=True, italic=italic))
            i = j + 2
        elif ch in "*_":
            j = text.find(ch, i + 1)
            if j == -1 or j == i + 1:
                buf.append(ch)
                i += 1
                continue
            flush()
            runs.extend(parse_inline(text[i + 1 : j], bold=bold, italic=True))
            i = j + 1
        else:
            buf.append(ch)
            i += 1
    flush()
    return runs


def plain_runs(text: str) -> Runs:
    """Wrap plain text as a single unformatted run."""
    return [Run(text)] if text else []


def runs_text(runs: Runs) -> str:
    """Return the plain text of a run list."""
    return "".join(run.text for run in runs)


def blocks_text(blocks: list[Block]) -> str:
    """Return all plain text contained in a block list."""
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, (Heading, Paragraph)):
            parts.append(runs_text(block.runs))
        elif isinstance(block, (BulletList, NumberedList)):
            parts.extend(runs_text(item) for item in block.items)
        elif isinstance(block, TableBlock):
            parts.extend(runs_text(cell) for cell in block.header)
            for row in block.rows:
                parts.extend(runs_text(cell) for cell in row)
        elif isinstance(block, Blockquote):
            parts.append(blocks_text(block.blocks))
    return "\n".join(part for part in parts if part)


# ---------------------------------------------------------------------------
# Block parsing
# ---------------------------------------------------------------------------

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_HR_RE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
_BULLET_RE = re.compile(r"^\s*[-*+]\s+(.*)$")
_NUMBERED_RE = re.compile(r"^\s*\d+[.)]\s+(.*)$")
_QUOTE_STRIP_RE = re.compile(r"^\s*>\s?")


def _is_table_separator(line: str) -> bool:
    stripped = line.strip()
    return bool(stripped) and set(stripped) <= set("|-: ") and "-" in stripped


def _split_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _is_table_start(lines: list[str], i: int) -> bool:
    return (
        "|" in lines[i]
        and i + 1 < len(lines)
        and _is_table_separator(lines[i + 1])
    )


def _starts_block(lines: list[str], i: int) -> bool:
    line = lines[i]
    return bool(
        _HEADING_RE.match(line)
        or _HR_RE.match(line)
        or line.lstrip().startswith(">")
        or _BULLET_RE.match(line)
        or _NUMBERED_RE.match(line)
        or _is_table_start(lines, i)
    )


def parse_markdown(text: str) -> list[Block]:
    """Parse Markdown text (the supported subset) into a block list."""
    lines = text.splitlines()
    blocks: list[Block] = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue

        heading = _HEADING_RE.match(line)
        if heading:
            blocks.append(
                Heading(level=len(heading.group(1)), runs=parse_inline(heading.group(2)))
            )
            i += 1
            continue

        if _HR_RE.match(line):
            blocks.append(HorizontalRule())
            i += 1
            continue

        if line.lstrip().startswith(">"):
            inner: list[str] = []
            while i < n and lines[i].lstrip().startswith(">"):
                inner.append(_QUOTE_STRIP_RE.sub("", lines[i]))
                i += 1
            blocks.append(Blockquote(blocks=parse_markdown("\n".join(inner))))
            continue

        if _is_table_start(lines, i):
            header = [parse_inline(cell) for cell in _split_row(line)]
            i += 2  # header line + separator line
            rows: list[list[Runs]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                cells = [parse_inline(cell) for cell in _split_row(lines[i])]
                cells = (cells + [[]] * len(header))[: len(header)]
                rows.append(cells)
                i += 1
            blocks.append(TableBlock(header=header, rows=rows))
            continue

        if _BULLET_RE.match(line):
            items: list[Runs] = []
            while i < n:
                match = _BULLET_RE.match(lines[i])
                if not match:
                    break
                items.append(parse_inline(match.group(1).strip()))
                i += 1
            blocks.append(BulletList(items=items))
            continue

        if _NUMBERED_RE.match(line):
            items = []
            while i < n:
                match = _NUMBERED_RE.match(lines[i])
                if not match:
                    break
                items.append(parse_inline(match.group(1).strip()))
                i += 1
            blocks.append(NumberedList(items=items))
            continue

        # Plain paragraph: gather lines until a blank line or a new block.
        para_lines: list[str] = []
        while i < n and lines[i].strip():
            if para_lines and _starts_block(lines, i):
                break
            para_lines.append(lines[i].strip())
            i += 1
        blocks.append(Paragraph(runs=parse_inline(" ".join(para_lines))))

    return blocks
