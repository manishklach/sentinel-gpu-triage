"""Read the rehearsal's DCGM field inventory without modifying device settings."""
import json
import re
import shutil
import subprocess

FIELDS = sorted({140, 150, 151, 153, 165, 166, 167, 202, 203, 230}
                | set(range(240, 248)) | set(range(310, 346)) | set(range(385, 390))
                | set(range(393, 397)) | set(range(440, 500)) | set(range(580, 593))
                | set(range(1001, 1017)) | set(range(1200, 1221)) | set(range(1404, 1426))
                | set(range(1442, 1443)) | set(range(1501, 1502)) | set(range(350, 364))
                | set(range(1425, 1443)))


def probe():
    binary = shutil.which("dcgmi")
    results = {}
    for offset in range(0, len(FIELDS), 8):
        group = FIELDS[offset:offset+8]
        if not binary:
            for field in group:
                results[field] = dict(status="unavailable", reason="dcgmi executable absent")
            continue
        try:
            run = subprocess.run([binary, "dmon", "-i", "0", "-e", ",".join(map(str, group)),
                                  "-c", "1"], text=True, capture_output=True, timeout=10)
        except subprocess.TimeoutExpired:
            for field in group:
                results[field] = dict(status="error", reason="DCGM query timed out")
            continue
        raw = (run.stdout + run.stderr).strip()
        match = re.search(r"^\s*(?:GPU\s+)?0\s+(.+)$", raw, re.M)
        values = match.group(1).split() if match and run.returncode == 0 else []
        for i, field in enumerate(group):
            if len(values) == len(group):
                v = values[i]
                results[field] = dict(status="unavailable" if v.upper() in {"N/A","N/S"} else "readable", raw=v)
            else:
                results[field] = dict(status="permission" if "permission" in raw.lower() else "error", raw=raw)
    return results


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
