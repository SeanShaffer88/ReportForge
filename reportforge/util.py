"""Small shared helpers for the ops modules."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .errors import ReportForgeError


def read_text(path: str | Path) -> str:
    """Read a UTF-8 text file, with a plain error when it cannot be read."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ReportForgeError(f"Input not found: {path}") from None
    except IsADirectoryError:
        raise ReportForgeError(f"Input is a directory, not a file: {path}") from None
    except UnicodeDecodeError:
        raise ReportForgeError(f"Input is not valid UTF-8 text: {path}") from None
    except OSError as exc:
        raise ReportForgeError(f"Cannot read {path}: {exc}") from None


def read_json(path: str | Path) -> Any:
    """Read and parse a JSON file, with a plain error when it is invalid."""
    text = read_text(path)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReportForgeError(f"Invalid JSON in {path}: {exc}") from None


def ensure_not_in_place(inputs: list[str | Path], output: str | Path) -> None:
    """Refuse to write output over any input path (never edit in place)."""
    out = Path(output).resolve()
    for item in inputs:
        if Path(item).resolve() == out:
            raise ReportForgeError(
                f"Output path is the same as an input path: {output}. "
                "ReportForge never edits files in place."
            )
