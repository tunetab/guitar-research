"""Bounded evidence views for generation and browser playback."""

from collections import Counter

from ..analysis.improvisation import material_kind, signature


def build_coverage(score, selection, guitar_ids):
    """Link written measures to selected material or one unique workshop item."""
    tracks = {str(t["id"]): t for t in score["tracks"]}
    selected = {}
    for f in selection:
        for measure in range(f["start_measure"], f["end_measure"] + 1):
            selected.setdefault((f["track_id"], measure), f["id"])
    workshop, coverage = [], []
    for track_index, tid in enumerate(guitar_ids):
        measures = tracks[tid]["measures"]
        known = {}
        for m in measures:
            fid = selected.get((tid, m["measure"]))
            if fid:
                known.setdefault(signature(m), fid)
        for m in measures:
            number = m["measure"]
            fid = selected.get((tid, number))
            kind = material_kind(m, score["ticks_per_quarter"], track_index)
            if fid:
                status = "selected"
            elif kind in {"rest", "transition"} and not any(e["notes"] for e in m["events"]):
                status = "rest"
            elif signature(m) in known:
                fid, status = known[signature(m)], "repeat"
            else:
                fid, status = f"workshop-{tid}-{number}", "new"
                if any(f["id"] == fid for f in selection):
                    raise ValueError("Selected ID conflicts with workshop ID")
                workshop.append(
                    {
                        "id": fid,
                        "track_id": tid,
                        "start_measure": number,
                        "end_measure": number,
                        "title": f"{tracks[tid]['name']} · такт {number}",
                        "role": kind if kind in {"riff", "chords", "melody"} else "phrase",
                    }
                )
                known[signature(m)] = fid
            coverage.append(
                {"track_id": tid, "measure": number, "kind": status, "fragment_id": fid}
            )
    if len(workshop) > 48:
        raise ValueError("More than 48 unique workshop measures; split the score into volumes")
    return workshop, coverage


def guitar_tracks(score):
    """Conservative GM/name detection. Explicit track IDs override this in the CLI."""
    return [
        str(t["id"])
        for t in score["tracks"]
        if not t["percussion"]
        and len(t["tuning"]) == 6
        and (
            24 <= t.get("gm_program", -1) <= 31
            or "guitar" in t["name"].lower()
            or "гитар" in t["name"].lower()
        )
    ]


def overview(score, guitar_ids):
    tracks = []
    for track in score["tracks"]:
        measures = []
        for m in track["measures"]:
            notes = [n for e in m["events"] for n in e["notes"]]
            measures.append(
                {
                    "measure": m["measure"],
                    "length_ticks": m["length_ticks"],
                    "attacks": sum(bool(e["notes"]) for e in m["events"]),
                    "pitch_classes": dict(Counter(n["pitch"] for n in notes if n["pitch"])),
                    "techniques": dict(Counter(x for n in notes for x in n["effects"])),
                }
            )
        tracks.append(
            {
                "id": str(track["id"]),
                "name": track["name"],
                "percussion": track["percussion"],
                "tuning": track["tuning"],
                "measures": measures if str(track["id"]) in guitar_ids else [],
            }
        )
    return {
        "tempo": score["tempo"],
        "ticks_per_quarter": score["ticks_per_quarter"],
        "headers": score["headers"],
        "playback_visits": score["playback_visits"],
        "tracks": tracks,
    }


def fragment_preview(score, fragment, accompaniment=True):
    start, end = fragment["start_measure"], fragment["end_measure"]
    lengths = [h["length_ticks"] for h in score["headers"]]
    offset = sum(lengths[: start - 1])
    duration = sum(lengths[start - 1 : end])

    def events(track):
        result = []
        for m in track["measures"][start - 1 : end]:
            base = sum(lengths[: m["measure"] - 1]) - offset
            for event in m["events"]:
                for n in event["notes"]:
                    tick = base + event["tick"]
                    result.append(
                        {
                            "measure": m["measure"],
                            "voice": event["voice"],
                            "beat_index": event["tick"],
                            "start_tick": tick,
                            "duration_ticks": min(n["duration_ticks"], duration - tick),
                            "string": n["string"],
                            "fret": n["fret"],
                            "midi": n["midi"],
                            "type": n["type"],
                            "techniques": n["effects"],
                        }
                    )
        return result

    tracks = {str(t["id"]): t for t in score["tracks"]}
    track = tracks[fragment["track_id"]]
    return {
        "id": fragment["id"],
        "label": fragment["title"],
        "role": fragment["role"],
        "source_track_id": fragment["track_id"],
        "source_track_name": track["name"],
        "measure_start": start,
        "measure_end": end,
        "tempo_bpm": score["tempo"],
        "ticks_per_quarter": score["ticks_per_quarter"],
        "duration_ticks": duration,
        "events_truncated": False,
        "selection_evidence": "Selected score measures",
        "events": events(track),
        "accompaniment": [
            {"source_track_id": tid, "percussion": False, "events": events(t)}
            for tid, t in tracks.items()
            if accompaniment and tid != fragment["track_id"] and not t["percussion"]
        ],
    }
