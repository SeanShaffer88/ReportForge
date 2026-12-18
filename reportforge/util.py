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
    out = Path(output)
    try:
        resolved_out = out.resolve()
        for item in inputs:
            source = Path(item)
            same = source.resolve() == resolved_out
            if not same:
                try:
                    same = source.samefile(out)
                except FileNotFoundError:
                    pass  # A path that does not exist has no identity to compare.
            if same:
                raise ReportForgeError(
                    f"Output refers to an input file: {output}. "
                    "ReportForge never edits files in place."
                )
    except (OSError, RuntimeError) as exc:
        raise ReportForgeError(f"Cannot check output path {output}: {exc}") from None
