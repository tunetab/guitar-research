import pytest

from guitar_lab.analysis.ear import project_hint, project_right_hand, rhythm_theory


def test_right_hand_groups_and_teaching_provenance():
    notes = [
        {
            "start_tick": 0,
            "duration_ticks": 120,
            "string": 6,
            "fret": 0,
            "type": "normal",
            "techniques": [],
        },
        {
            "start_tick": 0,
            "duration_ticks": 120,
            "string": 5,
            "fret": 2,
            "type": "normal",
            "techniques": ["palmMute"],
        },
        {
            "start_tick": 240,
            "duration_ticks": 120,
            "string": 4,
            "fret": 0,
            "type": "dead",
            "techniques": [],
        },
        {
            "start_tick": 360,
            "duration_ticks": 120,
            "string": 3,
            "fret": 3,
            "type": "normal",
            "techniques": ["ghostNote"],
        },
    ]
    pattern = project_right_hand(notes, [64, 59, 55, 50, 45, 40], 0, 480, 480)
    assert pattern["direction_provenance"] == "teacher_suggestion"
    assert [a["tick"] for a in pattern["attacks"]] == [0, 240, 360]
    assert pattern["attacks"][0]["strings"][0]["state"] == "muted"
    assert pattern["attacks"][0]["strings"][1]["open"]
    assert pattern["attacks"][1]["suggested_direction"] == "down"
    assert pattern["attacks"][2]["suggested_direction"] == "up"
    assert pattern["attacks"][2]["strings"][0]["state"] == "ghost"
    assert "Восьмая" in rhythm_theory(pattern)["explanation"]


def test_right_hand_shapes_are_unique_and_do_not_encode_single_note_sequence():
    notes = [
        {
            "start_tick": tick,
            "duration_ticks": 120,
            "string": string,
            "fret": fret,
            "midi": midi,
            "type": "normal",
            "techniques": [],
        }
        for tick in (0, 240)
        for string, fret, midi in ((6, 5, 45), (5, 7, 52))
    ]
    notes.append(
        {
            "start_tick": 120,
            "duration_ticks": 120,
            "string": 6,
            "fret": 5,
            "midi": 45,
            "type": "normal",
            "techniques": [],
        }
    )
    result = project_right_hand(notes, [64, 59, 55, 50, 45, 40], 0, 360, 480)
    assert len(result["shapes"]) == 1
    assert result["shapes"][0]["root_midi"] == 45
    assert [a["shape_id"] for a in result["attacks"]] == ["shape-1", None, "shape-1"]


def fragment():
    return {
        "duration_ticks": 960,
        "tuning_midi": [64, 59, 55, 50, 45, 40],
        "events": [
            {
                "start_tick": 0,
                "duration_ticks": 240,
                "string": 6,
                "fret": 5,
                "midi": 45,
                "type": "normal",
            },
            {
                "start_tick": 0,
                "duration_ticks": 120,
                "string": 5,
                "fret": 2,
                "midi": 47,
                "type": "dead",
            },
            {
                "start_tick": 240,
                "duration_ticks": 240,
                "string": 6,
                "fret": 5,
                "midi": 45,
                "type": "tie",
            },
            {
                "start_tick": 480,
                "duration_ticks": 240,
                "string": 5,
                "fret": 0,
                "midi": 45,
                "type": "normal",
            },
        ],
    }


def hint(request):
    return {
        "id": "test",
        "type": request["type"],
        "title": "Test",
        "explanation": "Test",
        "action": "Test",
        "request": request,
    }


def test_snapshot_excludes_dead_ties_and_checks_tuning():
    result = project_hint(
        hint({"type": "snapshot", "start_tick": 0, "end_tick": 960, "root_midi": 45}), fragment()
    )
    assert result["snapshot"] == {
        "positions": [
            {"string": 5, "fret": 0, "midi": 45, "role": "root"},
            {"string": 6, "fret": 5, "midi": 45, "role": "root"},
        ],
        "root_midi": 45,
    }
    source = fragment()
    source["events"][0]["midi"] = 46
    with pytest.raises(ValueError):
        project_hint(hint({"type": "snapshot", "tick": 0}), source)


def test_rhythm_includes_dead_attacks_but_excludes_ties_and_clips():
    result = project_hint(hint({"type": "rhythm", "start_tick": 0, "end_tick": 600}), fragment())
    assert result["rhythm"] == {
        "duration_ticks": 600,
        "attacks": [{"tick": 0, "duration_ticks": 240}, {"tick": 480, "duration_ticks": 120}],
    }


def test_invalid_regions_and_root_are_rejected():
    for request in (
        {"type": "snapshot", "tick": 240},
        {"type": "snapshot", "tick": 0, "root_midi": 50},
        {"type": "rhythm", "start_tick": 0, "end_tick": 961},
    ):
        with pytest.raises(ValueError):
            project_hint(hint(request), fragment())


def test_snapshot_modes_disclose_only_bounded_relevant_positions():
    source = fragment()
    source["events"].append(
        {
            "start_tick": 720,
            "duration_ticks": 120,
            "string": 4,
            "fret": 2,
            "midi": 52,
            "type": "normal",
            "techniques": ["bend"],
        }
    )
    for mode, count in (
        ("anchor", 1),
        ("direction", 2),
        ("key_notes", 2),
        ("technique", 1),
        ("region", 3),
    ):
        result = project_hint(
            hint({"type": "snapshot", "kind": mode, "start_tick": 0, "end_tick": 960}), source
        )
        assert len(result["snapshot"]["positions"]) == count
    result = project_hint(
        hint({"type": "snapshot", "kind": "technique", "start_tick": 0, "end_tick": 960}), source
    )
    assert result["snapshot"]["positions"][0]["midi"] == 52


def test_scale_coverage_and_theory_are_derived():
    request = {
        "type": "scale",
        "root_midi": 45,
        "pitch_classes": [9, 11, 1, 4, 6],
        "fret_min": 0,
        "fret_max": 12,
    }
    authored = hint(request)
    authored["theory"] = {"title": "Scale", "explanation": "Example"}
    result = project_hint(authored, fragment())
    assert result["scale"]["coverage"] == {"covered_midi": [45], "uncovered_midi": []}
    assert result["theory"]["positions"] == result["scale"]["positions"]
    for p in result["scale"]["positions"]:
        assert p["midi"] == fragment()["tuning_midi"][p["string"] - 1] + p["fret"]
        assert p["midi"] % 12 in request["pitch_classes"]


def test_public_and_local_ear_routes_and_incomplete_source(tmp_path, monkeypatch):
    import json

    from fastapi.testclient import TestClient

    from guitar_lab.analysis import ear, ear_scenarios
    from guitar_lab.main import app
    from guitar_lab.public_demo import app as public_app

    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(tmp_path))
    (tmp_path / "analysis").mkdir()
    ids = ["riff", "rhythm", "solo-a", "solo-b"]
    sources = [{**fragment(), "id": key, "ticks_per_quarter": 960} for key in ids]
    path = tmp_path / "analysis/fragment-catalog.json"
    path.write_text(json.dumps({"fragments": sources}))
    monkeypatch.setattr(ear, "learning_catalog", lambda: {"fragments": [{"id": k} for k in ids]})
    monkeypatch.setattr(ear, "explore_lesson", lambda: {})
    monkeypatch.setattr(
        ear_scenarios,
        "EAR_FRAGMENTS",
        [
            {
                "id": k,
                "objective": "Test",
                "instruction": "Test",
                "self_assessment": ["Test"],
                "parts": [
                    {
                        "id": "part",
                        "title": "Part",
                        "start_tick": 0,
                        "end_tick": 960,
                        "instruction": "Test",
                        "hints": [hint({"type": "snapshot", "kind": "anchor", "tick": 0})],
                    }
                ],
            }
            for k in ids
        ],
    )
    for application in (app, public_app):
        response = TestClient(application).get("/api/learning/ear")
        assert response.status_code == 200
        data = response.json()
        assert [f["id"] for f in data["fragments"]] == ids
        assert data["fragments"][0]["tuning_midi"] == fragment()["tuning_midi"]
        assert len(data["fragments"][0]["parts"][0]["hints"][0]["snapshot"]["positions"]) == 1
    sources[0]["events_truncated"] = True
    path.write_text(json.dumps({"fragments": sources}))
    assert TestClient(public_app).get("/api/learning/ear").status_code == 503
