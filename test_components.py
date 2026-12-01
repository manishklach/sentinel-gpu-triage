import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import components

from components import collect, hardware_snapshot, load_average, parse_disk, parse_net, parse_stat, protocols, sampling


class ComponentTests(unittest.TestCase):
    @unittest.skipIf(components._linux_metrics is None, "make host to exercise native parity")
    def test_native_matches_source_only_counter_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "net").mkdir()
            (root / "net/dev").write_text("first\nsecond\n lo: " + " ".join(map(str, range(16))))
            (root / "stat").write_text("cpu0 0 1 2 3 4\nctxt 12345\n")
            (root / "diskstats").write_text("8 1 sda1 " + " ".join(map(str, range(17))))
            (root / "meminfo").write_text("MemFree: 123 kB\n")
            (root / "vmstat").write_text("pgfault 18446744073709551615\n")
            actual = components._linux_metrics.proc_tables(str(root))
            with patch.object(components, "_linux_metrics", None):
                reference = collect(proc=root)
            self.assertEqual(actual, {name: reference[name] for name in actual})

    def test_load_protocols_and_frequency_residency(self):
        load = load_average("1.25 0.80 0.40 3/70 401")
        self.assertEqual((load["load_1m"], load["runnable_entities"]), (1.25, 3))
        self.assertEqual(protocols("Tcp: InSegs RetransSegs\nTcp: 12 0")["Tcp"]["RetransSegs"], 0)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "devices/system/cpu/cpufreq/policy0/stats/time_in_state"
            path.parent.mkdir(parents=True)
            path.write_text("1200000 20\n2400000 40\n")
            self.assertEqual(hardware_snapshot(root)["cpufreq"]["fields"]
                             [str(path.relative_to(root))]["values"], path.read_text().strip())

    def test_counter_layouts(self):
        cpu = parse_stat("cpu 1 2 3 4 5 6 7 8 9 10\nprocs_blocked 0")
        self.assertEqual(cpu["cpu"]["iowait"], 5)
        self.assertEqual(cpu["procs_blocked"], 0)
        row = "  eth0: " + " ".join(map(str, range(16)))
        self.assertEqual(parse_net("head\nhead\n" + row)["eth0"]["tx_bytes"], 8)
        disk = parse_disk("8 0 sda " + " ".join(map(str, range(11))))["sda"]
        self.assertEqual(disk["in_flight"], 8)
        self.assertNotIn("discards", disk)

    def test_missing_sources_and_sensor_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(collect(proc=root)["net"]["status"], "unavailable")
            p = root / "devices/system/edac/mc/mc0/ce_count"
            p.parent.mkdir(parents=True)
            p.write_text("0\n")
            snap = hardware_snapshot(root)
            self.assertEqual(snap["rdma"]["status"], "no visible fields")
            self.assertEqual(snap["edac_memory"]["fields"][str(p.relative_to(root))]["values"], "0")

    def test_timeline_written_on_workload_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            meta = {}
            with self.assertRaises(RuntimeError):
                with sampling(Path(tmp), meta):
                    raise RuntimeError("workload failed")
            rows = [json.loads(line) for line in (Path(tmp) / meta["file"]).read_text().splitlines()]
            self.assertEqual(len(rows), meta["samples"])
            self.assertGreaterEqual(len(rows), 1)
            self.assertIn("utc", rows[0])
