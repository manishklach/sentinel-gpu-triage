# H200 pilot acquisition attempts

The retry produced [two verified cards and a comparison](comparison.md).

## First attempts

Two separate H200 rentals in US-NC-1 and US-GA-2 passed the on-device name check and returned distinct physical UUID digests before the protocol start signal. Both pulled the same image digest. The native tools compiled in each pod. The controller waited for a final archive before transferring evidence. The budget watchdog deleted both pods before the controller recovered either archive.

**Verified cards: 0 of 2.** The last completed workload stage is unknown for both rentals. Neither contributes to inference, diagnostic or placement-spread statistics. No public GPU aliases were assigned. Both deletions returned 204 and subsequent pod lookups returned 404.

The quoted GPU rates were $5.29/hour each. A 15-minute cutoff gives approximately $2.65 combined GPU compute, excluding small provisioning and deletion timing differences. The billing API returned no posted records at review time. The remaining allowance could not cover two full retries. For a future attempt, copy each closed phase file off-pod during acquisition and monitor acquisition and transfer within the same budget-controlled process.

[Allocation records](attempts.json)
