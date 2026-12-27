import json
from pathlib import Path

import pytest

from guitar_lab.analysis.improvisation import improvisation_lesson
from guitar_lab.analysis.improvisation_families import (
    apply_family_interpretation,
    compare_events,
    family_lesson,
    validate_families,
)

ROOT = Path(__file__).resolve().parents[2] / "workspace/living-loving-maid"


def test_comparison_distinguishes_position_and_transposition():
    def event(t, string, fret, midi):
        return (t, 120, ((string, fret, midi, "normal", (), 120),))

    base = ([event(0, 6, 5, 45), event(120, 6, 7, 47)], 240)
    assert compare_events(base, base)["exact"]
    position = ([event(0, 5, 0, 45), event(120, 5, 2, 47)], 240)
    assert not compare_events(base, position)["exact"]
    assert compare_events(base, position)["changes"][0]["kind"] == "position"
    shifted = ([event(0, 6, 7, 47), event(120, 6, 9, 49)], 240)
    assert compare_events(base, shifted)["changes"][0]["kind"] == "transpose"


def test_family_lesson_preserves_visits_and_references(monkeypatch):
    analysis = ROOT / "analysis"
    if not (analysis / "improvisation-context.json").is_file():
        pytest.skip("Local research material unavailable")
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(ROOT))
    context = json.loads((analysis / "improvisation-context.json").read_text())
    catalog = json.loads((analysis / "fragment-catalog.json").read_text())
    lesson = family_lesson(improvisation_lesson(), context, catalog)
    validate_families(lesson, {f["id"]: f for f in catalog["fragments"]})
    assert lesson["counts"]["variations"] > 0
    assert lesson["counts"]["repeated_visits"] > 0
    for m in lesson["materials"].values():
        assert bool(m["tab"]) == m["covered"]
        instruction = m["instruction"]
        if m["kind"] == "rest":
            assert instruction == {"type": "rest"}
        elif m["covered"]:
            assert instruction == {"type": "practice", "practice_id": m["practice_id"]}
            assert lesson["families"][m["family_id"]]["tools"] is None
        elif m["base_id"]:
            assert instruction["type"] == "variation"
            assert "theory" not in instruction["components"]
        else:
            assert instruction["type"] == "new"
        if m["base_id"]:
            assert m["changes"]
    new_family = next(f for f in lesson["families"].values()
                      if lesson["materials"][f["base_id"]]["instruction"]["type"] == "new")
    updated = apply_family_interpretation(lesson, {
        "families": [{"id": new_family["id"], "explanation": "Пример",
                      "action": "Послушай", "components": ["rhythm"]}],
        "variations": [],
    })
    assert updated["materials"][new_family["base_id"]]["instruction"]["components"] == ["rhythm"]
    with pytest.raises(ValueError, match="Unknown"):
        apply_family_interpretation(lesson, {
            "families": [{"id": "missing", "explanation": "x", "action": "y"}],
            "variations": [],
        })
