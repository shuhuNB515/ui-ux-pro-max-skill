import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/ui-ux-pro-max/scripts"))

import reasoning_contract


class ReasoningContractTest(unittest.TestCase):
    def test_multiword_condition_signals_match_across_arbitrary_whitespace(self):
        rules = reasoning_contract.parse_decision_rules(
            '{"if_light_mode_needed": ["mode:light"], "if_data_heavy": ["constraint:dense-grid"]}'
        )
        result = reasoning_contract.apply_decision_rules(
            rules,
            "Build a\tlight  mode\nanalytics dashboard for a data\n  heavy workflow",
        )
        self.assertEqual(result["mode"], "light")
        self.assertEqual(result["constraints"], ["dense-grid"])
        self.assertEqual(
            [entry["condition"] for entry in result["activated"]],
            ["if_light_mode_needed", "if_data_heavy"],
        )


if __name__ == "__main__":
    unittest.main()
