"""info: print facts about a Markdown or JSON file as JSON."""

from __future__ import annotations

import json
from pathlib import Path

from ..errors import ReportForgeError
from ..markdown_model import Heading, blocks_text, parse_markdown
from ..template import find_placeholders
from ..util import read_json, read_text

_JSON_TYPES = {
    str: "string",
    bool: "boolean",
    int: "number",
    float: "number",
    list: "array",
    dict: "object",
    type(None): "null",
}


def _info_markdown(path: str) -> dict:
    text = read_text(path)
    blocks = parse_markdown(text)
    headings: dict[str, int] = {}
    for block in blocks:
        if isinstance(block, Heading):
            key = str(block.level)
            headings[key] = headings.get(key, 0) + 1
    words = len(blocks_text(blocks).split())
    return {
        "file": path,
        "type": "markdown",
        "words": words,
        "headings": headings,
        "placeholders": find_placeholders(text),
    }


def _info_json(path: str) -> dict:
    data = read_json(path)
    if not isinstance(data, dict):
        raise ReportForgeError(
            f"info for JSON needs a top-level object: {path}"
        )
    keys = {
        key: _JSON_TYPES.get(type(value), type(value).__name__)
        for key, value in data.items()
    }
    return {"file": path, "type": "json", "keys": keys}


def run(input_path: str) -> None:
    """Print info about INPUT (.md or .json) as JSON on stdout."""
    ext = Path(input_path).suffix.lower()
    if ext in (".md", ".markdown"):
        result = _info_markdown(input_path)
    elif ext == ".json":
        result = _info_json(input_path)
    else:
        raise ReportForgeError(
            f"info supports .md and .json files, not '{ext or '(no extension)'}': "
            f"{input_path}"
        )
    print(json.dumps(result, indent=2))
