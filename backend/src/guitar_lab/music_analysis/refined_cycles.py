"""Research-only approximate cycles anchored by exact attack sequences."""

from bisect import bisect_left
from functools import lru_cache

from .cycles import cycle_candidates
from .segmentation import compare


def refined_cycles(events):
    """Retain full-period variants and nested motifs without score bar boundaries.

    A seed is an exact transposition-invariant run. The complete period is
    compared independently, so a changed ending can remain in the cycle.
    """
    if not events:
        return []
    ticks = [e["tick"] for e in events]
    finish = max(n["end"] for e in events for n in e["notes"])

    @lru_cache(maxsize=16384)
    def window(a, b):
        lo, hi = bisect_left(ticks, a), bisect_left(ticks, b)
        return [
            {**e, "tick": e["tick"] - a,
             "notes": [{**n, "end": n["end"] - a} for n in e["notes"]]}
            for e in events[lo:hi]
        ]

    proposals = []
    visited = set()
    for seed in cycle_candidates(events):
        a, d = seed["start"], seed["other_start"]
        period = d - a
        if seed["shared_attacks"] < 4 or period <= 0 or seed["end"] - a < period / 2:
            continue
        if d + period > finish or (a, period) in visited:
            continue
        visited.add((a, period))
        first = window(a, d)
        second = window(d, d + period)
        comparison = compare(first, second)
        if not comparison or comparison["score"] < 0.8:
            continue
        if min(len(first), len(second)) < 4:
            continue
        starts = [a, d]
        while starts[-1] + 2 * period <= finish:
            nxt = starts[-1] + period
            c = compare(first, window(nxt, nxt + period))
            if not c or c["score"] < 0.8:
                break
            starts.append(nxt)
        while starts[0] >= period:
            prev = starts[0] - period
            c = compare(first, window(prev, prev + period))
            if not c or c["score"] < 0.8:
                break
            starts.insert(0, prev)
        occurrences = [
            {"start": s, "end": s + period,
             "comparison": compare(first, window(s, s + period))}
            for s in starts
        ]
        proposals.append({"period_ticks": period, "occurrences": occurrences,
                          "seed_shared_attacks": seed["shared_attacks"]})

    # Alternative phase shifts describe the same cycle. Prefer more copies,
    # then stronger evidence and earlier alignment. Different periods remain
    # available as nested evidence.
    proposals.sort(key=lambda p: (-len(p["occurrences"]),
                                  -sum(o["comparison"]["score"] for o in p["occurrences"]),
                                  p["occurrences"][0]["start"]))
    selected = []
    for p in proposals:
        a, b = p["occurrences"][0]["start"], p["occurrences"][-1]["end"]
        if any(q["period_ticks"] == p["period_ticks"]
               and a < q["occurrences"][-1]["end"]
               and q["occurrences"][0]["start"] < b for q in selected):
            continue
        selected.append(p)
    selected.sort(key=lambda p: (p["occurrences"][0]["start"], -p["period_ticks"]))
    for i, p in enumerate(selected):
        p["id"] = f"cycle-{i + 1}"
        p["parent_id"] = None
    for p in selected:
        a, b = p["occurrences"][0]["start"], p["occurrences"][-1]["end"]
        parents = [
            q for q in selected
            if q["period_ticks"] > p["period_ticks"]
            and q["occurrences"][0]["start"] <= a
            and b <= q["occurrences"][-1]["end"]
        ]
        if parents:
            p["parent_id"] = min(parents, key=lambda q: q["period_ticks"])["id"]
    return selected
