"""Command-line interface for markdown-toc-generator.

Usage:
    python toc.py notes.md            print notes.md with a fresh TOC
    python toc.py notes.md -i         update notes.md in place
    python toc.py notes.md --max-depth 4
    python toc.py notes.md --check   # exit 0 when the TOC is fresh, 1 when stale
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from markdown_toc import update_toc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate or refresh a table of contents in a Markdown file."
    )
    parser.add_argument("file", type=Path, help="Markdown file to process")
    parser.add_argument(
        "-i", "--in-place", action="store_true",
        help="write the updated file back instead of printing it",
    )
    parser.add_argument(
        "--min-depth", type=int, default=2,
        help="shallowest heading level to include (default: 2)",
    )
    parser.add_argument(
        "--max-depth", type=int, default=3,
        help="deepest heading level to include (default: 3)",
    )
    parser.add_argument(
        "--check", action="store_true",
        help="do not write anything; exit 0 when the TOC is already fresh, 1 when it would change",
    )
    args = parser.parse_args(argv)

    if args.check and args.in_place:
        print("error: --check and -i cannot be used together", file=sys.stderr)
        return 2

    if not args.file.is_file():
        print(f"error: no such file: {args.file}", file=sys.stderr)
        return 2
    try:
        updated = update_toc(
            args.file.read_text(encoding="utf-8"),
            min_depth=args.min_depth,
            max_depth=args.max_depth,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.check:
        original = args.file.read_text(encoding="utf-8")
        if updated == original:
            print("TOC is up to date.")
            return 0
        print("TOC is out of date: run with -i to refresh it.", file=sys.stderr)
        return 1

    if args.in_place:
        args.file.write_text(updated, encoding="utf-8")
    else:
        sys.stdout.write(updated)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
