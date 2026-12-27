import json
from collections import Counter
from pathlib import Path

import pytest

from guitar_lab.analysis.improvisation import (
    build_improvisation,
    chord_name,
    improvisation_lesson,
    scale_options,
)

ROOT = Path(__file__).resolve().parents[2] / "workspace/living-loving-maid"


@pytest.fixture
def lesson(monkeypatch):
    if not (ROOT / "analysis/improvisation-context.json").is_file():
        pytest.skip("Prepared local score is unavailable")
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(ROOT))
    return improvisation_lesson()


def test_coverage_and_grouping(lesson):
    assert lesson["schema_version"] == "improvisation-2"
    assert len(lesson["lanes"]) == 2
    blocks = lesson["blocks"]
    assert any(len(b["measures"]) > 1 for b in blocks.values())
    assert any(b["coverage"] == "related" and b["needs_study"] for b in blocks.values())
    assert any(b["coverage"] == "unlearned" and b["needs_study"] for b in blocks.values())
    assert any(b["kind"] == "rest" for b in blocks.values())
    for b in blocks.values():
        if b["coverage"] in ("selected", "repeat", "rest"):
            assert not b["needs_study"] and b["analysis"] is None
        if b["coverage"] == "related":
            assert b["fragment_id"]
    for lane in lesson["lanes"]:
        assert lane["items"][0]["start_tick"] == 0
        assert lane["items"][-1]["end_tick"] == lesson["duration_ticks"]
        assert all(i["block_id"] in blocks for i in lane["items"])


def test_analysis_coordinates_and_positions(lesson):
    for b in lesson["blocks"].values():
        if not b["needs_study"]:
            continue
        a = b["analysis"]
        assert a["scales"] and a["boards"] and a["rhythm"]
        assert all(0 <= h["start"] < h["end"] <= a["duration_ticks"] for h in a["harmony"])
        assert all(0 <= e["tick"] < a["duration_ticks"] for e in a["rhythm"])
        for board in a["boards"]:
            assert board["range"][1] - board["range"][0] <= 8
            assert all(1 <= p["string"] <= 6 and 0 <= p["fret"] <= 24 for p in board["positions"])
        for e in a["preview"]["events"]:
            assert 0 <= e["start_tick"] < a["duration_ticks"]


def test_rejects_mismatched_provenance():
    with pytest.raises(ValueError, match="provenance"):
        build_improvisation({"score_sha256": "a"}, {"score_sha256": "b"})


def test_pitch_analysis():
    assert chord_name({9, 1, 4}, 45) == "A"
    scales = scale_options({9, 1, 4}, Counter({9: 10}), {9, 1, 4})
    assert scales and all(s["coverage"] >= 0.7 for s in scales)
    assert all(len(s["notes"]) == len(s["degrees"]) for s in scales)


def test_does_not_mutate_context(lesson):
    context = json.loads((ROOT / "analysis/improvisation-context.json").read_text())
    catalog = json.loads((ROOT / "analysis/fragment-catalog.json").read_text())
    before = json.dumps(context, sort_keys=True)
    build_improvisation(context, catalog)
    assert json.dumps(context, sort_keys=True) == before


def test_prepared_lesson_rejects_changed_inputs(tmp_path):
    import hashlib

    from guitar_lab.analysis.improvisation import prepared_improvisation

    files = {
        "improvisation-context.json": "{}",
        "fragment-catalog.json": "{}",
        "sync-assessment.json": "{}",
        "improvisation-lesson.json": '{"schema_version":"improvisation-2","blocks":{}}',
    }
    for name, content in files.items():
        (tmp_path / name).write_text(content)
    hashes = {name: hashlib.sha256(content.encode()).hexdigest() for name, content in files.items()}
    (tmp_path / "improvisation-lesson-manifest.json").write_text(json.dumps(hashes))
    assert prepared_improvisation(tmp_path)["schema_version"] == "improvisation-2"
    (tmp_path / "fragment-catalog.json").write_text('{"changed":true}')
    assert prepared_improvisation(tmp_path) is None


def test_prepared_pedagogy_is_served(monkeypatch):
    manifest = ROOT / "analysis/improvisation-lesson-manifest.json"
    if not manifest.is_file():
        pytest.skip("Reviewed local lesson is unavailable")
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(ROOT))
    lesson = improvisation_lesson()
    block = next(
        b for b in lesson["blocks"].values() if b["track_id"] == "3" and b["measures"] == [2]
    )
    assert "7-й лад" in block["analysis"]["guidance"]
    assert "ре-мажорное" in block["analysis"]["theory"]
