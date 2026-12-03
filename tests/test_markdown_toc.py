"""Tests for markdown-toc-generator. Run with: python -m unittest discover -s tests -v"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from markdown_toc import build_toc, parse_headings, slugify, update_toc


class TestSlugify(unittest.TestCase):
    def test_plain_words(self):
        self.assertEqual(slugify("Getting Started"), "getting-started")

    def test_punctuation_dropped(self):
        self.assertEqual(slugify("Hello, World! (2026)"), "hello-world-2026")

    def test_keeps_hyphens_and_underscores(self):
        self.assertEqual(slugify("well-known_name"), "well-known_name")

    def test_accents_stripped(self):
        self.assertEqual(slugify("Café au lait"), "cafe-au-lait")

    def test_collapses_repeated_separators(self):
        self.assertEqual(slugify("a  --  b"), "a-b")


class TestParseHeadings(unittest.TestCase):
    def test_levels_and_titles(self):
        text = "# Title\n\n## Setup\n\n### Details\n"
        headings = parse_headings(text)
        self.assertEqual(
            [(h["level"], h["title"]) for h in headings],
            [(1, "Title"), (2, "Setup"), (3, "Details")],
        )

    def test_closing_hashes_stripped(self):
        headings = parse_headings("## Setup ##\n")
        self.assertEqual(headings[0]["title"], "Setup")

    def test_duplicate_titles_get_numbered_anchors(self):
        headings = parse_headings("## FAQ\n## FAQ\n## FAQ\n")
        self.assertEqual(
            [h["anchor"] for h in headings], ["faq", "faq-1", "faq-2"]
        )

    def test_headings_in_code_fences_ignored(self):
        text = "## Real\n\n```\n## Not a heading\n```\n\n## Also real\n"
        titles = [h["title"] for h in parse_headings(text)]
        self.assertEqual(titles, ["Real", "Also real"])

    def test_tilde_fences_ignored(self):
        text = "~~~\n# Hidden\n~~~\n# Visible\n"
        self.assertEqual([h["title"] for h in parse_headings(text)], ["Visible"])

    def test_non_headings_ignored(self):
        text = "Just text\n#NoSpace\n####### too deep\n"
        self.assertEqual(parse_headings(text), [])

    def test_empty_heading_ignored(self):
        self.assertEqual(parse_headings("##   \n## Real\n"), [
            {"level": 2, "title": "Real", "anchor": "real"},
        ])


class TestBuildToc(unittest.TestCase):
    def test_default_depths(self):
        text = "# Title\n## A\n### B\n#### C\n"
        self.assertEqual(
            build_toc(text), "- [A](#a)\n  - [B](#b)"
        )

    def test_custom_depths(self):
        text = "# T\n## A\n### B\n#### C\n"
        self.assertEqual(
            build_toc(text, min_depth=1, max_depth=4),
            "- [T](#t)\n  - [A](#a)\n    - [B](#b)\n      - [C](#c)",
        )

    def test_max_depth_filtering(self):
        text = "# T\n## A\n### B\n#### C\n"
        self.assertEqual(
            build_toc(text, max_depth=2), "- [A](#a)"
        )

    def test_min_depth_filtering(self):
        text = "# T\n## A\n### B\n#### C\n"
        self.assertEqual(
            build_toc(text, min_depth=3, max_depth=6),
            "- [B](#b)\n  - [C](#c)",
        )

    def test_both_depths_combined(self):
        text = "# T\n## A\n### B\n#### C\n"
        self.assertEqual(
            build_toc(text, min_depth=2, max_depth=2), "- [A](#a)"
        )
        self.assertEqual(
            build_toc(text, min_depth=3, max_depth=3), "- [B](#b)"
        )

    def test_empty_when_no_matching_headings(self):
        self.assertEqual(build_toc("# Only a title\n"), "")

    def test_invalid_depths_rejected(self):
        with self.assertRaises(ValueError):
            build_toc("# T\n", min_depth=3, max_depth=2)
        with self.assertRaises(ValueError):
            build_toc("# T\n", min_depth=0)
        with self.assertRaises(ValueError):
            build_toc("# T\n", max_depth=7)


class TestUpdateToc(unittest.TestCase):
    def test_insert_after_h1(self):
        text = "# Guide\n\n## Setup\n\nBody.\n"
        updated = update_toc(text)
        self.assertTrue(updated.startswith("# Guide\n\n<!-- TOC -->\n- [Setup](#setup)\n<!-- /TOC -->\n\n## Setup\n\nBody.\n"))

    def test_insert_at_top_without_h1(self):
        text = "## Setup\n\nBody.\n"
        self.assertTrue(update_toc(text).startswith("<!-- TOC -->\n- [Setup](#setup)\n<!-- /TOC -->\n\n## Setup"))

    def test_replaces_existing_block(self):
        text = "# Guide\n\n<!-- TOC -->\n- [Old](#old)\n<!-- /TOC -->\n\n## New\n"
        updated = update_toc(text)
        self.assertNotIn("Old", updated)
        self.assertIn("- [New](#new)", updated)
        self.assertEqual(updated.count("<!-- TOC -->"), 1)

    def test_idempotent(self):
        text = "# Guide\n\n## Setup\n\n### Detail\n"
        once = update_toc(text)
        self.assertEqual(update_toc(once), once)

    def test_no_headings_still_adds_empty_block(self):
        text = "Just prose, no headings.\n"
        updated = update_toc(text)
        self.assertIn("<!-- TOC -->\n<!-- /TOC -->", updated)


class TestCli(unittest.TestCase):
    def run_cli(self, content: str, *extra: str):
        """Run the CLI on *content*; return (process, file content after)."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.md"
            path.write_text(content, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "toc.py", str(path), *extra],
                cwd=Path(__file__).resolve().parent.parent,
                capture_output=True, text=True,
            )
            return proc, path.read_text(encoding="utf-8")

    def test_stdout_mode(self):
        proc, _ = self.run_cli("# Guide\n\n## Setup\n")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("- [Setup](#setup)", proc.stdout)

    def test_in_place_mode(self):
        proc, after = self.run_cli("# Guide\n\n## Setup\n", "-i")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("- [Setup](#setup)", after)

    def test_missing_file_exits_nonzero(self):
        proc = subprocess.run(
            [sys.executable, "toc.py", "no-such-file.md"],
            cwd=Path(__file__).resolve().parent.parent,
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("no such file", proc.stderr)

    def test_max_depth_flag(self):
        proc, _ = self.run_cli("# T\n## A\n### B\n#### C\n", "--max-depth", "4")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("- [C](#c)", proc.stdout)

    def test_min_depth_flag(self):
        proc, _ = self.run_cli("# T\n## A\n### B\n", "--min-depth", "1")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("- [T](#t)", proc.stdout)
        proc, _ = self.run_cli("# T\n## A\n### B\n", "--min-depth", "3")
        self.assertEqual(proc.returncode, 0)
        self.assertNotIn("[A](#a)", proc.stdout)
        self.assertIn("- [B](#b)", proc.stdout)

    def test_both_depth_flags_combined(self):
        proc, _ = self.run_cli(
            "# T\n## A\n### B\n#### C\n", "--min-depth", "2", "--max-depth", "2"
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("- [A](#a)", proc.stdout)
        self.assertNotIn("[B](#b)", proc.stdout)
        self.assertNotIn("[C](#c)", proc.stdout)

    def test_out_of_range_depth_rejected(self):
        for extra in (
            ("--max-depth", "7"),
            ("--max-depth", "0"),
            ("--min-depth", "0"),
            ("--min-depth", "4", "--max-depth", "2"),
        ):
            proc, _ = self.run_cli("# T\n## A\n", *extra)
            self.assertEqual(proc.returncode, 2, extra)
            self.assertIn("error:", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()

    def test_check_fresh_file_exits_zero(self):
        proc, after = self.run_cli(
            "# T\n\n<!-- TOC -->\n- [A](#a)\n<!-- /TOC -->\n\n## A\n", "--check"
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("up to date", proc.stdout)
        self.assertIn("- [A](#a)", after)

    def test_check_stale_file_exits_one_and_writes_nothing(self):
        content = "# T\n\n<!-- TOC -->\n- [Old](#old)\n<!-- /TOC -->\n\n## A\n"
        proc, after = self.run_cli(content, "--check")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("out of date", proc.stderr)
        self.assertEqual(after, content)

    def test_check_file_without_markers_is_stale(self):
        proc, after = self.run_cli("# T\n\n## A\n", "--check")
        self.assertEqual(proc.returncode, 1)
        self.assertNotIn("<!-- TOC -->", after)

    def test_check_and_in_place_together_is_an_error(self):
        proc, _ = self.run_cli("# T\n\n## A\n", "--check", "-i")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error:", proc.stderr)
