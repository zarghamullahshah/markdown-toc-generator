# Markdown TOC Generator (Python)

A small, dependency-free tool that generates and maintains a table of
contents for Markdown files. It collects ATX headings, builds GitHub-style
anchor links, and keeps the TOC fresh between `<!-- TOC -->` markers.

## What it does

- Collects `#`–`######` headings (ignores headings inside fenced code blocks)
- Builds GitHub-style slugs, with `-1`, `-2` suffixes for duplicate headings
- Inserts a TOC after the first `#` heading (or at the top), and replaces
  the old block on re-runs — running it twice changes nothing the second time
- Configurable heading depth (`--min-depth` / `--max-depth`, defaults 2–3)

## How to run

```bash
python toc.py notes.md            # print notes.md with a fresh TOC
python toc.py notes.md -i         # update notes.md in place
python toc.py notes.md --max-depth 4
```

## How to test

```bash
python -m unittest discover -s tests -v
```

The suite covers slug rules, heading parsing (closing hashes, code fences,
duplicates, invalid headings), TOC depth filtering, insert/replace/idempotence
of the TOC block, and the CLI end to end (stdout mode, in-place mode, missing
file, depth flag).
