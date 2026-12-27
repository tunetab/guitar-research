"""On-demand guitar previews from the verified, local score analysis."""

import hashlib

from fastapi import HTTPException

from ..storage import read_json, research_root
from .explore import BOUNDARIES, SCORE_SHA256


def explore_preview(track_id: str, start_tick: int, end_tick: int) -> dict:
    if track_id not in {"2", "3"} or not 0 <= start_tick < end_tick <= BOUNDARIES[-1]:
        raise HTTPException(422, "Invalid guitar score range")
    root = research_root()
    score = root / "sources" / "guitar.gp3"
    context = read_json(root / "analysis" / "improvisation-context.json")
    if context.get("score_sha256") != SCORE_SHA256 or (
        score.is_file() and hashlib.sha256(score.read_bytes()).hexdigest() != SCORE_SHA256
    ):
        raise HTTPException(503, "Score provenance unavailable")

    def events(track):
        result = []
        for i, measure in enumerate(track["measures"]):
            origin = BOUNDARIES[i]
            for event in measure["events"]:
                tick = origin + event["tick"]
                if not start_tick <= tick < end_tick:
                    continue
                for note in event["notes"]:
                    result.append({
                        "measure": i + 1, "voice": event["voice"], "beat_index": event["tick"],
                        "start_tick": tick - start_tick,
                        "duration_ticks": min(note["duration_ticks"], end_tick - tick),
                        "string": note["string"], "fret": note["fret"], "midi": note["midi"],
                        "type": note["type"], "techniques": note["effects"],
                    })
        return result

    tracks = {str(t["id"]): t for t in context["tracks"]}
    if track_id not in tracks:
        raise HTTPException(503, "Guitar track unavailable")
    first = next(i + 1 for i, tick in enumerate(BOUNDARIES[1:]) if tick > start_tick)
    last = next(i + 1 for i, tick in enumerate(BOUNDARIES[1:]) if tick >= end_tick)
    return {
        "id": f"explore-{track_id}-{start_tick}-{end_tick}",
        "label": "Партия из GP3", "source_track_id": track_id,
        "source_track_name": tracks[track_id]["name"],
        "measure_start": first, "measure_end": last,
        "tempo_bpm": context["tempo"], "ticks_per_quarter": context["ticks_per_quarter"],
        "duration_ticks": end_tick - start_tick, "events_truncated": False,
        "selection_evidence": "События выбранного участка партитуры GP3",
        "events": events(tracks[track_id]),
        "accompaniment": [
            {"source_track_id": tid, "percussion": False, "events": events(track)}
            for tid, track in tracks.items() if tid != track_id and not track["percussion"]
        ],
    }
