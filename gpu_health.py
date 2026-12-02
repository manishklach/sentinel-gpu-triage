"""Classify bounded intervals between device probes on the monotonic clock."""


def health_report(samples, uuid, begin, end, period_ms):
    if not uuid or period_ms <= 0 or end <= begin:
        raise ValueError("Invalid observation window")
    durations = dict(healthy=0, failed=0, unobserved=0)
    counts = dict(healthy=0, failed=0, unobserved=0)
    previous = None
    for row in samples:
        probe = row["probe"]
        stamp, state = probe["time_ns"], probe["state"]
        if probe["uuid"] != uuid or state not in counts or not begin <= stamp <= end:
            raise ValueError("Invalid probe identity, state or timestamp")
        counts[state] += 1
        if previous:
            span = stamp - previous["time_ns"]
            if span <= 0:
                raise ValueError("Unordered probes")
            if span <= 2 * period_ms * 1_000_000 and previous["state"] == state:
                durations[state] += span
        previous = probe
    total = end-begin
    durations["unobserved"] = total-durations["healthy"]-durations["failed"]
    observed = durations["healthy"]+durations["failed"]
    return dict(uuid=uuid, probe_counts=counts, interval_ns=durations,
                coverage_pct=100*observed/total,
                observed_availability_pct=100*durations["healthy"]/observed if observed else None)
