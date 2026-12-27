"""Conservative written-score segmentation and measurable phrase similarity.

All boundaries are score ticks. Estimates are candidates for musical review.
"""

from collections import defaultdict
from difflib import SequenceMatcher
from math import isqrt
from statistics import mean, median


def ratio(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def attacks(track, headers):
    """Preserve references to all source events; tie continuations are not attacks."""
    starts = [0]
    for h in headers:
        starts.append(starts[-1] + h["length_ticks"])
    groups = {}
    previous = {}
    for measure in track["measures"]:
        base = starts[measure["measure"] - 1]
        for event in measure["events"]:
            tick = base + event["tick"]
            for note in event["notes"]:
                if note["type"] == "tie":
                    key = (event["voice"], note["string"])
                    if key in previous:
                        previous[key]["end"] = max(
                            previous[key]["end"], tick + note["duration_ticks"]
                        )
                        previous[key]["refs"].append(event["id"])
                    continue
                if note["type"] != "normal":
                    continue
                key = (event["voice"], note["string"])
                item = {
                    "midi": note["midi"],
                    "string": note["string"],
                    "fret": note["fret"],
                    "effects": note.get("effects", []),
                    "end": tick + note["duration_ticks"],
                    "refs": [event["id"]],
                }
                previous[key] = item
                groups.setdefault(tick, []).append(item)
    return [{"tick": tick, "notes": notes} for tick, notes in sorted(groups.items())]


def tokens(events):
    if not events:
        return [], [], [], []
    root = min(n["midi"] for n in events[0]["notes"])
    pitch, rhythm, position, articulation = [], [], [], []
    previous = events[0]["tick"]
    for e in events:
        notes = sorted(e["notes"], key=lambda n: (n["midi"], n["string"]))
        pitch.append(tuple(n["midi"] - root for n in notes))
        rhythm.append((e["tick"] - previous, tuple(n["end"] - e["tick"] for n in notes)))
        position.append(tuple((n["string"], n["fret"]) for n in notes))
        articulation.append(tuple(tuple(sorted(n["effects"])) for n in notes))
        previous = e["tick"]
    return pitch, rhythm, position, articulation


def root_pitch(events):
    return min(n["midi"] for n in events[0]["notes"]) if events else None


def compare(a, b):
    ap, ar, af, aa = tokens(a)
    bp, br, bf, ba = tokens(b)
    if not ap or not bp:
        return None
    pitch = ratio(ap, bp)
    rhythm = ratio(ar, br)
    score = 0.65 * pitch + 0.35 * rhythm
    changes = []
    shift = root_pitch(b) - root_pitch(a)
    if shift:
        changes.append("transpose")
    if ap != bp:
        changes.append("ending" if len(ap) > 2 and ap[:-1] == bp[:-1] else "pitch")
    if ar != br:
        changes.append("rhythm")
    if af != bf:
        changes.append("fingering")
    if aa != ba:
        changes.append("articulation")
    return {
        "score": round(score, 4),
        "pitch_similarity": round(pitch, 4),
        "rhythm_similarity": round(rhythm, 4),
        "transpose_semitones": shift,
        "changes": changes,
        "exact": not changes,
    }


def section_candidates(headers, tracks, total):
    starts = [0]
    for h in headers:
        starts.append(starts[-1] + h["length_ticks"])
    markers = [(starts[i], h["marker"]) for i, h in enumerate(headers) if h.get("marker")]
    if markers:
        points = [(0, None)] if markers[0][0] else []
        points += markers
        return [
            {
                "start": tick,
                "end": points[i + 1][0] if i + 1 < len(points) else total,
                "label": label or "Unmarked opening",
                "evidence": "gp_marker" if label else "estimate",
            }
            for i, (tick, label) in enumerate(points)
        ]
    # Written GP measures can be unusually long or short. Compare local
    # windows on the quarter-note grid instead of treating each measure as a
    # musical section. This is a candidate detector, not a form classifier.
    from math import ceil

    count = ceil(total / 960)
    if count < 3 or not tracks:
        return [
            {
                "start": 0,
                "end": total,
                "label": "Candidate section 1",
                "evidence": "feature_change",
                "threshold": 0,
            }
        ]
    frames = [[0.0] * (15 * len(tracks)) for _ in range(count)]
    for ti, track in enumerate(tracks):
        for event in attacks(track, headers):
            row = frames[min(count - 1, event["tick"] // 960)]
            notes = event["notes"]
            base = ti * 15
            for n in notes:
                row[base + n["midi"] % 12] += 1 / len(notes)
            row[base + 12] += 1
            row[base + 13] += len(notes) > 1
            row[base + 14] += sum(n["midi"] for n in notes) / len(notes) / 12
    width = max(1, isqrt(count) * 2 // 3)
    novelty = []
    for i in range(1, count):
        left, right = frames[max(0, i - width) : i], frames[i : i + width]
        novelty.append(
            mean(
                abs(mean(a) - mean(b))
                for a, b in zip(zip(*left, strict=True), zip(*right, strict=True), strict=True)
            )
        )
    center = median(novelty)
    mad = median(abs(x - center) for x in novelty)
    threshold = center + 1.5 * mad
    radius = max(1, width // 2)
    candidates = [
        i + 1
        for i, d in enumerate(novelty)
        if width // 2 <= i + 1 <= count - width // 2
        and d > threshold
        and d == max(novelty[max(0, i - radius) : i + radius + 1])
    ]
    points = [0] + [i * 960 for i in candidates if i * 960 < total]
    return [
        {
            "start": t,
            "end": points[i + 1] if i + 1 < len(points) else total,
            "label": f"Candidate section {i + 1}",
            "evidence": "feature_change",
            "threshold": round(threshold, 4),
        }
        for i, t in enumerate(points)
    ]


def repeated_ranges(events, starts, boundaries):
    """Find maximal repeated bar sequences, allowing uniform transposition.

    No maximum phrase length is imposed. Overlapping copies are not accepted
    as independent evidence.
    """
    bars = []
    for left, right in zip(starts, starts[1:], strict=False):
        bars.append([e for e in events if left <= e["tick"] < right])
    signatures = []
    roots = []
    for bar, left in zip(bars, starts, strict=False):
        if not bar:
            signatures.append(None)
            roots.append(None)
            continue
        p, r, _, _ = tokens(bar)
        signatures.append((bar[0]["tick"] - left, tuple(p), tuple(r)))
        roots.append(root_pitch(bar))
    found = []
    for i, sig in enumerate(signatures):
        if sig is None:
            continue
        for j in range(i + 1, len(bars)):
            if signatures[j] != sig:
                continue
            shift = roots[j] - roots[i]
            if (
                i
                and j
                and signatures[i - 1] == signatures[j - 1]
                and roots[i - 1] is not None
                and roots[j - 1] - roots[i - 1] == shift
            ):
                continue
            n = 1
            while (
                j + n < len(bars)
                and i + n < j
                and signatures[i + n] is not None
                and signatures[i + n] == signatures[j + n]
                and roots[j + n] - roots[i + n] == shift
                and starts[i + n] not in boundaries
                and starts[j + n] not in boundaries
            ):
                n += 1
            if sum(len(b) for b in bars[i : i + n]) >= 3:
                found.append((starts[i], starts[i + n], starts[j], starts[j + n]))
    return found


def variation_ranges(events, starts, boundaries):
    """Propose bar-aligned variants only with strong pitch AND rhythm evidence."""
    bars = [slice_events(events, a, b) for a, b in zip(starts, starts[1:], strict=False)]
    matches = {}
    for i, a in enumerate(bars):
        if len(a) < 3:
            continue
        for j in range(i + 1, len(bars)):
            b = bars[j]
            if len(b) < 3 or abs(len(a) - len(b)) > max(len(a), len(b)) // 4:
                continue
            c = compare(a, b)
            if c and c["pitch_similarity"] >= 0.8 and c["rhythm_similarity"] >= 0.8:
                matches[i, j] = c
    found = []
    for (i, j), c in matches.items():
        if (
            (i - 1, j - 1) in matches
            and starts[i] not in boundaries
            and starts[j] not in boundaries
        ):
            continue
        n = 1
        while (
            (i + n, j + n) in matches
            and i + n < j
            and starts[i + n] not in boundaries
            and starts[j + n] not in boundaries
        ):
            n += 1
        if n == 1 and c["exact"]:
            continue
        left = slice_events(events, starts[i], starts[i + n])
        right = slice_events(events, starts[j], starts[j + n])
        similarity = compare(left, right)
        if similarity and similarity["score"] >= 0.8:
            found.append((starts[i], starts[i + n], starts[j], starts[j + n]))
    return found


def segment_track(events, headers, sections, role="mixed"):
    starts = [0]
    for h in headers:
        starts.append(starts[-1] + h["length_ticks"])
    boundaries = set()
    repeats = repeated_ranges(events, starts, boundaries) + variation_ranges(
        events, starts, boundaries
    )
    repeats = [
        (a, b, c, d)
        for a, b, c, d in repeats
        if not any(a < x < b or c < x < d for x in boundaries)
    ]
    intervals = set()
    for a, b, c, d in sorted(repeats, key=lambda x: (-(x[1] - x[0]), x[0], x[2])):
        pair = [(a, b), (c, d)]
        if all(not (x < v and u < y) for x, y in pair for u, v in intervals):
            intervals.update(pair)
    # Sub-bar matches are only useful as boundaries where no larger written
    # repeat already explains the material. Require a natural edge on both
    # copies (a score boundary or an actual break in sounding notes).
    natural = set(starts)
    natural_ends = set(starts)
    for left, right in zip(events, events[1:], strict=False):
        end = max(n["end"] for n in left["notes"])
        if end < right["tick"]:
            natural.add(right["tick"])
            natural_ends.add(end)
    if events:
        natural_ends.add(max(n["end"] for n in events[-1]["notes"]))
    for a, b, c, d in sorted(
        subbar_repeats(events, starts), key=lambda x: (-(x[1] - x[0]), x[0], x[2])
    ):
        if not all(x in natural for x in (a, c)) or not all(x in natural_ends for x in (b, d)):
            continue
        if any(a < x < b or c < x < d for x in boundaries):
            continue
        pair = [(a, b), (c, d)]
        if all(not (x < v and u < y) for x, y in pair for u, v in intervals):
            intervals.update(pair)
    # Split remaining material only at musical gaps and detected repeats.
    gaps = [b["tick"] - a["tick"] for a, b in zip(events, events[1:], strict=False)]
    typical = median(gaps) if gaps else 0
    cuts = {0, starts[-1], *boundaries}
    cuts.update(x for pair in intervals for x in pair)
    gap_factor = {"rhythm": 6, "melody": 2.5, "mixed": 3}.get(role, 3)
    for a, b in zip(events, events[1:], strict=False):
        if typical and b["tick"] - a["tick"] > gap_factor * typical:
            cuts.add(b["tick"])
    # Do not split a discovered repeated phrase at internal rests.
    cuts = sorted(c for c in cuts if not any(a < c < b for a, b in intervals))
    return [
        (a, b)
        for a, b in zip(cuts, cuts[1:], strict=False)
        if any(a <= e["tick"] < b for e in events)
    ]


def slice_events(events, start, end):
    return [
        {
            **e,
            "tick": e["tick"] - start,
            "notes": [{**n, "end": n["end"] - start} for n in e["notes"]],
        }
        for e in events
        if start <= e["tick"] < end
    ]


def families_for(occurrences, event_map):
    families = []
    for occurrence in sorted(occurrences, key=lambda o: (o["start"], o["track_id"])):
        events = slice_events(
            event_map[occurrence["track_id"]], occurrence["start"], occurrence["end"]
        )
        candidates = []
        for family in families:
            comparison = compare(family["_events"], events)
            if comparison and comparison["score"] >= 0.72:
                candidates.append((comparison["score"], family, comparison))
        if candidates:
            _, family, comparison = max(candidates, key=lambda x: x[0])
        else:
            family = {"id": f"family-{len(families) + 1}", "_events": events, "occurrences": []}
            families.append(family)
            comparison = compare(events, events)
        occurrence["family_id"] = family["id"]
        occurrence["comparison"] = comparison
        family["occurrences"].append(occurrence["id"])
    return [{k: v for k, v in f.items() if k != "_events"} for f in families]


def subbar_repeats(events, starts):
    """Find maximal repeated attack sequences, including pickups and cross-bar motifs.

    Three shared attacks are evidence for a candidate, not a required phrase length.
    Matching uses intervals and inter-onset timing, independent of absolute pitch.
    """
    if len(events) < 3:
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
    candidates = set()
    for positions in index.values():
        # Adjacent and first occurrences provide evidence without quadratic
        # expansion of long ostinatos.
        for j_index in range(1, len(positions)):
            for a in {positions[0], positions[j_index - 1]}:
                b = positions[j_index]
                if a == b or (a and b and steps[a - 1] == steps[b - 1]):
                    continue
                n = 2
                while b + n < len(steps) and a + n < b and steps[a + n] == steps[b + n]:
                    n += 1
                left, right = a, b
                stop_a, stop_b = a + n + 1, b + n + 1
                if stop_a > right:
                    continue

                def end_at(i):
                    e = events[i - 1]
                    end = max(n["end"] for n in e["notes"])
                    return min(end, events[i]["tick"]) if i < len(events) else end

                x, y = events[left]["tick"], events[right]["tick"]
                u, v = end_at(stop_a), end_at(stop_b)
                if x < u <= y < v and (
                    x not in starts or u not in starts or y not in starts or v not in starts
                ):
                    candidates.add((x, u, y, v))
    return list(candidates)
