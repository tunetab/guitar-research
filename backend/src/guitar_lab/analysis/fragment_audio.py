"""Serve only manually verified excerpts for the current source pair."""
import hashlib
import math

from fastapi import HTTPException

from ..storage import read_json, research_root
from .catalog import FRAGMENT_IDS


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def score_reference(fragment):
    return {key: fragment.get(key) for key in ("source_track_id", "measure_start", "measure_end")}


def verified_excerpts():
    root = research_root()
    manifest = root / "clips" / "verified-manifest.json"
    if not manifest.is_file():
        return {}
    data = read_json(manifest)
    score, audio = root / "sources/guitar.gp3", root / "sources/original.mp3"
    catalog = root / "analysis/fragment-catalog.json"
    if not all(p.is_file() for p in (score, audio, catalog)):
        return {}
    if data.get("schema_version") != "verified-excerpts-1" or any(
        data.get(key) != file_hash(path)
        for key, path in (("score_sha256", score), ("audio_sha256", audio),
                          ("catalog_sha256", catalog))
    ):
        return {}
    fragments = {f["id"]: f for f in read_json(catalog).get("fragments", [])}
    result = {}
    for key, entry in data.get("clips", {}).items():
        if key not in FRAGMENT_IDS or key not in fragments or not isinstance(entry, dict):
            continue
        start, end = entry.get("start_seconds"), entry.get("end_seconds")
        path = root / "clips" / f"verified-{key}.wav"
        if (entry.get("status") != "manually_verified" or not entry.get("evidence")
            or not isinstance(start, (int, float)) or not isinstance(end, (int, float))
            or not math.isfinite(start) or not math.isfinite(end)
            or not 0 <= start < end <= 3600 or end - start > 120
            or entry.get("score_range") != score_reference(fragments[key])
            or not path.is_file() or entry.get("sha256") != file_hash(path)):
            continue
        result[key] = {"start_seconds": start, "end_seconds": end}
    return result


def verified_clip_path(fragment_id):
    if fragment_id not in verified_excerpts():
        raise HTTPException(404, "Verified excerpt unavailable")
    return research_root() / "clips" / f"verified-{fragment_id}.wav"
