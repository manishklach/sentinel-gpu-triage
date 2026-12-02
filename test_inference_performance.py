import json
import unittest
from pathlib import Path
from results.inference_performance import report


class InferencePerformanceTest(unittest.TestCase):
    def test_archived_and_instrumented_windows(self):
        path = Path(__file__).parent / "results/l4-kernel-trace-2026-12-02/control.json"
        packet = json.loads(path.read_bytes())
        baseline = report(packet)[0]
        self.assertIsNone(baseline["gpu_inter_token_ms"])
        self.assertGreater(baseline["model_ttft_ms"]["mean"], 0)
        r = packet["runs"][0]
        r["itl_ms"] = [1.0] * (len(r["ids"])-1)
        start = r["start"]["time_ns"]
        packet["samples"] = [dict(start_ns=start, end_ns=start+1, values={"gpu_active_pct": 0},
                                  errors={"pcie.tx_kbps": "Not Supported"})]
        measured = report(packet)[0]
        self.assertEqual(measured["device_samples"]["gpu_active_pct"]["mean"], 0)
        self.assertEqual(measured["unavailable_counts"]["pcie.tx_kbps"], 1)
        self.assertEqual(measured["gpu_inter_token_ms"]["n"], 15)
        r["itl_ms"].pop()
        with self.assertRaises(ValueError):
            report(packet)
