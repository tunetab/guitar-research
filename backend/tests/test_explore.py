import hashlib
import json

from fastapi.testclient import TestClient

from guitar_lab.analysis import explore
from guitar_lab.analysis.explore import BOUNDARIES, MEASURE_LENGTHS, span
from guitar_lab.main import app
from guitar_lab.public_demo import app as public_app


def prepare_catalog(tmp_path, monkeypatch):
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources/guitar.gp3").write_bytes(b"test score")
    digest = hashlib.sha256(b"test score").hexdigest()
    monkeypatch.setattr(explore, "SCORE_SHA256", digest)
    (tmp_path / "analysis").mkdir()
    fragments = []
    for key, track, measure in (
        ("riff", "2", 1),
        ("rhythm", "2", 2),
        ("solo-a", "3", 10),
        ("solo-b", "3", 11),
    ):
        fragments.append(
            {
                "id": key,
                "source_track_id": track,
                "measure_start": measure,
                "measure_end": measure,
                "duration_ticks": MEASURE_LENGTHS[measure - 1],
                "events_truncated": False,
                "events": [{"string": 1}],
            }
        )
    path = tmp_path / "analysis/fragment-catalog.json"
    path.write_text(
        json.dumps(
            {"schema_version": "fragment-catalog-1", "score_sha256": digest, "fragments": fragments}
        )
    )
    return path


def test_explore_contract_and_references(tmp_path, monkeypatch):
    prepare_catalog(tmp_path, monkeypatch)
    for application in (app, public_app):
        response = TestClient(application).get("/api/learning/explore")
        assert response.status_code == 200
        data = response.json()
        assert data["alignment"]["status"] == "unverified"
        assert data["score_duration_ticks"] == BOUNDARIES[-1]
        sections = data["sections"]
        assert sections[0]["start_tick"] == 0
        assert sections[-1]["end_tick"] == BOUNDARIES[-1]
        assert all(
            a["end_tick"] == b["start_tick"] for a, b in zip(sections, sections[1:], strict=False)
        )
        section_ids = {s["id"] for s in sections}
        part_ids = {p["id"] for p in data["guitar_parts"]}
        fragments = {f["id"]: f for f in data["fragments"]}
        assert len(fragments) == len(data["fragments"])
        for fragment in fragments.values():
            assert set(fragment["section_ids"]) <= section_ids
            assert set(fragment["guitar_part_ids"]) <= part_ids
            for occurrence in fragment["occurrences"]:
                assert 0 <= occurrence["start_tick"] < occurrence["end_tick"] <= BOUNDARIES[-1]
                assert occurrence["audio_range"] is None
        assert len(fragments["rhythm"]["occurrences"]) == 1  # Unrecognized test score
        exercises = data["curriculum"]["exercises"]
        assert all(e["fragment_id"] in fragments and e["required"] for e in exercises)
        assert len({e["order"] for e in exercises}) == len(exercises)


def test_explore_rejects_stale_or_truncated_catalog(tmp_path, monkeypatch):
    path = prepare_catalog(tmp_path, monkeypatch)
    data = json.loads(path.read_text())
    data["fragments"][0]["events_truncated"] = True
    path.write_text(json.dumps(data))
    result = TestClient(public_app).get("/api/learning/explore")
    assert result.status_code == 200
    assert result.json()["fragments"][0]["audio_asset"]["status"] == "unavailable"
    (tmp_path / "sources/guitar.gp3").write_bytes(b"different score")
    assert TestClient(public_app).get("/api/learning/explore").status_code == 503


def test_explore_without_preview_catalog(tmp_path, monkeypatch):
    path = prepare_catalog(tmp_path, monkeypatch)
    path.unlink()
    result = TestClient(public_app).get("/api/learning/explore")
    assert result.status_code == 200
    assert all(f["audio_asset"]["status"] == "unavailable" for f in result.json()["fragments"])


def test_explore_accepts_partial_and_multiple_measures(tmp_path, monkeypatch):
    path = prepare_catalog(tmp_path, monkeypatch)
    data = json.loads(path.read_text())
    bounds = span(1, 2, 100, 500)
    data["fragments"][0].update(
        measure_end=2, score_range=bounds, duration_ticks=bounds["end_tick"] - bounds["start_tick"]
    )
    path.write_text(json.dumps(data))
    response = TestClient(public_app).get("/api/learning/explore")
    assert response.status_code == 200
    assert response.json()["fragments"][0]["occurrences"][0] == bounds
