"""Run-scoped Linux and NVIDIA diagnostics collected with the caller's permissions."""
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import subprocess
from components import hardware_snapshot


EVENT = re.compile(r"NVRM|\bXid\b|nvidia|NVLink|NVSwitch|\bSXid\b|\bAER\b|PCIe Bus Error|\bEDAC\b|\bMCE\b|oom-kill|out of memory", re.I)
MAX_BYTES = 512 * 1024


def snapshot(directory, stage, device, since):
    commands = {
        "gpu": ["nvidia-smi", "-i", device, "-q"],
        "topology": ["nvidia-smi", "topo", "-m"],
        "nvlink": ["nvidia-smi", "nvlink", "-e", "-i", device],
        "pcie": ["lspci", "-Dnn"],
        "kernel-version": ["uname", "-srvm"],
        "kernel-journal": ["journalctl", "--no-pager", "--utc", "-o", "short-iso-precise",
                           "-k", "--since", since, "-n", "4000"],
        "kernel-ring": ["dmesg", "--time-format", "iso", "--since", since],
        "gpu-services": ["journalctl", "--no-pager", "--utc", "-o", "short-iso-precise",
                         "--since", since, "-n", "1000", "-u", "nvidia-fabricmanager",
                         "-u", "nvidia-dcgm", "-u", "nvidia-persistenced"],
    }
    for name, flags in {
        "nvlink-status": ["-s"], "nvlink-peer": ["-R"], "nvlink-lane-errors": ["-ec"],
        "nvlink-payload-kib": ["-gt", "d"], "nvlink-wire-kib": ["-gt", "r"],
        "nvlink-data-rate": ["-dr"],
    }.items():
        commands[name] = ["nvidia-smi", "nvlink", "-i", device, *flags]
    manifest = {}
    for name, argv in commands.items():
        item = manifest[name] = {"argv": argv, "collected_utc": datetime.now(timezone.utc).isoformat()}
        try:
            proc = subprocess.run(argv, capture_output=True, timeout=5, env=dict(os.environ, LC_ALL="C", TZ="UTC"))
        except (OSError, subprocess.TimeoutExpired) as exc:
            item.update(status="unavailable", reason=str(exc))
            continue
        if proc.stderr:
            item["stderr"] = proc.stderr.decode(errors="replace").strip()[:2048]
        if proc.returncode:
            item.update(status="unavailable", exit_code=proc.returncode)
            continue
        content = proc.stdout
        if name in ("kernel-journal", "gpu-services") and b"No entries" in content[:40]:
            content = b""
        if name in ("kernel-journal", "kernel-ring"):
            content = b"".join(line for line in content.splitlines(keepends=True)
                               if EVENT.search(line.decode(errors="replace")))
        data = content[-MAX_BYTES:]
        path = directory / f"{stage}-{name}.log"
        path.write_bytes(data)
        item.update(status="captured" if data else "empty", file=path.name,
                    truncated=len(content) > len(data), bytes=len(data),
                    sha256=hashlib.sha256(data).hexdigest())
    hardware = directory / f"{stage}-hardware.json"
    hardware.write_text(json.dumps(hardware_snapshot(), indent=2), encoding="utf-8")
    manifest["hardware"] = {"status": "captured", "file": hardware.name,
                            "sha256": hashlib.sha256(hardware.read_bytes()).hexdigest()}
    (directory / f"{stage}-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {name: item["status"] for name, item in manifest.items()}
