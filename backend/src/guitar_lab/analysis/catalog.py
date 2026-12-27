"""Read the prepared, bounded teaching catalog without exposing source paths."""

import hashlib

from fastapi import HTTPException

from ..storage import read_json, research_root

FRAGMENT_IDS = {"riff", "rhythm", "solo-a", "solo-b"}
NOTE_FIELDS = (
    "measure",
    "voice",
    "beat_index",
    "start_tick",
    "duration_ticks",
    "string",
    "fret",
    "midi",
    "type",
    "techniques",
)
FRAGMENT_FIELDS = (
    "id",
    "label",
    "role",
    "source_track_id",
    "source_track_name",
    "measure_start",
    "measure_end",
    "tempo_bpm",
    "ticks_per_quarter",
    "selection_evidence",
    "events_truncated",
    "duration_ticks",
    "audio_bounds",
    "score_range",
)


def learning_catalog() -> dict:
    data = read_json(research_root() / "analysis" / "fragment-catalog.json")
    if data.get("schema_version") != "fragment-catalog-1":
        raise HTTPException(500, "Unsupported fragment catalog")
    manifest_path = research_root() / "clips" / "manifest.json"
    clips = {}
    if manifest_path.is_file():
        manifest = read_json(manifest_path)
        digest = hashlib.sha256(
            (research_root() / "analysis" / "fragment-catalog.json").read_bytes()
        ).hexdigest()
        if manifest.get("catalog_sha256") == digest:
            clips = manifest.get("clips", {})
    fragments = []
    for source in data.get("fragments", []):
        if source.get("id") not in FRAGMENT_IDS:
            continue
        fragment = {key: source[key] for key in FRAGMENT_FIELDS if key in source}
        fragment["events"] = [
            {key: note[key] for key in NOTE_FIELDS if key in note} for note in source["events"]
        ]
        fragment["accompaniment"] = [
            {
                "source_track_id": track["source_track_id"],
                "percussion": track["percussion"],
                "events": [
                    {key: note[key] for key in NOTE_FIELDS if key in note}
                    for note in track["events"]
                ],
            }
            for track in source.get("accompaniment", [])[:4]
        ]
        clip = clips.get(source["id"])
        if clip and clip.get("status") == "unverified_candidate":
            fragment["audio_bounds"] = {
                "start_seconds": clip["start_seconds"],
                "end_seconds": clip["end_seconds"],
            }
        fragments.append(fragment)
    return {"schema_version": "fragment-catalog-1", "fragments": fragments}


def learning_clip_path(fragment_id: str):
    if fragment_id not in FRAGMENT_IDS:
        raise HTTPException(404, "Unknown fragment")
    root = research_root() / "clips"
    manifest = read_json(root / "manifest.json")
    digest = hashlib.sha256(
        (research_root() / "analysis" / "fragment-catalog.json").read_bytes()
    ).hexdigest()
    if manifest.get("catalog_sha256") != digest:
        raise HTTPException(404, "Clip catalog is out of date")
    clip = manifest.get("clips", {}).get(fragment_id)
    if not clip or clip.get("status") != "unverified_candidate":
        raise HTTPException(404, "Clip unavailable")
    # Never accept a file path from the request or manifest.
    path = root / f"{fragment_id}.wav"
    if not path.is_file():
        raise HTTPException(404, "Clip unavailable")
    return path
