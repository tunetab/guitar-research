"""Shared read model for lesson screens. Coordinates are written score ticks."""

from itertools import groupby


def score_map(score, coverage, fragments):
    headers = score["headers"]
    starts = [0]
    for header in headers:
        starts.append(starts[-1] + header["length_ticks"])
    total = starts[-1]
    axis = [{"measure": i + 1, "tick": tick} for i, tick in enumerate(starts[:-1])]
    by_id = {f["id"]: f for f in fragments}
    parts, patterns = [], []
    for track in sorted({c["track_id"] for c in coverage}):
        source = next(t for t in score["tracks"] if str(t["id"]) == track)
        occurrences = []
        rows = sorted((c for c in coverage if c["track_id"] == track), key=lambda c: c["measure"])
        # Adjacent measures of the same material form one selectable region.
        for fid, group in groupby(rows, key=lambda c: c["fragment_id"]):
            group = list(group)
            first, last = group[0]["measure"], group[-1]["measure"]
            pid = f"{track}-{first}" if fid else None
            if pid:
                fragment = by_id[fid]
                patterns.append(
                    {"id": pid, "label": fragment["title"], "part_id": track, "fragment_id": fid}
                )
            occurrences.append(
                {
                    "start_tick": starts[first - 1],
                    "end_tick": starts[last],
                    "state": "pattern" if fid else "rest",
                    "pattern_id": pid,
                }
            )
        parts.append(
            {"id": track, "track_id": track, "title": source["name"], "occurrences": occurrences}
        )
    return {
        "duration": total,
        "axis": axis[:: max(1, len(axis) // 12)],
        "parts": parts,
        "patterns": patterns,
        "sections": [
            {
                "id": "score",
                "title": "Партитура",
                "description": "Письменная последовательность гитарных партий.",
                "start_tick": 0,
                "end_tick": total,
            }
        ],
    }
