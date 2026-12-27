import hashlib
import json

from fastapi.testclient import TestClient

from guitar_lab.main import app
from guitar_lab.public_demo import app as public_app

client = TestClient(app)


def test_public_demo_has_no_research_or_source_routes():
    public = TestClient(public_app)
    assert public.get("/api/health").status_code == 200
    for path in ("/docs", "/openapi.json", "/api/tracks", "/sources/guitar.gp3",
                 "/api/research/track", "/workspace/analysis/musical-context.json"):
        assert public.get(path).status_code == 404


def test_full_track_uses_fixed_source_and_supports_range(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources/original.mp3").write_bytes(b"0123456789")
    (tmp_path / "sources/drum-backing.mp3").write_bytes(b"other")
    response = client.get("/api/learning/track-audio", headers={"Range": "bytes=2-5"})
    assert response.status_code == 206
    assert response.content == b"2345"
    assert response.headers["content-range"] == "bytes 2-5/10"


def test_catalog_is_bounded_and_clip_is_range_enabled(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    (tmp_path / "analysis").mkdir()
    (tmp_path / "clips").mkdir()
    catalog = {
        "schema_version": "fragment-catalog-1",
        "source_path": "/private/source.gp3",
        "fragments": [{
            "id": "riff", "events": [{"string": 5, "fret": 0, "private": "hidden"}],
            "accompaniment": [], "internal": "hidden",
        }, {"id": "other", "events": []}],
    }
    data = json.dumps(catalog).encode()
    (tmp_path / "analysis/fragment-catalog.json").write_bytes(data)
    manifest = {
        "catalog_sha256": hashlib.sha256(data).hexdigest(),
        "clips": {"riff": {"status": "unverified_candidate",
                           "start_seconds": 2, "end_seconds": 4}},
    }
    (tmp_path / "clips/manifest.json").write_text(json.dumps(manifest))
    (tmp_path / "clips/riff.wav").write_bytes(b"0123456789")
    response = client.get("/api/learning/catalog").json()
    assert len(response["fragments"]) == 1
    assert "private" not in json.dumps(response)
    assert response["fragments"][0]["audio_bounds"]["start_seconds"] == 2
    clip = client.get("/api/learning/clips/riff", headers={"Range": "bytes=2-5"})
    assert clip.status_code == 206
    assert clip.content == b"2345"
    assert client.get("/api/learning/clips/other").status_code == 404
    (tmp_path / "analysis/fragment-catalog.json").write_text(json.dumps(catalog) + " ")
    assert client.get("/api/learning/clips/riff").status_code == 404
    assert client.get("/api/learning/catalog").json()["fragments"][0].get("audio_bounds") is None
