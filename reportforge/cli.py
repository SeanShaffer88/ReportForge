"""ReportForge command-line interface."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .errors import ReportForgeError
from .ops import build, convert, info, merge, table


def _make_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--quiet", action="store_true", help="Do not print the 'Wrote ...' line."
    )

    parser = argparse.ArgumentParser(
        prog="reportforge",
        description=(
            "ReportForge: a small, fast, CLI-first document and report "
            "generation engine. Turn Markdown templates, JSON data, and "
            "CSV tables into finished MD, HTML, DOCX, PDF, and XLSX files."
        )
    )
    parser.add_argument("--version", action="version", version=f"ReportForge {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_build = subparsers.add_parser(
        "build",
        parents=[common],
        help="Render a Markdown template with JSON data.",
    )
    p_build.add_argument("template", help="Markdown template with {{key}} placeholders.")
    p_build.add_argument("data", help="JSON data file (top-level object).")
    p_build.add_argument("output", help="Output file (.md, .html, .docx, or .pdf).")
    p_build.add_argument(
        "--strict",
        action="store_true",
        help="Also fail when the data file has keys the template never uses.",
    )

    p_table = subparsers.add_parser(
        "table",
        parents=[common],
        help="Turn a CSV file into a table document.",
    )
    p_table.add_argument("data", help="CSV file; the first row is the header.")
    p_table.add_argument("output", help="Output file (.xlsx, .docx, .md, or .html).")
    p_table.add_argument("--title", help="Title for the document (docx, html, md).")
    p_table.add_argument("--sheet", help="Worksheet name (xlsx only).")

    p_merge = subparsers.add_parser(
        "merge",
        parents=[common],
        help="Join Markdown files with a page break between them.",
    )
    p_merge.add_argument(
        "inputs", nargs="+", help="Markdown input files, in order (at least two)."
    )
    p_merge.add_argument("output", help="Output file (.md, .html, .docx, or .pdf).")

    p_convert = subparsers.add_parser(
        "convert",
        parents=[common],
        help="Convert one Markdown file to HTML, DOCX, PDF, or normalized MD.",
    )
    p_convert.add_argument("input", help="Markdown input file.")
    p_convert.add_argument("output", help="Output file (.md, .html, .docx, or .pdf).")

    p_info = subparsers.add_parser(
        "info", help="Print facts about a .md or .json file as JSON."
    )
    p_info.add_argument("input", help="Markdown or JSON file.")

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point. Returns a process exit code."""
    parser = _make_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            build.run(
                args.template,
                args.data,
                args.output,
                strict=args.strict,
                quiet=args.quiet,
            )
        elif args.command == "table":
            table.run(
                args.data,
                args.output,
                title=args.title,
                sheet=args.sheet,
                quiet=args.quiet,
            )
        elif args.command == "merge":
            merge.run(args.inputs, args.output, quiet=args.quiet)
        elif args.command == "convert":
            convert.run(args.input, args.output, quiet=args.quiet)
        elif args.command == "info":
            info.run(args.input)
    except (ReportForgeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
