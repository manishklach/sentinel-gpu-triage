import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from machine_logs import snapshot


class MachineLogsTests(unittest.TestCase):
    def test_source_visibility_and_kernel_filter(self):
        def command(argv, **kwargs):
            if argv[0] == "nvidia-smi":
                raise FileNotFoundError("driver utility missing")
            if argv[0] == "dmesg":
                return subprocess.CompletedProcess(argv, 1, b"", b"permission denied")
            output = b"ordinary message\nNVRM: Xid event\n" if "-k" in argv else b""
            return subprocess.CompletedProcess(argv, 0, output, b"")

        with tempfile.TemporaryDirectory() as tmp, patch("machine_logs.subprocess.run", side_effect=command):
            root = Path(tmp)
            states = snapshot(root, "after", "0", "2026-12-01 00:00:00")
            self.assertEqual(states["gpu"], "unavailable")
            self.assertEqual(states["kernel-ring"], "unavailable")
            self.assertEqual(states["gpu-services"], "empty")
            data = (root / "after-kernel-journal.log").read_bytes()
            self.assertEqual(data, b"NVRM: Xid event\n")
            manifest = json.loads((root / "after-manifest.json").read_text())
            self.assertEqual(manifest["kernel-journal"]["sha256"], hashlib.sha256(data).hexdigest())
            self.assertIn("permission denied", manifest["kernel-ring"]["stderr"])
