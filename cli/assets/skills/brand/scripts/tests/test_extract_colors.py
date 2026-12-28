"""Regression tests for extract-colors.cjs."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
SCRIPT = SKILL / "scripts" / "extract-colors.cjs"


def _call_module(expr: str, payload):
    code = (
        "const mod = require(process.argv[1]);"
        "const input = JSON.parse(process.argv[2]);"
        f"const result = ({expr});"
        "process.stdout.write(JSON.stringify(result));"
    )
    out = subprocess.check_output(
        ["node", "-e", code, str(SCRIPT), json.dumps(payload)],
        text=True,
        encoding="utf-8",
    )
    return json.loads(out)


def _run_cli(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", str(SCRIPT), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class ExtractColorsTest(unittest.TestCase):
    def test_rgb_to_hex_clamps_out_of_range_and_non_finite_channels(self):
        cases = [
            ([255, 128, 64], "#FF8040"),
            ([-10, 0, 300], "#0000FF"),
            ([256, -1, 12.6], "#FF000D"),
        ]
        for rgb, expected in cases:
            self.assertEqual(_call_module("mod.rgbToHex(...input)", rgb), expected)

        # NaN / Infinity cannot be JSON-encoded, so evaluate directly in Node.
        out = subprocess.check_output(
            [
                "node",
                "-e",
                "const { rgbToHex } = require(process.argv[1]);"
                "process.stdout.write(rgbToHex(NaN, Infinity, -Infinity));",
                str(SCRIPT),
            ],
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(out, "#000000")

    def test_parse_brand_colors_keeps_h4_subsections_and_dedupes_case(self):
        guidelines = (
            "## Colors\n\n"
            "### Primary Colors\n"
            "- Base: #2563eb\n"
            "#### Hover & Focus\n"
            "- Hover: #1D4ED8\n"
            "- Duplicate lower: #2563EB\n\n"
            "### Secondary Colors\n"
            "- Accent: #10b981\n"
            "## Typography\n"
            "- Ignored outside color sections: #ABCDEF\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "brand.md"
            path.write_text(guidelines, encoding="utf-8")
            palette = _call_module("mod.parseBrandColors(input)", str(path))

        self.assertEqual(palette["primary"], ["#2563EB", "#1D4ED8"])
        self.assertEqual(palette["secondary"], ["#10B981"])
        self.assertEqual(palette["all"], ["#2563EB", "#1D4ED8", "#10B981"])

    def test_parse_imagemagick_output_merges_duplicates_and_skips_transparent(self):
        histogram = (
            "  500: (0,0,0,0) #00000000 none\n"
            "  100: (255,128,64,255) #FF8040FF srgba(255,128,64,1)\n"
            "   75: (255,128,64,128) #ff804080 srgba(255,128,64,0.5)\n"
            "  120: (37,99,235) #2563EB srgb(37,99,235)\n"
        )
        parsed = _call_module("mod.parseImageMagickOutput(input)", histogram)
        self.assertEqual(
            parsed,
            [
                {"hex": "#FF8040", "count": 175},
                {"hex": "#2563EB", "count": 120},
            ],
        )

    def test_cli_rejects_missing_brand_file_value_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for args in (("--brand-file",), ("--brand-file", "--palette"), ("--brand-file=",)):
                result = _run_cli(root, *args)
                self.assertEqual(result.returncode, 1)
                self.assertIn("--brand-file requires a path argument", result.stderr)
                self.assertNotIn("TypeError", result.stderr)

    def test_cli_supports_brand_file_equals_syntax(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brand = root / "guidelines.md"
            brand.write_text("### Primary\n- Brand: #2563eb\n", encoding="utf-8")
            result = _run_cli(root, f"--brand-file={brand}", "--palette", "--json")
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["primary"], ["#2563EB"])


if __name__ == "__main__":
    unittest.main()
