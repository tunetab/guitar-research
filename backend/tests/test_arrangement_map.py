import json
from pathlib import Path

from guitar_lab.analysis.explore import BOUNDARIES, arrangement_data


def test_arrangement_covers_both_guitars_and_reuses_patterns():
    fixture = Path(__file__).parents[1] / "src/guitar_lab/analysis/guitar-arrangement.json"
    data = json.loads(fixture.read_text())
    patterns = {p["id"]: p for p in data["patterns"]}
    assert len(data["parts"]) == 2
    for part in data["parts"]:
        occurrences = part["occurrences"]
        assert occurrences[0]["start_tick"] == 0
        assert occurrences[-1]["end_tick"] == BOUNDARIES[-1]
        assert all(a["end_tick"] == b["start_tick"]
                   for a, b in zip(occurrences, occurrences[1:], strict=False))
        ids = [o["pattern_id"] for o in occurrences if o["state"] == "pattern"]
        assert len(set(ids)) < len(ids)
        assert any(o["state"] == "rest" for o in occurrences)
        assert all(patterns[key]["part_id"] == part["id"] for key in ids)
    assert all(not p["variation_of"] or p["variation_of"] in patterns for p in patterns.values())


def test_unrecognized_score_is_unknown_not_silence(tmp_path):
    score = tmp_path / "guitar.gp3"
    score.write_bytes(b"unknown")
    data = arrangement_data(score)
    assert data["patterns"] == []
    assert all(p["occurrences"][0]["state"] == "unknown" for p in data["parts"])
