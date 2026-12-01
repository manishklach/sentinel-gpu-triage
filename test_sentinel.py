import json
from contextlib import ExitStack
from types import SimpleNamespace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import experiment
import sentinel


ROOT = Path(__file__).parent


class TriageTests(unittest.TestCase):
    def test_controlled_intervention_orchestration(self):
        limit = 72
        writes = []
        def set_limit(device, watts):
            nonlocal limit
            limit = watts
            writes.append(watts)

        def measure(device, seconds, step, evidence, **options):
            limited = limit == 50
            samples = [{"t": t, "cap_us": t * (700000 if limited else 20000),
                        "limit_w": limit, "clock_mhz": 1400 if limited else 1800}
                       for t in (0, 1)]
            return experiment.summarize(samples, 76 if limited else 100, 1)

        packet = {"source": "synthetic", "phases": {}}
        args = SimpleNamespace(device="0", control=False, cap_watts=50, seconds=1, pace_ms=None)
        library = experiment.native.library
        cuda = SimpleNamespace(triage_workload_open=lambda: None, triage_workload_close=lambda: None)
        with ExitStack() as stack:
            stack.enter_context(patch.dict("os.environ"))
            stack.enter_context(patch("experiment.query", return_value={"status": "observed"}))
            stack.enter_context(patch("experiment.reading", side_effect=lambda device, field:
                {"uuid": "GPU-simulated", "power.limit": limit, "power.min_limit": 40}[field]))
            stack.enter_context(patch("experiment.set_limit", side_effect=set_limit))
            stack.enter_context(patch("experiment.sample"))
            stack.enter_context(patch("experiment.canary", return_value={"status": "pass"}))
            stack.enter_context(patch("experiment.measure", side_effect=measure))
            stack.enter_context(patch("bindings.library", side_effect=lambda k: cuda if k == "cuda" else library(k)))
            experiment.run(args, packet, lambda: None)
        self.assertEqual(writes, [50, 72])
        self.assertEqual(list(packet["phases"]), ["baseline", "capped", "restored"])
        self.assertEqual(packet["restoration"], "verified")
        self.assertEqual(packet["status"], "complete")
        self.assertEqual(packet["diagnosis"], {"finding": "power-cap slowdown supported",
                                              "throughput_loss_percent": 24.0})

    def test_partial_and_control_replay(self):
        for record in ({"status": "incomplete", "phases": {}},
                       {"kind": "unchanged-limit control", "phase": {"throughput": 2}},
                       {"kind": "unchanged-limit control", "error": "counter reset"}):
            self.assertEqual(sentinel.replay(record), record)
        with self.assertRaisesRegex(ValueError, "lacks"):
            sentinel.replay({"kind": "unchanged-limit control"})

    def test_explanation_for_denied_write(self):
        packet = json.loads((ROOT / "results/rtx3080ti-001.json").read_text())
        note = sentinel.explain(packet)
        self.assertIn("Insufficient Permissions", note)
        self.assertIn("restoration verified", note)
        self.assertIn("GEMMs/s", note)

    def setUp(self):
        self.phases = json.loads((ROOT / "examples/power-cap.json").read_text())["phases"]

    def test_recovery_threshold(self):
        for restored, finding in [(95, "power-cap slowdown supported"), (94, "inconclusive")]:
            self.phases["restored"]["throughput"] = restored
            self.assertEqual(sentinel.diagnose(self.phases)["finding"], finding)

    def test_software_pacing_at_same_limit(self):
        phases = self.phases
        phases["paced"] = phases.pop("capped")
        phases["paced"]["limit_w"] = phases["baseline"]["limit_w"]
        result = sentinel.replay({"kind": "software-paced negative control", "phases": phases})
        self.assertEqual(result["diagnosis"]["finding"], "inconclusive")
        self.assertEqual(result["diagnosis"]["throughput_loss_percent"], 24)

    def test_reset_rejected(self):
        samples = [dict(t=0, cap_us=900, limit_w=70, clock_mhz=1000),
                   dict(t=1, cap_us=10, limit_w=70, clock_mhz=1000)]
        with self.assertRaisesRegex(ValueError, "discontinuity"):
            experiment.summarize(samples, 50, 1)

    def test_duration_units(self):
        samples = [dict(t=0, cap_us=100, limit_w=70, clock_mhz=1000),
                   dict(t=1, cap_us=250100, limit_w=70, clock_mhz=1200)]
        row = experiment.summarize(samples, 50, 2)
        self.assertEqual((row["throughput"], row["throttle_fraction"], row["sm_clock_mhz"]),
                         (25, 0.25, 1100))

    def test_invalid_counter_retains_workload_measurement(self):
        samples = [dict(t=0, cap_us=0, limit_w=72, clock_mhz=1000),
                   dict(t=1, cap_us=1010000, limit_w=72, clock_mhz=1200)]
        with self.assertRaisesRegex(ValueError, "Counter delta"):
            experiment.summarize(samples, 100, 2)
        row = experiment.summarize(samples, 100, 2, allow_invalid_fraction=True)
        self.assertIsNone(row["throttle_fraction"])
        self.assertAlmostEqual(row["raw_throttle_ratio"], 1.01)
        self.assertEqual(row["throughput"], 50)
        packet = {"kind": "software-paced negative control",
                  "phases": {k: row for k in ("baseline", "paced", "restored")}}
        self.assertEqual(sentinel.replay(packet)["diagnosis"]["finding"], "insufficient telemetry")

    def test_injected_wrong_answer(self):
        observed = [i * i + 3 for i in range(1024)]
        self.assertEqual(sentinel.check_answers(observed)["status"], "pass")
        observed[10] += 1
        result = sentinel.check_answers(observed)
        self.assertEqual(result["status"], "mismatch")
        self.assertEqual(result["expected"][10], 103)

    def test_restore_on_workload_failure(self):
        packet = {}
        with patch("experiment.set_limit") as setter, patch("experiment.reading", side_effect=["72", "50", "50", "72"]):
            with self.assertRaisesRegex(RuntimeError, "workload failed"):
                with experiment.temporary_cap("gpu", 50, 72, packet, lambda: None):
                    raise RuntimeError("workload failed")
        self.assertEqual(setter.call_args_list[-1].args, ("gpu", 72))
        self.assertEqual(packet["restoration"], "verified")

    def test_changed_original_prevents_write(self):
        with patch("experiment.set_limit") as setter, patch("experiment.reading", return_value="60"):
            with self.assertRaisesRegex(RuntimeError, "before the requested write"):
                with experiment.temporary_cap("gpu", 50, 72, {}, lambda: None):
                    self.fail("Unexpected workload")
            setter.assert_not_called()

    def test_probe_zero_and_unavailable(self):
        with patch("bindings.telemetry", return_value="0"):
            self.assertEqual(sentinel.query("0", "power.draw")["status"], "observed")
        with patch("bindings.telemetry", side_effect=RuntimeError("Not supported")):
            self.assertEqual(sentinel.query("0", "power.draw")["status"], "unavailable")

    def test_unavailable_packet(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "packet.json"
            args = ["experiment", "--cap-watts", "50", "--output", str(output)]
            with patch("sys.argv", args), patch("bindings.telemetry", side_effect=RuntimeError("missing")):
                self.assertEqual(experiment.main(), 1)
            record = json.loads(output.read_text())
            self.assertEqual(record["status"], "incomplete")
            self.assertEqual(record["probe"]["uuid"]["status"], "unavailable")
            self.assertNotIn("diagnosis", record)
