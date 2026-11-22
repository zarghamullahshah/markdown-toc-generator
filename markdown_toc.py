"""Generate and maintain a table of contents for Markdown files.

Core rules:
- Only ATX headings (``#`` ... ``######``) are collected.
- Headings inside fenced code blocks are ignored.
- Anchors follow GitHub's slug rules, with ``-1``, ``-2`` suffixes for
  duplicate headings.
- The TOC lives between ``<!-- TOC -->`` and ``<!-- /TOC -->`` markers.
  If the markers are absent, a TOC block is inserted after the first
  level-1 heading (or at the top of the file when there is none).
"""

from __future__ import annotations

import re
import unicodedata

TOC_START = "<!-- TOC -->"
TOC_END = "<!-- /TOC -->"

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")


def slugify(title: str) -> str:
    """Turn a heading into a GitHub-style anchor slug.

    Lowercases, strips accents, drops punctuation (keeping hyphens and
    underscores), turns spaces into hyphens, and collapses repeats.
    """
    text = unicodedata.normalize("NFKD", title)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"\s+", "-", text.strip())
    return re.sub(r"-+", "-", text).strip("-")


def parse_headings(text: str) -> list[dict]:
    """Return ``{"level": int, "title": str, "anchor": str}`` per heading.

    Duplicate titles get GitHub-style ``-1``/``-2`` anchor suffixes.
    Headings inside fenced code blocks are skipped.
    """
    headings: list[dict] = []
    seen: dict[str, int] = {}
    in_fence = False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = _HEADING_RE.match(line)
        if not match:
            continue
        level = len(match.group(1))
        title = match.group(2).strip()
        if not title:
            continue
        base = slugify(title)
        count = seen.get(base, 0)
        seen[base] = count + 1
        anchor = base if count == 0 else f"{base}-{count}"
        headings.append({"level": level, "title": title, "anchor": anchor})
    return headings


def build_toc(text: str, min_depth: int = 2, max_depth: int = 3) -> str:
    """Build the TOC lines for *text* (without the marker comments)."""
    if min_depth < 1 or max_depth < min_depth or max_depth > 6:
        raise ValueError("depths must satisfy 1 <= min_depth <= max_depth <= 6")
    lines = []
    for heading in parse_headings(text):
        if not min_depth <= heading["level"] <= max_depth:
            continue
        indent = "  " * (heading["level"] - min_depth)
        lines.append(f'{indent}- [{heading["title"]}](#{heading["anchor"]})')
    return "\n".join(lines)


def update_toc(text: str, min_depth: int = 2, max_depth: int = 3) -> str:
    """Return *text* with a fresh TOC block inserted or replaced."""
    toc = build_toc(text, min_depth=min_depth, max_depth=max_depth)
    block = f"{TOC_START}\n{toc}\n{TOC_END}" if toc else f"{TOC_START}\n{TOC_END}"
    if TOC_START in text and TOC_END in text:
        start = text.index(TOC_START)
        end = text.index(TOC_END) + len(TOC_END)
        return text[:start] + block + text[end:]
    lines = text.splitlines()
    insert_at = 0
    for i, line in enumerate(lines):
        if line.startswith("# "):
            insert_at = i + 1
            break
    else:
        insert_at = 0
    before = lines[:insert_at]
    after = lines[insert_at:]
    while after and after[0] == "":
        after.pop(0)
    result = "\n".join(before) if before else ""
    if result:
        result += "\n\n"
    result += block
    if after:
        result += "\n\n" + "\n".join(after)
    if text.endswith("\n"):
        result += "\n"
    return result
