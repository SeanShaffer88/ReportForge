"""table: turn a CSV file into a table document (XLSX, DOCX, MD, or HTML)."""

from __future__ import annotations

import csv
import html
import io
from itertools import chain
from pathlib import Path

from ..errors import ReportForgeError
from ..markdown_model import Heading, TableBlock, plain_runs
from ..render_docx import render_docx
from ..util import ensure_not_in_place, read_text


def _read_csv(path: str) -> tuple[list[str], list[list[str]]]:
    text = read_text(path)
    reader = csv.reader(io.StringIO(text), strict=True)
    header = None
    body = []
    try:
        for row in reader:
            if not row:
                continue
            if header is None:
                header = row
                continue
            if len(row) > len(header):
                raise ReportForgeError(
                    f"CSV row ending at line {reader.line_num} has {len(row)} "
                    f"fields but the header has {len(header)}: {path}"
                )
            body.append(row + [""] * (len(header) - len(row)))
    except csv.Error as exc:
        raise ReportForgeError(f"Invalid CSV in {path} (line {reader.line_num}): {exc}") from None
    if header is None:
        raise ReportForgeError(f"CSV file is empty: {path}")
    return header, body


def _write_xlsx(
    header: list[str], body: list[list[str]], output_path: str, sheet: str | None
) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    worksheet = workbook.active
    if sheet:
        worksheet.title = sheet
    for row_index, row in enumerate(chain((header,), body), start=1):
        for col_index, value in enumerate(row, start=1):
            cell = worksheet.cell(row=row_index, column=col_index, value=value)
            cell.data_type = "s"  # CSV fields are text, not formulas or Excel error values.
            if row_index == 1:
                cell.font = Font(bold=True)
    for col_index in range(len(header)):
        values = [header[col_index]] + [row[col_index] for row in body]
        width = max(len(str(value)) for value in values) + 2
        letter = get_column_letter(col_index + 1)
        worksheet.column_dimensions[letter].width = min(max(width, 8), 60)
    workbook.save(output_path)


def _write_md(
    header: list[str], body: list[list[str]], output_path: str, title: str | None
) -> None:
    def esc(cell: str) -> str:
        return cell.replace("|", "\\|").replace("\n", " ")

    lines: list[str] = []
    if title:
        lines.append(f"# {title}")
        lines.append("")
    lines.append("| " + " | ".join(esc(c) for c in header) + " |")
    lines.append("| " + " | ".join("---" for _ in header) + " |")
    for row in body:
        lines.append("| " + " | ".join(esc(c) for c in row) + " |")
    Path(output_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_html(
    header: list[str], body: list[list[str]], output_path: str, title: str | None
) -> None:
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{html.escape(title or 'Table')}</title>",
        "<style>",
        "body { font-family: -apple-system, \"Segoe UI\", Roboto, Helvetica, Arial, sans-serif;"
        " max-width: 760px; margin: 2rem auto; padding: 0 1rem; color: #1a1a1a; }",
        "table { border-collapse: collapse; margin: 1rem 0; }",
        "th, td { border: 1px solid #ccc; padding: 0.35rem 0.6rem; text-align: left; }",
        "th { background: #f2f2f2; }",
        "</style>",
        "</head>",
        "<body>",
    ]
    if title:
        parts.append(f"<h1>{html.escape(title)}</h1>")
    head = "".join(f"<th>{html.escape(c)}</th>" for c in header)
    parts.append(f"<table><thead><tr>{head}</tr></thead><tbody>")
    for row in body:
        cells = "".join(f"<td>{html.escape(c)}</td>" for c in row)
        parts.append(f"<tr>{cells}</tr>")
    parts.append("</tbody></table>")
    parts.append("</body>")
    parts.append("</html>")
    Path(output_path).write_text("\n".join(parts) + "\n", encoding="utf-8")


def _write_docx(
    header: list[str], body: list[list[str]], output_path: str, title: str | None
) -> None:
    blocks = []
    if title:
        blocks.append(Heading(level=1, runs=plain_runs(title)))
    blocks.append(
        TableBlock(
            header=[plain_runs(cell) for cell in header],
            rows=[[plain_runs(cell) for cell in row] for row in body],
        )
    )
    render_docx(blocks, output_path)


def run(
    csv_path: str,
    output_path: str,
    title: str | None = None,
    sheet: str | None = None,
    quiet: bool = False,
) -> None:
    """Turn the CSV at csv_path into a table document at output_path."""
    ensure_not_in_place([csv_path], output_path)
    header, body = _read_csv(csv_path)
    ext = Path(output_path).suffix.lower()
    if ext == ".xlsx":
        _write_xlsx(header, body, output_path, sheet)
    elif ext == ".md":
        _write_md(header, body, output_path, title)
    elif ext == ".html":
        _write_html(header, body, output_path, title)
    elif ext == ".docx":
        _write_docx(header, body, output_path, title)
    else:
        raise ReportForgeError(
            f"Unsupported output format '{ext or '(no extension)'}' for {output_path}. "
            "Use one of: .xlsx, .docx, .md, .html."
        )
    if not quiet:
        print(f"Wrote {output_path}")
