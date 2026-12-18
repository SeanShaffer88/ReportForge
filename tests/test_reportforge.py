"""Tests for ReportForge. All fixtures are synthesized in tmp_path."""

import json

import pytest

from reportforge.cli import main

TEMPLATE = """# Report for {{name}}

Prepared on {{date}}. Total: {{total}}.

## Highlights

{{highlights}}

> Status: {{status}}

- First **point**
- Second *point* with `code`

| Item | Count |
| --- | --- |
| Pens | 3 |
"""

DATA = {
    "name": "Ada",
    "date": "2026-12-17",
    "total": 42,
    "highlights": ["Fast", "Small", "Scriptable"],
    "status": "On track",
}

CSV_TEXT = "Name,Role,Score\nAda,Dev,10\nBob,Ops,7\n"


def write(path, text):
    path.write_text(text, encoding="utf-8")
    return str(path)


@pytest.fixture()
def template_file(tmp_path):
    return write(tmp_path / "template.md", TEMPLATE)


@pytest.fixture()
def data_file(tmp_path):
    return write(tmp_path / "data.json", json.dumps(DATA))


@pytest.fixture()
def csv_file(tmp_path):
    return write(tmp_path / "data.csv", CSV_TEXT)


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------


def test_build_md(template_file, data_file, tmp_path):
    out = tmp_path / "out.md"
    assert main(["build", template_file, data_file, str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "# Report for Ada" in text
    assert "Total: 42." in text
    assert "- Fast\n- Small\n- Scriptable" in text
    assert "> Status: On track" in text
    assert "{{" not in text


def test_build_html_escapes_values(tmp_path):
    template = write(tmp_path / "t.md", "# Hi {{name}}\n\nValue: {{payload}}\n")
    data = write(
        tmp_path / "d.json",
        json.dumps({"name": "Ada", "payload": "<script>alert(1)</script>"}),
    )
    out = tmp_path / "out.html"
    assert main(["build", template, data, str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "<h1>Hi Ada</h1>" in text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in text
    assert "<script>alert(1)</script>" not in text
    assert "<style>" in text


def test_build_docx(template_file, data_file, tmp_path):
    from docx import Document

    out = tmp_path / "out.docx"
    assert main(["build", template_file, data_file, str(out)]) == 0
    doc = Document(str(out))
    texts = [p.text for p in doc.paragraphs]
    assert any("Report for Ada" in t for t in texts)
    heading_styles = [p.style.name for p in doc.paragraphs]
    assert "Heading 1" in heading_styles
    assert "Heading 2" in heading_styles
    assert doc.tables, "expected a table in the docx output"
    assert doc.tables[0].rows[0].cells[0].text == "Item"
    assert doc.tables[0].rows[1].cells[0].text == "Pens"


def test_build_pdf(template_file, data_file, tmp_path):
    out = tmp_path / "out.pdf"
    assert main(["build", template_file, data_file, str(out)]) == 0
    blob = out.read_bytes()
    assert blob.startswith(b"%PDF")
    assert len(blob) > 500


def test_build_missing_key(tmp_path, capsys):
    template = write(tmp_path / "t.md", "# Hi {{name}}\n\nMissing: {{nope}}\n")
    data = write(tmp_path / "d.json", json.dumps({"name": "Ada"}))
    out = tmp_path / "out.md"
    assert main(["build", template, data, str(out)]) == 1
    err = capsys.readouterr().err
    assert "nope" in err
    assert not out.exists()


def test_build_strict_unused_key(tmp_path, capsys):
    template = write(tmp_path / "t.md", "# Hi {{name}}\n")
    data = write(tmp_path / "d.json", json.dumps({"name": "Ada", "extra": 1}))
    out = tmp_path / "out.md"
    # Non-strict: extra key is fine.
    assert main(["build", template, data, str(out)]) == 0
    # Strict: extra key is an error.
    assert main(["build", template, data, str(out), "--strict"]) == 1
    assert "extra" in capsys.readouterr().err


def test_build_list_inline_joins(tmp_path):
    template = write(tmp_path / "t.md", "Tags: {{tags}}\n")
    data = write(tmp_path / "d.json", json.dumps({"tags": ["a", "b", "c"]}))
    out = tmp_path / "out.md"
    assert main(["build", template, data, str(out)]) == 0
    assert "Tags: a, b, c" in out.read_text(encoding="utf-8")


def test_build_refuses_in_place(template_file, data_file, capsys):
    assert main(["build", template_file, data_file, template_file]) == 1
    assert "in place" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# table
# ---------------------------------------------------------------------------


def test_table_xlsx(csv_file, tmp_path):
    from openpyxl import load_workbook

    out = tmp_path / "out.xlsx"
    assert main(["table", csv_file, str(out), "--sheet", "People"]) == 0
    workbook = load_workbook(str(out))
    sheet = workbook["People"]
    assert sheet["A1"].value == "Name"
    assert sheet["A1"].font.bold is True
    assert sheet["B2"].value == "Dev"
    assert sheet["C3"].value == "7"
    assert sheet.column_dimensions["A"].width >= 6


def test_table_md(csv_file, tmp_path):
    out = tmp_path / "out.md"
    assert main(["table", csv_file, str(out), "--title", "Team"]) == 0
    text = out.read_text(encoding="utf-8")
    assert text.startswith("# Team")
    assert "| Name | Role | Score |" in text
    assert "| --- | --- | --- |" in text
    assert "| Ada | Dev | 10 |" in text


def test_table_html(csv_file, tmp_path):
    out = tmp_path / "out.html"
    assert main(["table", csv_file, str(out), "--title", "Team"]) == 0
    text = out.read_text(encoding="utf-8")
    assert "<h1>Team</h1>" in text
    assert "<th>Name</th>" in text
    assert "<td>Ada</td>" in text


def test_table_docx(csv_file, tmp_path):
    from docx import Document

    out = tmp_path / "out.docx"
    assert main(["table", csv_file, str(out), "--title", "Team"]) == 0
    doc = Document(str(out))
    assert any(p.text == "Team" for p in doc.paragraphs)
    assert doc.tables[0].rows[0].cells[1].text == "Role"
    assert doc.tables[0].rows[2].cells[0].text == "Bob"


# ---------------------------------------------------------------------------
# merge
# ---------------------------------------------------------------------------


def test_merge_md_order_and_separator(tmp_path):
    first = write(tmp_path / "a.md", "# Alpha\n\nFirst body.\n")
    second = write(tmp_path / "b.md", "# Beta\n\nSecond body.\n")
    out = tmp_path / "merged.md"
    assert main(["merge", first, second, str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert text.index("Alpha") < text.index("Beta")
    assert "\n---\n" in text


def test_merge_html_order(tmp_path):
    first = write(tmp_path / "a.md", "# Alpha\n")
    second = write(tmp_path / "b.md", "# Beta\n")
    out = tmp_path / "merged.html"
    assert main(["merge", first, second, str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert text.index("Alpha") < text.index("Beta")
    assert 'class="page-break"' in text


def test_merge_docx_has_page_break(tmp_path):
    from docx import Document

    first = write(tmp_path / "a.md", "# Alpha\n")
    second = write(tmp_path / "b.md", "# Beta\n")
    out = tmp_path / "merged.docx"
    assert main(["merge", first, second, str(out)]) == 0
    doc = Document(str(out))
    xml = doc.element.xml
    assert "w:br" in xml and 'w:type="page"' in xml


def test_merge_needs_two_inputs(tmp_path, capsys):
    only = write(tmp_path / "a.md", "# Alpha\n")
    out = tmp_path / "merged.md"
    assert main(["merge", only, str(out)]) == 1
    assert "at least two" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# convert
# ---------------------------------------------------------------------------


def test_convert_html(tmp_path):
    source = write(
        tmp_path / "in.md",
        "# Title\n\nSome **bold** and *italic* and `code`.\n\n- one\n- two\n",
    )
    out = tmp_path / "out.html"
    assert main(["convert", source, str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "<h1>Title</h1>" in text
    assert "<strong>bold</strong>" in text
    assert "<em>italic</em>" in text
    assert "<code>code</code>" in text
    assert "<li>one</li>" in text


def test_convert_md_normalized(tmp_path):
    source = write(tmp_path / "in.md", "# Title\n\n\n\nHello   \nworld.\n")
    out = tmp_path / "out.md"
    assert main(["convert", source, str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert text == "# Title\n\nHello world.\n"


def test_convert_pdf_and_docx(tmp_path):
    source = write(tmp_path / "in.md", "# Title\n\nBody text.\n")
    pdf = tmp_path / "out.pdf"
    assert main(["convert", source, str(pdf)]) == 0
    assert pdf.read_bytes().startswith(b"%PDF")
    docx_out = tmp_path / "out.docx"
    assert main(["convert", source, str(docx_out)]) == 0
    assert docx_out.stat().st_size > 0


def test_convert_bad_extension(tmp_path, capsys):
    source = write(tmp_path / "in.md", "# Title\n")
    out = tmp_path / "out.xyz"
    assert main(["convert", source, str(out)]) == 1
    assert "Unsupported output format" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# info
# ---------------------------------------------------------------------------


def test_info_markdown(tmp_path, capsys):
    source = write(
        tmp_path / "in.md",
        "# Title\n\n## Section\n\nHello world from {{name}} and {{other}}.\n",
    )
    assert main(["info", source]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["type"] == "markdown"
    assert result["headings"] == {"1": 1, "2": 1}
    assert result["placeholders"] == ["name", "other"]
    # Title, Section, Hello, world, from, {{name}}, and, {{other}}.
    assert result["words"] == 8


def test_info_json(tmp_path, capsys):
    source = write(
        tmp_path / "in.json",
        json.dumps({"name": "Ada", "total": 42, "tags": ["a"], "ok": True}),
    )
    assert main(["info", source]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["type"] == "json"
    assert result["keys"] == {
        "name": "string",
        "total": "number",
        "tags": "array",
        "ok": "boolean",
    }


def test_info_bad_extension(tmp_path, capsys):
    source = write(tmp_path / "in.txt", "hello")
    assert main(["info", source]) == 1
    assert "info supports" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# misc
# ---------------------------------------------------------------------------


def test_missing_input_file(tmp_path, capsys):
    out = tmp_path / "out.md"
    assert main(["convert", str(tmp_path / "nope.md"), str(out)]) == 1
    assert "Input not found" in capsys.readouterr().err


def test_python_module_entry(tmp_path):
    import subprocess
    import sys

    source = write(tmp_path / "in.md", "# Title\n")
    out = tmp_path / "out.html"
    proc = subprocess.run(
        [sys.executable, "-m", "reportforge", "convert", source, str(out)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert "<h1>Title</h1>" in out.read_text(encoding="utf-8")

def test_build_blocks_file_alias(template_file, data_file, tmp_path, capsys):
    import os
    from pathlib import Path

    source = Path(template_file)
    before = source.read_bytes()
    alias = tmp_path / "alias.md"
    try:
        os.link(source, alias)
    except OSError as exc:
        pytest.skip(f"Hard links not supported: {exc}")

    assert main(["build", template_file, data_file, str(alias)]) == 1
    assert "in place" in capsys.readouterr().err
    assert source.read_bytes() == alias.read_bytes() == before


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("name,count\nDesk,3,extra\n", "3 fields but the header has 2"),
        ('name,count\n"Desk,3\n', "Invalid CSV"),
    ],
)
def test_table_rejects_invalid_csv_without_touching_existing_output(
    body, message, tmp_path, capsys
):
    source = tmp_path / "sample.csv"
    source.write_text(body, encoding="utf-8")
    output = tmp_path / "existing.md"
    output.write_bytes(b"keep me")
    assert main(["table", str(source), str(output)]) == 1
    assert message in capsys.readouterr().err
    assert output.read_bytes() == b"keep me"


def test_table_preserves_literal_xlsx_cells_and_pads_short_rows(tmp_path):
    from openpyxl import load_workbook

    source = tmp_path / "sample.csv"
    source.write_text("=Example,Code,Empty\n=Example,001\n#N/A,002\n", encoding="utf-8")
    output = tmp_path / "literal.xlsx"
    assert main(["table", str(source), str(output)]) == 0
    workbook = load_workbook(output)
    try:
        sheet = workbook.active
        for name, value in {"A1": "=Example", "A2": "=Example", "A3": "#N/A",
                            "B2": "001", "B3": "002"}.items():
            assert sheet[name].value == value
            assert sheet[name].data_type == "s"
        assert sheet["C2"].value is None
    finally:
        workbook.close()


def test_write_error_is_plain_cli_error(tmp_path, capsys):
    source = tmp_path / "hello.md"
    source.write_text("# Hello", encoding="utf-8")
    output = tmp_path / "missing-folder" / "report.html"
    assert main(["convert", str(source), str(output)]) == 1
    assert capsys.readouterr().err.startswith("error:")
    assert not output.exists()
