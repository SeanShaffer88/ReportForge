# Changelog

## [Unreleased]

## [1.0.1] - 2026-12-18

### Added
-

### Changed
-

### Deprecated
-

### Removed
-

### Fixed
- Stop instead of dropping fields from a CSV row.
- Show a plain error when the output cannot be written.

### Security
- Refuse output paths that refer to the same file as an input.
- Keep CSV values as literal text in Excel workbooks.

## [1.0.0] - 2026-12-17

### Added
- `build` command: render a Markdown template with `{{key}}` placeholders from a JSON data file to MD, HTML, DOCX, or PDF; lists render as bullet lists when a placeholder sits alone on its line, missing keys are a plain error, and `--strict` also fails on unused data keys.
- `table` command: turn a CSV into a table document — XLSX (bold header row, content-fitted column widths, `--sheet`), DOCX (real Word table with a repeating header row), MD, or HTML, with an optional `--title`.
- `merge` command: join Markdown files in order with a page break between them (a real page break in DOCX and PDF, a horizontal rule in HTML and MD).
- `convert` command: convert one Markdown file to HTML, DOCX, PDF, or a normalized Markdown copy.
- `info` command: print word count, heading counts by level, and the placeholder list for a Markdown file, or top-level keys and value types for a JSON file, as JSON.
- One shared Markdown parser producing a block model (headings, paragraphs, bold/italic/inline code, bullet and numbered lists, GitHub-style tables, horizontal rules, blockquotes), with one renderer per output format walking the same model.
- Self-contained HTML output with inline CSS; real Heading 1-3 styles, lists, and tables in DOCX; reportlab Platypus output with styled tables in PDF; per-format escaping of data values (no raw HTML injection from JSON values).
- Global `--quiet` flag; plain error messages on stderr with non-zero exit codes; output is always a separate path, never an in-place edit.

### Changed
-

### Deprecated
-

### Removed
-

### Fixed
-

### Security
-
