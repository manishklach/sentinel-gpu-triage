"""Bind Runpod get-pod and get-data-center responses to a checked evidence file."""
import argparse
import hashlib
import json
from pathlib import Path


def placement(pod, center, observed_pod_id, evidence, expected_sha256):
    if not observed_pod_id or pod["id"] != observed_pod_id:
        raise ValueError("Pod identity differs from acquisition log")
    if not pod.get("dataCenterId") or pod["dataCenterId"] != center["id"]:
        raise ValueError("Catalog entry differs from assigned data center")
    digest = hashlib.sha256(evidence).hexdigest()
    if digest != expected_sha256:
        raise ValueError("Evidence SHA-256 differs from acquisition log")
    return dict(provider="Runpod", pod_id=observed_pod_id, created_at=pod["createdAt"],
                data_center_id=center["id"], catalog_name=center.get("name"),
                region=center.get("region"), gpu_type=pod["gpu"]["id"],
                evidence_sha256=digest, source=["get-pod", "get-data-center"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("pod", "center", "evidence"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--observed-pod-id", required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(placement(json.loads(args.pod.read_bytes()), json.loads(args.center.read_bytes()),
                               args.observed_pod_id, args.evidence.read_bytes(), args.sha256), indent=2))
