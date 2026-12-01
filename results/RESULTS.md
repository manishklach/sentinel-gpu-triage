# Live GPU trials

Each JSON link contains one captured hardware run. Device UUIDs are omitted.
Control runs keep the configured limit unchanged. Their throughput is reported in synchronized 4096-square FP16 GEMMs per second.
Repeated controls on one allocation measure within-device variability.

| Packet | Canary | Outcome | Measured GEMMs/s |
|---|---|---|---:|
| [rtx3080ti-001](rtx3080ti-001.json) | pass | Insufficient Permissions | — |
| [rtx3090-baseline](rtx3090-baseline.json) | pass | Enforced limit changed within a phase | — |
| [rtx3090-first](rtx3090-first.json) | pass | Enforced limit changed within a phase | — |
