"""Read-only presentation adapter for the shared improvisation workspace."""
from collections import Counter


def generated_improvisation(lesson, score, previews, analyses):
    fragments = {f["id"]: f for f in lesson["selection"]["fragments"] + lesson["workshop"]}
    activities = {a["fragment_id"]: a for a in lesson["stages"]["improvisation"]["activities"]}
    selected = {f["id"] for f in lesson["selection"]["fragments"]}
    headers = score["headers"]
    starts = [0]
    for header in headers:
        starts.append(starts[-1] + header["length_ticks"])
    # Some imported scores have no expanded playback order. Show written order
    # rather than returning an empty map or claiming that repeats were resolved.
    visits = score["playback_visits"] or [
        {"measure": h["measure"]} for h in headers
    ]
    lanes, materials, families = [], {}, {}
    counts = Counter()
    for tid in dict.fromkeys(c["track_id"] for c in lesson["coverage"]):
        track = next(t for t in score["tracks"] if str(t["id"]) == tid)
        coverage = {c["measure"]: c for c in lesson["coverage"] if c["track_id"] == tid}
        items = []
        groups = []
        for v in visits:
            measure = v["measure"]
            row = coverage.get(measure, {})
            fid = row.get("fragment_id")
            # Join only consecutive measures of the same selected/workshop occurrence.
            if (groups and fid == groups[-1]["fid"] and
                measure == groups[-1]["measures"][-1] + 1):
                groups[-1]["measures"].append(measure)
            else:
                groups.append({"fid": fid, "measures": [measure]})
        tick = 0
        for group in groups:
            fid, measures = group["fid"], group["measures"]
            duration = sum(headers[m - 1]["length_ticks"] for m in measures)
            if fid is None:
                mid = f"rest-{tid}"
                kind, name = "rest", "Пауза"
            else:
                mid = fid
                f = fragments[fid]
                kind, name = f["role"], f["title"]
                if kind not in {"riff", "chords", "melody", "transition", "phrase"}:
                    kind = "phrase"
            family_id = "family-" + mid
            if mid not in materials:
                activity = activities.get(fid, {})
                teaching = {"explanation": activity.get("explanation", ""),
                            "action": activity.get("action", "")}
                tools = analyses.get(fid)
                covered = fid in selected
                components = ["listening", "creation"]
                if tools:
                    for key, component in (("boards", "positions"), ("shapes", "chords"),
                                           ("rhythm", "rhythm"), ("techniques", "technique"),
                                           ("theory", "theory")):
                        if tools.get(key):
                            components.append(component)
                instruction = ({"type": "rest"} if kind == "rest" else
                               {"type": "practice", "practice_id": fid} if covered else
                               {"type": "new", "components": components})
                materials[mid] = {
                    "id": mid, "family_id": family_id, "base_id": None, "kind": kind,
                    "covered": covered, "practice_id": fid if covered else None,
                    "measures": measures, "name": name, "first_measure": measures[0],
                    "occurrences": 0, "audio": previews.get(fid),
                    "tab": previews.get(fid) if covered else None, "changes": [],
                    "instruction": instruction, "teaching": teaching,
                }
                families[family_id] = {"id": family_id, "name": name, "base_id": mid,
                    "members": [mid], "track_id": tid, "kind": kind,
                    "tools": tools if instruction["type"] == "new" else None,
                    "teaching": teaching}
            counts[mid] += 1
            materials[mid]["occurrences"] += 1
            items.append({"material_id": mid, "family_id": family_id, "measures": measures,
                          "start_tick": tick, "end_tick": tick + duration,
                          "repeat": counts[mid] > 1, "appearance": counts[mid]})
            tick += duration
        lanes.append({"track_id": tid, "name": track["name"], "items": items})
    return {"schema_version": "improvisation-families-1", "tempo": score["tempo"],
            "ticks_per_quarter": score["ticks_per_quarter"], "alignment": "unverified",
            "duration_ticks": sum(headers[v["measure"] - 1]["length_ticks"] for v in visits),
            "lanes": lanes, "materials": materials, "families": families, "audio_contexts": {},
            "performance_bars": [],
            "counts": {"families": sum(f["kind"] != "rest" for f in families.values()),
            "bases": sum(f["kind"] != "rest" for f in families.values()), "variations": 0,
            "repeated_visits": sum(max(0, n - 1) for mid, n in counts.items()
                                   if materials[mid]["kind"] != "rest")}}
