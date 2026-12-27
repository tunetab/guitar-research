from copy import deepcopy

import pytest

from guitar_lab.analysis.improvisation_workshop import workshop_contract


def fixture():
    analysis = {
        "boards": [{"positions": [{"string": 1, "fret": 2, "midi": 66}]}],
        "shapes": [{"strings": [{"string": 1, "fret": 2}]}],
        "theory": "Compare the sound.",
    }
    blocks = {
        "new": {"id": "new", "track_id": "g", "kind": "riff", "needs_study": True,
                "analysis": analysis, "fragment_id": None},
        "rest": {"id": "rest", "track_id": "g", "kind": "rest", "needs_study": False,
                 "analysis": None, "fragment_id": None},
    }
    return {
        "blocks": blocks,
        "lanes": [{"track_id": "g", "items": [
            {"block_id": "new", "coverage": "unlearned", "start_tick": 0, "end_tick": 4},
            {"block_id": "rest", "coverage": "rest", "start_tick": 4, "end_tick": 8},
        ]}],
    }


def test_workshop_adds_tools_without_mutating_lesson():
    lesson = fixture()
    before = deepcopy(lesson)
    context = {"tracks": [{"id": "g", "tuning": [64]}]}
    result = workshop_contract(lesson, context)
    assert lesson == before
    assert result["blocks"]["new"]["analysis"]["shapes"][0]["positions"][0]["midi"] == 66
    assert result["blocks"]["new"]["workshop"]["ear"]["action"]
    assert [v["action"] for v in result["performance_plan"]] == ["choose", "silence"]
    assert "workshop" not in result["blocks"]["rest"]


def test_rejects_invalid_fretboard_pitch():
    with pytest.raises(ValueError, match="fretboard"):
        workshop_contract(fixture(), {"tracks": [{"id": "g", "tuning": [60]}]})
