"""Regression tests for embed-tokens.cjs."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
SCRIPT = SKILL / "scripts" / "embed-tokens.cjs"


def _run_cli(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", str(SCRIPT), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _extract_via_module(css: str, minimal: bool = False) -> str:
    code = (
        "const { extractTokens } = require(process.argv[1]);"
        "const { css, minimal } = JSON.parse(process.argv[2]);"
        "process.stdout.write(extractTokens(css, minimal));"
    )
    return subprocess.check_output(
        ["node", "-e", code, str(SCRIPT), json.dumps({"css": css, "minimal": minimal})],
        text=True,
        encoding="utf-8",
    )


class EmbedTokensTest(unittest.TestCase):
    def test_ignores_commented_out_tokens_and_braces_in_comments(self):
        css = """
:root {
  /* --color-primary: #FF0000; */
  /* note with closing brace } inside comment */
  --color-primary: #2563EB;
  --color-surface: #FFFFFF; /* inline note */
}
"""
        out = _extract_via_module(css)
        self.assertNotIn("#FF0000", out)
        self.assertIn("--color-primary: #2563EB;", out)
        self.assertIn("--color-surface: #FFFFFF;", out)

    def test_minimal_matches_property_name_not_value(self):
        css = """
:root {
  --color-primary: #2563EB;
  --custom-badge: var(--color-primary);
  --unrelated-shadow: 0 0 0 var(--card-border);
}
"""
        out = _extract_via_module(css, minimal=True)
        self.assertIn("--color-primary: #2563EB;", out)
        self.assertNotIn("--custom-badge", out)
        self.assertNotIn("--unrelated-shadow", out)

    def test_deduplicates_by_property_name_keeping_last_cascade_value(self):
        css = """
:root {
  --color-primary: #111111;
  --color-surface: #FFFFFF;
}
:root {
  --color-primary:   #2563EB;
}
"""
        out = _extract_via_module(css)
        self.assertEqual(out.count("--color-primary:"), 1)
        self.assertIn("--color-primary: #2563EB;", out)
        self.assertNotIn("#111111", out)
        self.assertIn("--color-surface: #FFFFFF;", out)

    def test_minified_adjacent_root_blocks_both_extract(self):
        css = ":root{--color-primary:#111;}:root{--color-primary:#2563EB;--color-accent:#10B981;}"
        out = _extract_via_module(css)
        self.assertEqual(out.count("--color-primary:"), 1)
        self.assertIn("--color-primary: #2563EB;", out)
        self.assertIn("--color-accent: #10B981;", out)

    def test_returns_empty_string_when_minimal_matches_nothing(self):
        css = ":root { --custom-only: 42px; }\n"
        self.assertEqual(_extract_via_module(css, minimal=True), "")

    def test_skips_qualified_root_selectors_and_preserves_strings_with_slash_star(self):
        css = """
.dark:root {
  --color-primary: #000000;
}
:root {
  --color-primary: #2563EB;
  --bg-pattern: "/* keep literal */";
}
"""
        out = _extract_via_module(css)
        self.assertIn("--color-primary: #2563EB;", out)
        self.assertNotIn("#000000", out)
        self.assertIn('--bg-pattern: "/* keep literal */";', out)

    def test_cli_runs_from_nested_directory_with_style_and_minimal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "assets").mkdir()
            (root / "assets" / "design-tokens.css").write_text(
                ":root {\n"
                "  /* --color-primary: #000000; */\n"
                "  --color-primary: #2563EB;\n"
                "  --custom-alias: var(--color-primary);\n"
                "}\n",
                encoding="utf-8",
            )
            nested = root / "slides" / "deck"
            nested.mkdir(parents=True)

            result = _run_cli(nested, "--minimal", "--style")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("<style>", result.stdout)
            self.assertIn("--color-primary: #2563EB;", result.stdout)
            self.assertNotIn("#000000", result.stdout)
            self.assertNotIn("--custom-alias", result.stdout)


if __name__ == "__main__":
    unittest.main()
