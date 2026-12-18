"""Template rendering: fill ``{{key}}`` placeholders from JSON data."""

from __future__ import annotations

import re
from typing import Any

from .errors import ReportForgeError

PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.\-]+)\s*\}\}")
_LINE_ALONE_RE = re.compile(r"^\s*\{\{\s*([A-Za-z0-9_.\-]+)\s*\}\}\s*$")


def find_placeholders(text: str) -> list[str]:
    """Return placeholder keys in order of first appearance, without repeats."""
    keys: list[str] = []
    for match in PLACEHOLDER_RE.finditer(text):
        key = match.group(1)
        if key not in keys:
            keys.append(key)
    return keys


def format_value(value: Any) -> str:
    """Format one JSON value as plain text for substitution."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    if isinstance(value, list):
        return ", ".join(format_value(item) for item in value)
    if isinstance(value, dict):
        raise ReportForgeError(
            "Data values must be strings, numbers, booleans, or lists; "
            "nested objects are not supported."
        )
    return str(value)


def render_template(text: str, data: dict[str, Any], strict: bool = False) -> str:
    """Fill every ``{{key}}`` placeholder in text from data.

    A placeholder alone on its line whose value is a list renders as a
    bullet list. Anywhere else, a list joins with ", ". Missing keys are
    an error. With strict=True, unused data keys are an error too.
    """
    used = find_placeholders(text)
    missing = [key for key in used if key not in data]
    if missing:
        names = ", ".join(f"'{key}'" for key in missing)
        raise ReportForgeError(f"Missing key in data: {names}")
    if strict:
        unused = [key for key in data if key not in used]
        if unused:
            names = ", ".join(f"'{key}'" for key in unused)
            raise ReportForgeError(f"Unused data keys (strict mode): {names}")

    out_lines: list[str] = []
    for line in text.splitlines():
        alone = _LINE_ALONE_RE.match(line)
        if alone:
            value = data[alone.group(1)]
            if isinstance(value, list):
                out_lines.extend(f"- {format_value(item)}" for item in value)
            else:
                out_lines.append(format_value(value))
        else:
            out_lines.append(
                PLACEHOLDER_RE.sub(lambda m: format_value(data[m.group(1)]), line)
            )
    result = "\n".join(out_lines)
    if text.endswith("\n"):
        result += "\n"
    return result
