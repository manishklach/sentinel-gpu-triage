# SENTINEL v1 incident-triage specification

For the frozen inference and GPU Lottery protocol, including per-phase recovery and independent replay, see the [acquisition guide](docs/acquisition-and-replay.md). This specification covers the incident-triage experiment.

## Operator decision

### Reliability, degradation and fault tolerance

Incident triage is the first instrument in a longer measurement program. For H200 and B300, the intended measurements are:

| Question | Measurement | Required evidence |
|---|---|---|
| How reliable was the observed workload? | Correctness mismatches, job failures and device fault events per observed GPU-hour, with observation gaps disclosed | Workload outcomes, exposure time and log coverage. Repeated messages for one incident must be deduplicated. |
| Is performance degrading over time? | Within-device change in warmed throughput, clocks and throttle duration at matched workload and configuration | Private stable device identity, workload revision, driver, power policy and timestamped repeated baselines. Keep different devices and firmware epochs separate. |
| What faults can the workload tolerate? | Correct completion after a specified disruption, time to detect, time to resume correct output, lost work and recovery success across attempts | A separately authorized, labeled fault trial with pre-fault baseline, fault timestamp, checkpoint/retry events and post-recovery correctness. Record failed and timed-out recoveries. |

The first session on each architecture should establish which signals are visible, measure unchanged-limit variability, and preserve the raw diagnostic bundle. Revisit the same identified device for longitudinal drift. A software-paced slowdown is a performance control. A power-setting restoration measures configuration recovery. Neither establishes workload fault tolerance. Longitudinal scoring and fault-injection/recovery measurement are planned capabilities.

### Machine evidence

New experiments collect before/after snapshots outside timed phases and record UTC phase boundaries. The first kernel and service log window includes five minutes of context; the final window starts at experiment launch. Sources include per-device NVIDIA diagnostics (including ECC, row-remap, thermal and power details where exposed), topology, NVLink error counters, PCI inventory, kernel version, GPU/PCIe/memory-related kernel events from journald and dmesg, and NVIDIA service journals. Each manifest records command, collection time, disposition, and file hash when output was captured. Queries use existing container privileges. An empty visible log window cannot establish the absence of a host fault.

Journal queries request up to 4,000 kernel entries and 1,000 service entries; retained output is capped at 512 KiB per source per snapshot. A forced termination can leave only the initial snapshot. Provider control-plane events and application checkpoint logs require separate integration. Keep raw bundles in operator storage and publish reviewed excerpts with trial packets.

An operator investigating poor throughput needs to decide whether a configured power limit explains the behavior and whether a small known-answer calculation merits further investigation. The deliverable is a portable JSON incident packet for a single physical NVIDIA GPU. Useful evidence includes a negative or inconclusive result.

## Inputs and boundaries

The live runner takes one physical GPU selector, a lower limit in watts, seconds per phase, and a fresh output path. It targets exclusive-use Linux systems with one full GPU visible to the CUDA runtime (the runner sets CUDA_VISIBLE_DEVICES before loading the CUDA library). The operator controls pod provisioning and the choice of an idle interval. Predictions of future failure and automatic scheduler actions belong to a later labeled trial.

## Evidence collection

1. Probe identity, driver, board power draw, enforced limit, SM clock and the software power-cap counter independently. Preserve each observed value, including zero, or its unavailability reason. Both paths use the C NVML adapter. Power readings use watts, clock readings use MHz, and the cumulative power-policy counter is converted from nanoseconds to microseconds. Each diagnosis retains its sampled evidence.
2. Resolve the physical UUID and restrict CUDA visibility to that UUID. Run an int64 kernel sequence computing x² + 3 for integers 0 through 1023. Copy results to the CPU and compare every element with the C reference. Store both arrays. Stop the experiment on a mismatch. Coverage is limited to this operation, allocation and execution.
3. Read the configured and minimum limits. Check that the target is within range. Preflight time-counter visibility. Allocate a fixed pair of 4096-square FP16 matrices (input reused for both operands, separate output). Apply the phase workload for at least 12 seconds and require the latest ten sampled configured and enforced power-limit pairs to agree. Allow up to 45 seconds for stabilization. Count completed, synchronized matrix multiplications per monotonic second.
4. Run baseline, capped and restored phases. Sample clocks, configured and enforced power limits and cumulative software power-capping duration concurrently with the workload. Preserve raw timestamps and readings. Use a stable limit per phase. Rates use counter microseconds divided by elapsed microseconds between the first and last telemetry samples. Reject counter decreases, invalid time spans and impossible fractions. The mean clock is an arithmetic mean of sampled clocks.
5. Persist baseline and original settings before the write. Restore the configured limit in a finally block and verify it by reading it back. A pending restoration in the packet calls for an operator check. Sampling uses a local advisory lock for the power experiment. Separate containers require exclusive assignment at the host level.

## Decision rule

Report a supported power-cap slowdown when capped throughput falls at least 5%, the measured limit and mean clock both decrease, the throttled fraction rises, the restored limit matches baseline, and restored throughput lands within ±5% of baseline. All comparisons use the same run. Otherwise the finding is inconclusive. Invalid or incomplete live evidence produces an incomplete packet. The 5% cutoffs are initial engineering choices pending noise measurements on hardware.

## Packet contract

| Field | Meaning |
|---|---|
| schema_version, source, started_utc, updated_utc | Format version, provenance and UTC timestamps |
| gpu, probe | Physical device, per-field observations and driver version when available |
| workload, phases | Workload description and completed phase records |
| samples | Per-phase monotonic timestamps in seconds, cap counter in microseconds, clock in MHz and limit in watts |
| iterations, elapsed_s, throughput | Completed work, timed wall interval and iterations per second |
| canary | Test identity, status, execution device and exact answer arrays when available |
| original_limit_w, requested_limit_w, restoration | Recovery information and verified or pending restoration |
| status, error, diagnosis | Completion state, failure detail if applicable, finding and percentage loss on completion |

Packet updates replace a same-directory temporary file. Replays recompute the triage rule from the three stored phase summaries. The operator can inspect individual samples to audit those summaries. The standalone synthetic fixture is a minimal replay input.

## Acceptance and validation

Local tests cover observed zero vs missing data, synthetic answer mismatch, microsecond conversion, counter resets, recovery boundaries, restoration after a workload exception, and partial-packet behavior without a driver. The replay fixture exercises a positive finding. Live acceptance requires an actual GPU run showing a consistent UUID, a passing known-answer check, raw samples across three workload phases, verified restoration and repeatable throughput. Repeat the unchanged baseline workload to estimate natural variation before calibrating the threshold. Record driver, device and unsupported signals for every tested deployment.

The operator trial should compare time to diagnosis and choice of action with and without the packet on previously resolved incidents. Any future prediction or quarantine trial needs independently labeled failures, measured lead time, missed incidents and healthy devices that would have been removed.

NVIDIA documents the clock-event counter units and power-management readings in the [nvidia-smi reference](https://docs.nvidia.com/deploy/nvidia-smi/index.html).

### Positive hardware validation

On an exclusive Runpod placement with operator-authorized power control, record a warmed unchanged-limit control, a stable baseline, a verified lower enforced limit under load, and a verified restored phase. Keep the GPU, workload, driver and sampling cadence fixed. Record throughput, power draw, configured and enforced limits, SM clocks, raw policy-counter samples, driver timestamps and host monotonic times in every phase. Compare deltas over several window lengths to expose update cadence or stale samples. If the baseline is already near a power-policy fraction of one, report its remaining headroom and evaluate the current strict-increase gate against the verified intervention. Preserve a failed gate alongside the measured slowdown. A denied write supplies no capped interval.

## Read-only validation

A control run measures one warmed interval with the original power setting. A paced negative control introduces a known host delay after each synchronized GEMM in the middle phase. It runs the same attribution rule on baseline, paced, and restored intervals. A throughput drop with unchanged limits should yield an inconclusive power-cap finding. The results index groups repeated baseline measurements by GPU and records failed attempts. Each measured packet states the workload outcome and canary result.
