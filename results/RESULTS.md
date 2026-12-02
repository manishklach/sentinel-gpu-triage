# Live GPU trials

This index covers 60 power-cap and control packets. Each link contains one captured hardware run. Device UUIDs are omitted.
Control runs keep the configured limit unchanged. Their throughput is reported in synchronized 4096-square FP16 GEMMs per second.
Repeated controls on one allocation measure within-device variability.

| Packet | Canary | Outcome | Baseline GEMMs/s | Slowdown |
|---|---|---|---:|---:|
| [l4-001](l4-001.json) | pass | Insufficient Permissions | 589.07 | — |
| [l4-002](l4-002.json) | pass | Counter delta outside measurement interval | — | — |
| [l4-003](l4-003.json) | pass | Control completed | 582.62 | — |
| [l4-004](l4-004.json) | pass | Control completed | 572.32 | — |
| [l4-005](l4-005.json) | pass | Counter delta outside measurement interval | — | — |
| [l4-006](l4-006.json) | pass | Control completed | 579.02 | — |
| [l4-007](l4-007.json) | pass | Control completed | 576.52 | — |
| [l4-101](l4-101.json) | pass | inconclusive | 584.23 | 60.93% |
| [l4-102](l4-102.json) | pass | Counter delta outside measurement interval | — | — |
| [l4-103](l4-103.json) | pass | Counter delta outside measurement interval | — | — |
| [l4-104](l4-104.json) | pass | Counter delta outside measurement interval | — | — |
| [l4-105](l4-105.json) | pass | inconclusive | 578.74 | 29.12% |
| [l4-201](l4-201.json) | pass | Counter delta outside measurement interval | 571.18 | — |
| [l4-202](l4-202.json) | pass | inconclusive | 578.68 | 48.86% |
| [l4-203](l4-203.json) | pass | Counter delta outside measurement interval | 576.29 | — |
| [l4-204](l4-204.json) | pass | Counter delta outside measurement interval | 575.87 | — |
| [l4-205](l4-205.json) | pass | inconclusive | 578.49 | 48.84% |
| [l4-206](l4-206.json) | pass | Counter delta outside measurement interval | 575.70 | — |
| [l4-207](l4-207.json) | pass | Counter delta outside measurement interval | 579.51 | — |
| [l4-208](l4-208.json) | pass | inconclusive | 578.79 | 48.95% |
| [l4-301](l4-301.json) | pass | insufficient telemetry | 577.00 | 48.71% |
| [l4-302](l4-302.json) | pass | inconclusive | 578.80 | 60.59% |
| [l4-303](l4-303.json) | pass | insufficient telemetry | 583.33 | 29.44% |
| [l4-304](l4-304.json) | pass | insufficient telemetry | 579.29 | 48.98% |
| [rtx3080ti-001](rtx3080ti-001.json) | pass | Insufficient Permissions | 535.53 | — |
| [rtx3080ti-002](rtx3080ti-002.json) | pass | Control completed | 532.99 | — |
| [rtx3080ti-003](rtx3080ti-003.json) | pass | Control completed | 530.98 | — |
| [rtx3080ti-004](rtx3080ti-004.json) | pass | Control completed | 528.95 | — |
| [rtx3080ti-005](rtx3080ti-005.json) | pass | Control completed | 528.87 | — |
| [rtx3080ti-006](rtx3080ti-006.json) | pass | Control completed | 528.96 | — |
| [rtx3080ti-007](rtx3080ti-007.json) | pass | Control completed | 528.95 | — |
| [rtx3080ti-008](rtx3080ti-008.json) | pass | Control completed | 529.05 | — |
| [rtx3080ti-009](rtx3080ti-009.json) | pass | Control completed | 528.92 | — |
| [rtx3080ti-010](rtx3080ti-010.json) | pass | Control completed | 529.07 | — |
| [rtx3080ti-011](rtx3080ti-011.json) | pass | Control completed | 528.95 | — |
| [rtx3080ti-012](rtx3080ti-012.json) | pass | Control completed | 528.88 | — |
| [rtx3080ti-013](rtx3080ti-013.json) | pass | Control completed | 529.00 | — |
| [rtx3080ti-014](rtx3080ti-014.json) | pass | Control completed | 529.05 | — |
| [rtx3080ti-015](rtx3080ti-015.json) | pass | Control completed | 528.93 | — |
| [rtx3080ti-016](rtx3080ti-016.json) | pass | Control completed | 528.92 | — |
| [rtx3080ti-017](rtx3080ti-017.json) | pass | Control completed | 528.95 | — |
| [rtx3080ti-018](rtx3080ti-018.json) | pass | Control completed | 529.08 | — |
| [rtx3080ti-019](rtx3080ti-019.json) | pass | Control completed | 529.11 | — |
| [rtx3080ti-101](rtx3080ti-101.json) | pass | inconclusive | 528.95 | 62.71% |
| [rtx3080ti-102](rtx3080ti-102.json) | pass | inconclusive | 528.89 | 35.82% |
| [rtx3080ti-103](rtx3080ti-103.json) | pass | inconclusive | 529.25 | 52.07% |
| [rtx3080ti-104](rtx3080ti-104.json) | pass | inconclusive | 529.09 | 62.71% |
| [rtx3080ti-105](rtx3080ti-105.json) | pass | inconclusive | 528.95 | 35.84% |
| [rtx3080ti-106](rtx3080ti-106.json) | pass | inconclusive | 529.22 | 52.04% |
| [rtx3080ti-107](rtx3080ti-107.json) | pass | inconclusive | 528.92 | 62.71% |
| [rtx3080ti-108](rtx3080ti-108.json) | pass | inconclusive | 527.82 | 35.78% |
| [rtx3080ti-109](rtx3080ti-109.json) | pass | inconclusive | 528.88 | 52.06% |
| [rtx3080ti-110](rtx3080ti-110.json) | pass | inconclusive | 529.07 | 62.70% |
| [rtx3080ti-111](rtx3080ti-111.json) | pass | inconclusive | 529.03 | 35.84% |
| [rtx3090-baseline](rtx3090-baseline.json) | pass | Enforced limit changed within a phase | — | — |
| [rtx3090-first](rtx3090-first.json) | pass | Enforced limit changed within a phase | — | — |
| [H200 control](h200-b300-2026-12-01/h200/control.json) | pass | Control completed | 5467.71 | — |
| [H200 intervention](h200-b300-2026-12-01/h200/intervention.json) | pass | Insufficient Permissions | 5474.19 | — |
| [B300 control](h200-b300-2026-12-01/b300/control.json) | pass | Control completed | 12218.60 | — |
| [B300 intervention](h200-b300-2026-12-01/b300/intervention.json) | pass | Insufficient Permissions | 12214.44 | — |

## Unchanged-limit controls

| GPU | Completed | Minimum | Median | Maximum |
|---|---:|---:|---:|---:|
| NVIDIA B300 SXM6 PC | 1 | 12218.60 | 12218.60 | 12218.60 |
| NVIDIA GeForce RTX 3080 Ti | 18 | 528.87 | 528.96 | 532.99 |
| NVIDIA H200 | 1 | 5467.71 | 5467.71 | 5467.71 |
| NVIDIA L4 | 4 | 572.32 | 577.77 | 582.62 |

## Software-paced negative controls

Only completed three-phase acquisitions enter this table. The ground truth is an injected host delay. Trials with insufficient counter telemetry remain visible as abstentions.

| GPU | Completed | Insufficient telemetry | Attributed to cap | Median throughput loss |
|---|---:|---:|---:|---:|
| NVIDIA GeForce RTX 3080 Ti | 11 | 0 | 0 | 52.06% |
| NVIDIA L4 | 9 | 3 | 0 | 48.86% |
