import json

import pytest
from fastapi import HTTPException

from guitar_lab.analysis.fragment_audio import file_hash, verified_clip_path, verified_excerpts


def test_verified_excerpts_require_matching_sources_and_clip(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    for directory in ("sources", "analysis", "clips"):
        (tmp_path / directory).mkdir()
    score = tmp_path / "sources/guitar.gp3"
    audio = tmp_path / "sources/original.mp3"
    catalog = tmp_path / "analysis/fragment-catalog.json"
    clip = tmp_path / "clips/verified-riff.wav"
    score.write_bytes(b"score")
    audio.write_bytes(b"audio")
    clip.write_bytes(b"clip")
    ref = {"source_track_id": "2", "measure_start": 1, "measure_end": 1}
    catalog.write_text(json.dumps({"fragments": [{"id": "riff", **ref}]}))
    manifest = {
        "schema_version": "verified-excerpts-1",
        "score_sha256": file_hash(score), "audio_sha256": file_hash(audio),
        "catalog_sha256": file_hash(catalog),
        "clips": {"riff": {"status": "manually_verified", "evidence": "manual review",
                           "score_range": ref, "start_seconds": 1, "end_seconds": 3,
                           "sha256": file_hash(clip)}},
    }
    (tmp_path / "clips/verified-manifest.json").write_text(json.dumps(manifest))
    assert verified_excerpts()["riff"]["start_seconds"] == 1
    assert verified_clip_path("riff") == clip
    audio.write_bytes(b"changed")
    assert verified_excerpts() == {}
    with pytest.raises(HTTPException) as exc:
        verified_clip_path("../original")
    assert exc.value.status_code == 404
