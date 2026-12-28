import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import relevance_metrics


class RelevanceMetricsTest(unittest.TestCase):
    def _base_manifest(self):
        metric_rules = {name: {"floor": 0.8} for name in relevance_metrics.REQUIRED_METRICS}
        sample_minimums = {"cases": 1}
        return {
            "schemaVersion": 1,
            "status": "approved",
            "approvingMaintainer": "maintainer",
            "units": {"cases": "count"},
            "splitPolicy": "fixed",
            "runtimeFingerprint": "rt",
            "oracleFingerprint": "or",
            "baselineRevision": "abcdef1",
            "metrics": metric_rules,
            "sampleMinimums": sample_minimums,
            "lockedCases": {"case-1": {"withinTop": 1, "minimumGrade": 2}},
            "splits": {
                "calibration": {"metrics": dict(metric_rules), "sampleMinimums": dict(sample_minimums)},
                "held_out": {"metrics": dict(metric_rules), "sampleMinimums": dict(sample_minimums)},
            },
        }

    def test_validate_manifest_rejects_non_dict_rule_without_crashing(self):
        manifest = self._base_manifest()
        manifest["metrics"]["routingAccuracy"] = None
        errors = relevance_metrics.validate_manifest(manifest, "rt", "or")
        self.assertTrue(any("aggregate.routingAccuracy" in err for err in errors))

    def test_check_thresholds_rejects_nan_and_bool_metric_values(self):
        manifest = self._base_manifest()
        metrics = {name: 0.9 for name in relevance_metrics.REQUIRED_METRICS}
        metrics["routingAccuracy"] = math.nan
        metrics["precisionAt1"] = True
        report = {
            "metrics": metrics,
            "samples": {"cases": 1},
            "splits": {
                "calibration": {
                    "metrics": {name: 0.9 for name in relevance_metrics.REQUIRED_METRICS},
                    "samples": {"cases": 1},
                },
                "held_out": {
                    "metrics": {name: 0.9 for name in relevance_metrics.REQUIRED_METRICS},
                    "samples": {"cases": 1},
                },
            },
            "cases": [{"id": "case-1", "grades": [2]}],
        }
        failures = relevance_metrics.check_thresholds(report, manifest)
        self.assertTrue(any("routingAccuracy" in f for f in failures))
        self.assertTrue(any("precisionAt1" in f for f in failures))


if __name__ == "__main__":
    unittest.main()
