"""Shared score-based music analysis. No lesson or UI dependencies."""

from pathlib import Path
from time import perf_counter

from guitar_lab.analysis.score_context import parse_score

from .segmentation import (
    attacks,
    compare,
    families_for,
    section_candidates,
    segment_track,
    slice_events,
)


def is_guitar(track):
    return not track["percussion"] and (
        24 <= track["gm_program"] <= 31
        or any(word in track["name"].lower() for word in ("guitar", "guitarra", "гитар"))
    )


def role_candidate(events):
    if not events:
        return "rest", {"attacks": 0}
    poly = sum(len(e["notes"]) > 1 for e in events) / len(events)
    pitches = [n["midi"] for e in events for n in e["notes"]]
    role = "rhythm" if poly >= 0.55 else "melody" if poly < 0.15 else "mixed"
    return role, {
        "attacks": len(events),
        "polyphonic_fraction": round(poly, 3),
        "mean_midi": round(sum(pitches) / len(pitches), 2),
    }


def arrangement_regions(occurrences, event_map):
    """Group adjacent related accompaniment while retaining every occurrence."""
    regions = []
    last = None
    for o in sorted(occurrences, key=lambda x: (x["track_id"], x["start"])):
        previous = regions[-1] if regions else None
        same = previous and previous["track_id"] == o["track_id"]
        join = same and previous["family_ids"][-1] == o["family_id"]
        if same and not join and last:
            a = slice_events(event_map[o["track_id"]], last["start"], last["end"])
            b = slice_events(event_map[o["track_id"]], o["start"], o["end"])

            def poly(es):
                return sum(len(e["notes"]) > 1 for e in es) / max(1, len(es))

            similarity = compare(a, b)
            join = (
                min(poly(a), poly(b)) >= 0.5
                and similarity
                and similarity["rhythm_similarity"] >= 0.65
            )
        if join and not any(
            last["end"] <= e["tick"] < o["start"] for e in event_map[o["track_id"]]
        ):
            previous["end"] = o["end"]
            previous["occurrence_ids"].append(o["id"])
            if o["family_id"] not in previous["family_ids"]:
                previous["family_ids"].append(o["family_id"])
        else:
            regions.append(
                {
                    "id": f"region-{len(regions) + 1}",
                    "track_id": o["track_id"],
                    "family_ids": [o["family_id"]],
                    "start": o["start"],
                    "end": o["end"],
                    "occurrence_ids": [o["id"]],
                    "basis": "Adjacent family or similar chordal rhythm",
                }
            )
        last = o
    return regions


def analyze(path: Path, track_ids=None, audio: Path | None = None):
    timings = {}
    t = perf_counter()
    score = parse_score(path, analysis_mode=True)
    timings["parse_seconds"] = round(perf_counter() - t, 4)
    t = perf_counter()
    tracks = [
        tr
        for tr in score["tracks"]
        if (str(tr["id"]) in set(map(str, track_ids)) if track_ids is not None else is_guitar(tr))
    ]
    if not tracks:
        raise ValueError("No guitar tracks selected")
    total = sum(h["length_ticks"] for h in score["headers"])
    event_map = {str(tr["id"]): attacks(tr, score["headers"]) for tr in tracks}
    sections = section_candidates(score["headers"], tracks, total)
    for i, section in enumerate(sections):
        section["id"] = f"section-{i + 1}"
    roles = []
    for section in sections:
        for track in tracks:
            tid = str(track["id"])
            ev = [e for e in event_map[tid] if section["start"] <= e["tick"] < section["end"]]
            role, evidence = role_candidate(ev)
            roles.append(
                {
                    "section_id": section["id"],
                    "track_id": tid,
                    "role": role,
                    "evidence": evidence,
                    "status": "estimate",
                }
            )
    occurrences = []
    for track in tracks:
        tid = str(track["id"])
        track_role, _ = role_candidate(event_map[tid])
        for start, end in segment_track(event_map[tid], score["headers"], sections, track_role):
            refs = sorted(
                {
                    ref
                    for e in event_map[tid]
                    if start <= e["tick"] < end
                    for n in e["notes"]
                    for ref in n["refs"]
                }
            )
            occurrences.append(
                {
                    "id": f"occurrence-{len(occurrences) + 1}",
                    "track_id": tid,
                    "start": start,
                    "end": end,
                    "event_ids": refs,
                    "segmentation_basis": {
                        "track_role_estimate": track_role,
                        "method": "Repeated pitch and rhythm sequences or gaps in attacks",
                    },
                    "section_ids": [
                        s["id"] for s in sections if start < s["end"] and s["start"] < end
                    ],
                }
            )
    timings["segmentation_seconds"] = round(perf_counter() - t, 4)
    t = perf_counter()
    families = families_for(occurrences, event_map)
    timings["similarity_seconds"] = round(perf_counter() - t, 4)
    regions = arrangement_regions(occurrences, event_map)
    normalized = [{**tr, "id": str(tr["id"])} for tr in tracks]
    other_tracks = [
        {**tr, "id": str(tr["id"])}
        for tr in score["tracks"]
        if str(tr["id"]) not in {t["id"] for t in normalized}
    ]
    audio_evidence = None
    if audio is not None:
        from .audio_evidence import audio_candidates

        t = perf_counter()
        audio_evidence = audio_candidates(audio)
        timings["audio_seconds"] = round(perf_counter() - t, 4)
    return {
        "schema_version": "music-analysis/1.0",
        "algorithm_version": "1.0",
        "source": {
            "name": path.name,
            "sha256": score["score_sha256"],
            "coordinate_space": "written_score_ticks",
            "ticks_per_quarter": score["ticks_per_quarter"],
        },
        "duration_ticks": total,
        "tempo": score["tempo"],
        "tempo_events": score["tempo_events"],
        "headers": score["headers"],
        "playback_visits": score["playback_visits"],
        "repeat_warning": score["repeat_warning"],
        "tracks": normalized,
        "other_source_tracks": other_tracks,
        "audio_evidence": audio_evidence,
        "sections": sections,
        "roles": roles,
        "occurrences": occurrences,
        "families": families,
        "arrangement_regions": regions,
        "review": {
            "status": "pending",
            "unresolved": ["Musical boundaries and roles require analyst review."],
        },
        "usage": {
            "stages": timings,
            "model": None,
            "input_tokens": 0,
            "output_tokens": 0,
            "model_calls": 0,
        },
    }
