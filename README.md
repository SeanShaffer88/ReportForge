# ReportForge

A small, fast, CLI-first document and report generation engine. It is a
purpose-built slice of what people use LibreOffice for: turning templates
and data into finished documents.

ReportForge takes Markdown templates plus JSON data, and CSV files, and
produces finished documents: Markdown, HTML, DOCX, PDF, and XLSX. No GUI,
no office suite, no macros — just files in, documents out, all scriptable.

## Install

```sh
pip install .
```

For development (adds pytest):

```sh
pip install -e ".[dev]"
```

Runtime dependencies: `python-docx`, `openpyxl`, and `reportlab`. The
Markdown parser is hand-rolled; there is no Markdown library dependency.

Run it as `reportforge ...` or `python -m reportforge ...`.

## Commands

Every command writes to a separate output path and never edits a file in
place. Add `--quiet` to silence the `Wrote ...` line. Errors are plain
messages on stderr with a non-zero exit code.

### build — template + data → document

```sh
reportforge build report-template.md data.json report.docx
reportforge build report-template.md data.json report.pdf --strict
```

The output format comes from the output extension: `.md`, `.html`,
`.docx`, or `.pdf`.

The template is Markdown with `{{key}}` placeholders. The data file is a
JSON object. Values may be strings, numbers, booleans, or lists:

- A placeholder inside a line is replaced with the value. A list joins
  with `, `.
- A placeholder alone on its line whose value is a list renders as a
  bullet list.
- A missing key is an error that names the key.
- `--strict` also errors when the data file has keys the template never
  uses.

Worked example — `report-template.md`:

```markdown
# Weekly report for {{team}}

Week of {{date}}. {{count}} items shipped.

## Highlights

{{highlights}}

> Status: {{status}}
```

`data.json`:

```json
{
  "team": "Platform",
  "date": "2026-12-17",
  "count": 12,
  "highlights": ["New release cut", "Docs refreshed", "No outages"],
  "status": "On track"
}
```

`reportforge build report-template.md data.json report.md` produces:

```markdown
# Weekly report for Platform

Week of 2026-12-17. 12 items shipped.

## Highlights

- New release cut
- Docs refreshed
- No outages

> Status: On track
```

Data values are escaped correctly for each output format: a value like
`<b>` stays literal text in HTML output instead of becoming markup.

### table — CSV → table document

```sh
reportforge table people.csv people.xlsx --sheet People
reportforge table people.csv people.docx --title "Team"
reportforge table people.csv people.md
reportforge table people.csv people.html --title "Team"
```

The first CSV row is the header. Short rows use blank cells. Rows with
more fields than the header stop the command instead of losing data.
XLSX cells keep CSV text as written, without calculating formulas.

Output formats:

- `.xlsx` — a workbook with a bold header row and column widths fitted
  to the content. `--sheet NAME` names the worksheet.
- `.docx` — a real Word table with a repeating bold header row.
- `.md` — a GitHub-style Markdown table.
- `.html` — a simple styled table in a self-contained page.

`--title TEXT` adds a title for the docx, html, and md outputs.

### merge — join Markdown files

```sh
reportforge merge intro.md body.md appendix.md book.docx
reportforge merge part1.md part2.md combined.html
```

Files join in the order given, with a page break between them: a real
page break in DOCX and PDF, a horizontal rule in HTML and Markdown.

### convert — one Markdown file → another format

```sh
reportforge convert notes.md notes.html
reportforge convert notes.md notes.pdf
reportforge convert notes.md notes-clean.md   # normalized Markdown copy
```

### info — facts about a file, as JSON

```sh
reportforge info report-template.md
reportforge info data.json
```

For a Markdown file, `info` prints the word count, heading counts by
level, and the list of `{{placeholder}}` keys. For a JSON file, it prints
the top-level keys and their value types.

## Supported Markdown subset

One shared parser turns Markdown into a block model; one renderer per
output format walks the same model, so every format agrees on structure.

- Headings (`#`, `##`, `###`)
- Paragraphs
- Bold (`**text**`), italic (`*text*`), and inline code (`` `code` ``)
- Bullet lists and numbered lists
- GitHub-style tables
- Horizontal rules
- Blockquotes

HTML output is one self-contained file with inline CSS. DOCX output uses
real Heading 1–3 styles, real lists, and real tables. PDF output uses
reportlab Platypus with matching styles and styled tables.

## Known limits

- Only the Markdown subset above. No links, images, footnotes, nested
  lists, or code blocks in v1.
- No images in any output in v1.
- PDF styling is basic: one clean default look, no themes or page
  templates.
- Template values are scalars or flat lists; nested JSON objects are
  rejected with a plain error.
- Table cells are plain text; inline Markdown inside CSV cells is not
  parsed.

## Design rules

- Small: one job, a handful of subcommands, three runtime dependencies.
- Fast: local file work only, no startup cost beyond the render itself.
- Scriptable: stable CLI, JSON where machines read it, plain errors.
- Non-destructive: output is always a separate path; inputs are never
  modified.
