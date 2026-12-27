import json

from fastapi.testclient import TestClient

from guitar_lab.main import app

client = TestClient(app)


def test_demo_contracts():
    assert client.get("/api/health").json() == {"status": "ok"}
    track = client.get("/api/demo/track").json()
    run = client.get("/api/demo/run").json()
    events = client.get("/api/demo/events").json()
    lesson = client.get("/api/demo/lesson").json()
    assert run["trackId"] == track["id"] == lesson["trackId"]
    assert all(event["runId"] == run["id"] for event in events)
    assert lesson["analysisRunId"] == run["id"]
    assert len(lesson["sections"]) == 5
    assert run["metrics"]["estimatedCostUsd"] is None
    assert "/api/demo/lesson" in client.get("/openapi.json").json()["paths"]


def test_local_upload(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_STORAGE_DIR", str(tmp_path))
    response = client.post("/api/tracks", json={"title": "Local", "artist": "Test"})
    assert response.status_code == 201
    track_id = response.json()["id"]
    response = client.post(
        f"/api/tracks/{track_id}/sources",
        data={"type": "AUDIO"},
        files={"file": ("sample.mp3", b"sample", "audio/mpeg")},
    )
    assert response.status_code == 201
    source = response.json()["sources"][0]
    assert (tmp_path / source["storageKey"]).read_bytes() == b"sample"
    assert client.get(f"/api/tracks/{track_id}").json() == response.json()


def test_research_reads_local_artifacts(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_RUN_ID", "test-run")
    monkeypatch.delenv("GUITAR_LAB_RESEARCH_AUDIO", raising=False)
    assert client.get("/api/research/context").status_code == 404
    analysis = tmp_path / "analysis"
    analysis.mkdir()
    (analysis / "musical-context.json").write_text(json.dumps({"example": True}))
    assert client.get("/api/research/context").json() == {"example": True}
    (tmp_path / "track.json").write_text(
        json.dumps({"sources": [{"type": "AUDIO", "storageKey": "../outside.mp3"}]})
    )
    assert client.get("/api/research/audio").status_code == 400


def test_research_fragment_bounds(tmp_path, monkeypatch):
    from guitar_lab.analysis import fragments

    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    analysis = tmp_path / "analysis"
    analysis.mkdir()
    context = {
        "facts": {"score": {"tracks": [{"id": "2", "percussion": False}], "measure_count": 5}},
        "sources": [{"kind": "score", "path": "local.gp3"}],
    }
    (analysis / "musical-context.json").write_text(json.dumps(context))
    monkeypatch.setattr(
        fragments,
        "read_fragment",
        lambda path, track, start, end: {
            "track_id": track,
            "measure_start": start,
            "measure_end": end,
        },
    )
    assert client.get("/api/research/fragments/2/1/2").json()["measure_end"] == 2
    assert client.get("/api/research/fragments/2/1/3").status_code == 400
    assert client.get("/api/research/fragments/2/5/6").status_code == 400
    assert client.get("/api/research/fragments/9/1/1").status_code == 400
