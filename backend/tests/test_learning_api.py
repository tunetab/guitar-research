import json

from fastapi.testclient import TestClient

from guitar_lab.main import app

client = TestClient(app)


def test_learning_track_and_audio_are_sanitized(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    monkeypatch.delenv("GUITAR_LAB_RESEARCH_AUDIO", raising=False)
    (tmp_path / "analysis").mkdir()
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "audio.mp3").write_bytes(b"0123456789")
    (tmp_path / "track.json").write_text(
        json.dumps(
            {
                "id": "test",
                "title": "Synthetic",
                "artist": "Test",
                "sources": [{"type": "AUDIO", "storageKey": "sources/audio.mp3"}],
            }
        )
    )
    context = {
        "sources": [{"kind": "score", "path": "/private/source.gp3"}],
        "facts": {
            "score": {
                "measure_count": 4,
                "tracks": [
                    {"id": "2", "name": "Guitar", "percussion": False, "note_count": 300},
                    {"id": "3", "name": "Drums", "percussion": True},
                ],
            },
            "audio": {"duration_seconds": 10, "sample_rate": 44100},
        },
        "analysis": {"audio": {"waveform": [0.2, 0.8], "rms": 0.3}},
    }
    (tmp_path / "analysis" / "musical-context.json").write_text(json.dumps(context))
    assert client.get("/api/learning/track").json() == {
        "id": "test",
        "title": "Synthetic",
        "artist": "Test",
        "duration_seconds": 10,
        "waveform": [0.2, 0.8],
        "score_tracks": [{"id": "2", "name": "Guitar", "measures": 4}],
    }
    response = client.get("/api/learning/audio", headers={"Range": "bytes=2-5"})
    assert response.status_code == 206
    assert response.content == b"2345"
    assert response.headers["content-range"] == "bytes 2-5/10"


def test_learning_fragment_is_bounded_and_sanitized(tmp_path, monkeypatch):
    from guitar_lab.analysis import fragments

    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    (tmp_path / "analysis").mkdir()
    context = {
        "facts": {"score": {"tracks": [{"id": "2", "percussion": False}], "measure_count": 5}},
        "sources": [{"kind": "score", "path": "/private/source.gp3"}],
    }
    (tmp_path / "analysis" / "musical-context.json").write_text(json.dumps(context))
    monkeypatch.setattr(
        fragments,
        "read_fragment",
        lambda path, track, start, end: {
            "track_id": track,
            "measure_start": start,
            "measure_end": end,
            "notes": [],
            "truncated": False,
            "source_id": "score",
            "provenance": "source_fact",
        },
    )
    assert client.get("/api/learning/fragments/2/1/2").json() == {
        "track_id": "2",
        "measure_start": 1,
        "measure_end": 2,
        "notes": [],
        "truncated": False,
    }
    for path in ("2/1/3", "2/0/1", "2/5/6", "9/1/1"):
        assert client.get(f"/api/learning/fragments/{path}").status_code == 400


def test_drum_backing_uses_its_own_audio_and_analysis(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    (tmp_path / "analysis").mkdir()
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "drum-backing.mp3").write_bytes(b"drum-audio")
    (tmp_path / "sources" / "original.mp3").write_bytes(b"other-audio")
    (tmp_path / "track.json").write_text(
        json.dumps({"id": "test", "title": "Lesson", "artist": "Artist"})
    )
    (tmp_path / "analysis" / "drum-backing.json").write_text(
        json.dumps({
            "duration_seconds": 12,
            "waveform": [0.1, 0.4],
            "tempo_candidates": [{"bpm": 76, "relative_periodicity": 0.4}],
        })
    )
    context = client.get("/api/learning/backing-context").json()
    assert context["role"] == "drum_backing"
    assert context["duration_seconds"] == 12
    assert context["waveform"] == [0.1, 0.4]
    assert "sources" not in context
    response = client.get("/api/learning/backing", headers={"Range": "bytes=0-3"})
    assert response.status_code == 206
    assert response.content == b"drum"


def test_missing_drum_backing_does_not_fall_back_to_original(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "original.mp3").write_bytes(b"other-audio")
    assert client.get("/api/learning/backing").status_code == 404
