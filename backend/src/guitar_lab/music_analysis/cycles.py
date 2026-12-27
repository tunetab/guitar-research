"""Global repeated sequences in attack space, independent of bars and sections."""

from collections import defaultdict

from .segmentation import compare, root_pitch, slice_events


def cycle_candidates(events):
    if len(events) < 6:
        return []
    roots = [root_pitch([e]) for e in events]
    shapes = [
        tuple(n["midi"] - r for n in sorted(e["notes"], key=lambda n: n["midi"]))
        for e, r in zip(events, roots, strict=True)
    ]
    steps = [
        (shapes[i], roots[i] - roots[i - 1], events[i]["tick"] - events[i - 1]["tick"])
        for i in range(1, len(events))
    ]
    index = defaultdict(list)
    for i in range(len(steps) - 1):
        index[tuple(steps[i : i + 2])].append(i)
    candidates = []
    seen = set()
    for positions in index.values():
        for k, i in enumerate(positions):
            for j in positions[k + 1 :]:
                # Only maximal matches and nonoverlapping copies.
                if i and j and steps[i - 1] == steps[j - 1]:
                    continue
                n = 2
                while j + n < len(steps) and i + n < j and steps[i + n] == steps[j + n]:
                    n += 1
                left, _right = i, j
                end_index = i + n
                period = events[j]["tick"] - events[i]["tick"]
                if period <= 0 or end_index >= j:
                    continue
                key = (left, end_index, period)
                if key in seen:
                    continue
                seen.add(key)
                end_tick = max(x["end"] for x in events[end_index]["notes"])
                end_tick = min(end_tick, events[j]["tick"])
                duration = end_tick - events[left]["tick"]
                if duration <= 0:
                    continue
                starts = [events[left]["tick"], events[j]["tick"]]
                candidates.append(
                    {
                        "start": starts[0],
                        "end": starts[0] + duration,
                        "other_start": starts[1],
                        "period_ticks": period,
                        "shared_attacks": n + 1,
                        "transpose_semitones": roots[j] - roots[i],
                    }
                )
    # Prefer long evidence; preserve contained candidates as nested evidence.
    return sorted(candidates, key=lambda x: (-x["shared_attacks"], x["start"]))


def cycle_regions(events):
    candidates = cycle_candidates(events)
    regions = []
    for c in candidates:
        a, b, d = c["start"], c["end"], c["other_start"]
        period = d - a
        # A repeated prefix supplies a candidate cycle length. Compare the
        # complete period to allow a changed ending in the next iteration.
        if period > 0 and d + period <= max(n["end"] for e in events for n in e["notes"]):
            first = slice_events(events, a, d)
            second = slice_events(events, d, d + period)
            similarity = compare(first, second)
            if similarity and similarity["score"] >= 0.8:
                b = d
        length = b - a
        pair = [(a, b), (d, d + length)]
        if any(x < v and u < y for x, y in pair for u, v in regions):
            continue
        regions.extend(pair)
    return sorted(regions), candidates
