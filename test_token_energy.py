import copy
import json
from pathlib import Path
import unittest

from results.summarize_token_energy import summarize


class TokenEnergyReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).parent / "results/a100-token-energy-2026-12-02/evidence.json"
        cls.evidence = json.loads(path.read_text())

    def test_pilot_denominators_and_pooling(self):
        report = summarize(self.evidence)
        windows = {(w["batch"], w["phase"]): w for w in report["windows"]}
        self.assertEqual(windows[8, "decode"]["output_tokens"], 4080)
        self.assertEqual(windows[8, "request"]["output_tokens"], 4096)
        self.assertAlmostEqual(windows[8, "request"]["J_per_output_token"], 0.231719, places=6)

    def test_rejects_incomplete_repeat_and_counter_reset(self):
        evidence = copy.deepcopy(self.evidence)
        evidence["runs"].pop()
        with self.assertRaises(ValueError):
            summarize(evidence)
        evidence = copy.deepcopy(self.evidence)
        evidence["runs"][0]["end"]["mJ"] = 0
        with self.assertRaises(ValueError):
            summarize(evidence)
