"""Project curated musical regions onto the existing Explore read model."""

from pathlib import Path

from ..storage import read_json


def apply_curated(view: dict, path: Path):
    if not path.is_file():
        return view
    analysis = read_json(path)
    families = {f["id"]: f for f in analysis["families"]}
    occurrences = {o["id"]: o for o in analysis["occurrences"]}
    patterns = []
    parts = []
    for part in view["guitar_parts"]:
        tid = part["track_id"]
        candidates = [r for r in analysis["arrangement_regions"] if r["track_id"] == tid]
        # Longer reviewed contexts take precedence over nested motifs on the map.
        chosen = []
        for region in sorted(candidates, key=lambda r: -(r["end"] - r["start"])):
            if not any(region["start"] < r["end"] and r["start"] < region["end"] for r in chosen):
                chosen.append(region)
        chosen.sort(key=lambda r: r["start"])
        blocks = []
        cursor = 0
        for r in chosen:
            if cursor < r["start"]:
                blocks.append({"start_tick": cursor, "end_tick": r["start"], "state": "unknown"})
            oid = r["occurrence_ids"][0]
            family = families[occurrences[oid]["family_id"]]
            pid = r["id"]
            patterns.append({"id": pid, "label": family["label"], "part_id": tid})
            blocks.append(
                {
                    "start_tick": r["start"],
                    "end_tick": r["end"],
                    "state": "pattern",
                    "pattern_id": pid,
                }
            )
            cursor = r["end"]
        if cursor < view["score_duration_ticks"]:
            blocks.append(
                {"start_tick": cursor, "end_tick": view["score_duration_ticks"], "state": "unknown"}
            )
        parts.append({**part, "occurrences": blocks})
    return {
        **view,
        "guitar_parts": parts,
        "musical_patterns": patterns,
        "sections": [
            {
                "id": s["id"],
                "title": s["label"],
                "description": "",
                "start_tick": s["start"],
                "end_tick": s["end"],
            }
            for s in analysis["sections"]
        ],
    }
