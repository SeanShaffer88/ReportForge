"""build: render a Markdown template plus a JSON data file to a document."""

from __future__ import annotations

from pathlib import Path

from ..errors import ReportForgeError
from ..markdown_model import parse_markdown
from ..render import render_to_file
from ..template import render_template
from ..util import ensure_not_in_place, read_json, read_text


def run(
    template_path: str,
    data_path: str,
    output_path: str,
    strict: bool = False,
    quiet: bool = False,
) -> None:
    """Render TEMPLATE with DATA and write the result to OUTPUT."""
    ensure_not_in_place([template_path, data_path], output_path)
    template_text = read_text(template_path)
    data = read_json(data_path)
    if not isinstance(data, dict):
        raise ReportForgeError(
            f"Data file must hold a JSON object at the top level: {data_path}"
        )
    rendered = render_template(template_text, data, strict=strict)
    if Path(output_path).suffix.lower() == ".md":
        Path(output_path).write_text(rendered, encoding="utf-8")
    else:
        render_to_file(parse_markdown(rendered), output_path)
    if not quiet:
        print(f"Wrote {output_path}")
