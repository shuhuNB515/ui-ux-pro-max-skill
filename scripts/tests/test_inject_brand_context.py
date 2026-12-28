import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".claude/skills/brand/scripts/inject-brand-context.cjs"


class InjectBrandContextTest(unittest.TestCase):
    def test_color_tables_stop_at_level2_headings(self):
        md = """## Colors

### Primary Colors
| Token | Hex |
| --- | --- |
| Brand | #112233 |

### Semantic
| Token | Hex |
| --- | --- |
| Success | #22AA44 |

## Dark Mode Overrides
| Token | Hex |
| --- | --- |
| Surface | #0A0B0C |
| Accent | #FF00AA |
"""
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tmp:
            tmp.write(md)
            tmp_path = Path(tmp.name)
        try:
            proc = subprocess.run(
                ["node", str(SCRIPT), "--json", str(tmp_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            data = json.loads(proc.stdout)
        finally:
            tmp_path.unlink(missing_ok=True)

        self.assertEqual(data["colors"]["primary"], ["#112233"])
        self.assertEqual(data["colors"]["semantic"], ["#22AA44"])


if __name__ == "__main__":
    unittest.main()
