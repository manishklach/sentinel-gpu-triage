#!/usr/bin/env bash
# Execute from a pinned SENTINEL checkout in the matched CUDA 13.0 image.
set -euo pipefail
out=$(realpath -m "${1:?supply a new bundle directory}")
mkdir "$out"
checkpoint() {
    if [[ -n "${SENTINEL_SPOOL:-}" ]]; then
        python results/phase_transfer.py checkpoint "$out" "$SENTINEL_SPOOL" "$@"
    fi
}
nvidia-smi --query-gpu=name,uuid,memory.total,driver_version,power.limit --format=csv > "$out/identity.csv"
test "$(nvidia-smi --query-gpu=name --format=csv,noheader)" = "${SENTINEL_EXPECT_GPU:-NVIDIA L40S}"
python - <<'PY'
import torch, transformers
if (torch.__version__, torch.version.cuda, transformers.__version__) != ("2.9.1+cu130","13.0","4.46.3"):
    raise SystemExit("Unexpected inference stack")
PY
python sentinel.py probe > "$out/probe.json"
checkpoint 01-identity identity.csv probe.json
python results/probe_rehearsal_dcgm.py > "$out/dcgm.json"
nvidia-smi -q > "$out/diagnostics.txt"
nvidia-smi topo -m > "$out/topology.txt"
checkpoint 02-probe dcgm.json diagnostics.txt topology.txt
python token_energy.py --performance --sample-ms 200 --prompt-tokens 128 --output-tokens 512 --batches 1 8 --repeats 8 --idle-seconds 15 --output "$out/evidence.json"
checkpoint 03-inference evidence.json
python sentinel.py canary > "$out/canary-before-gemm.json"
checkpoint 04-canary canary-before-gemm.json
run_control() {
    python experiment.py --device 0 --control --seconds 10 --output "$out/gemm.json"
}
counter_rejected() {
    python -c 'import json,sys; sys.exit(json.load(open(sys.argv[1])).get("error") != "Counter delta outside measurement interval")' "$out/gemm.json"
}
if ! run_control; then
    counter_rejected
    mkdir "$out/gemm-attempt-1"
    mv "$out/gemm.json" "$out/gemm.json.machine-logs" "$out/gemm-attempt-1/"
    checkpoint 05-gemm-attempt gemm-attempt-1
    run_control || counter_rejected
fi
checkpoint 06-gemm gemm.json gemm.json.machine-logs
python sentinel.py canary > "$out/canary-before-kv.json"
checkpoint 07-canary canary-before-kv.json
python token_energy.py --performance --kv-cache --sample-ms 200 --prompt-tokens 128 --output-tokens 128 --batches 1 8 --repeats 2 --idle-seconds 5 --output "$out/kv-health.json"
checkpoint 08-kv kv-health.json
python sentinel.py canary > "$out/canary-final.json"
if ! counter_rejected; then
    python -c 'import json,sys; from results.audit import audit; audit(json.load(open(sys.argv[1])))' "$out/gemm.json"
fi
python results/cache_health.py "$out/kv-health.json" > "$out/kv-replay.json"
checkpoint 09-checks canary-final.json kv-replay.json
if [[ "${SENTINEL_NATIVE_CHECK:-0}" == 1 ]]; then
    d="$out/native"
    mkdir "$d"
    nvidia-smi --query-gpu=name,uuid,pci.bus_id,driver_version --format=csv > "$d/identity.csv"
    capture() {
        local name=$1 code=0
        shift
        date -u +%FT%T.%NZ > "$d/$name.start"
        "$@" > "$d/$name.ndjson" 2> "$d/$name.stderr" || code=$?
        echo "$code" > "$d/$name.status"
    }
    capture before build/nvidia-snapshot
    capture kernel build/nvidia-kernel-check
    capture after build/nvidia-snapshot
    capture ring build/nvidia-kernel-log
    echo "$RUNPOD_POD_ID" > "$d/pod-id.txt"
    (cd "$d"; sha256sum * > ../native.sha256; mv ../native.sha256 SHA256SUMS)
    python results/verify_native_diagnostics.py "$d" > "$out/native-summary.json"
    checkpoint 10-native native native-summary.json
fi
(cd "$out"; find . -type f ! -path ./SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS; sha256sum -c SHA256SUMS)
checkpoint 99-final SHA256SUMS
