import json

import pytest
from fastapi.testclient import TestClient

from guitar_lab.generation.config import AstraConfig
from guitar_lab.generation.orchestrator import LessonGenerationOrchestrator
from guitar_lab.generation.validation import validate_score


def score_fixture():
    note = {
        "string": 1,
        "fret": 0,
        "midi": 64,
        "type": "normal",
        "duration_ticks": 960,
        "effects": [],
        "pitch": "E4",
    }
    measure = {
        "measure": 1,
        "length_ticks": 3840,
        "events": [{"tick": 0, "voice": 0, "duration_ticks": 960, "notes": [note]}],
    }
    return {
        "tempo": 120,
        "ticks_per_quarter": 960,
        "headers": [{"measure": 1, "length_ticks": 3840, "meter": [4, 4]}],
        "playback_visits": [
            {"measure": 1, "occurrence": 1, "length_ticks": 3840, "playback_start_tick": 0}
        ],
        "tracks": [
            {
                "id": 2,
                "name": "Guitar",
                "percussion": False,
                "tuning": [64, 59, 55, 50, 45, 40],
                "measures": [measure],
            }
        ],
    }


class FakeProvider:
    model = "astra-test"

    def __init__(self):
        self.calls = 0

    def respond(self, prompt, context, schema):
        self.calls += 1
        if schema["title"] == "SelectionResponse":
            return {
                "summary": "Учебный пример",
                "fragments": [
                    {
                        "id": "example",
                        "track_id": "2",
                        "start_measure": 1,
                        "end_measure": 1,
                        "title": "Пример",
                        "role": "phrase",
                    }
                ],
            }, {"model": self.model, "input_tokens": None, "output_tokens": None}
        return {
            "introduction": "Послушай",
            "activities": [
                {
                    "fragment_id": "example",
                    "explanation": "Один звук",
                    "action": "Повтори",
                    "hints": ["Отбей пульс", "Пропой начало"],
                }
            ],
        }, {"model": self.model, "input_tokens": None, "output_tokens": None}


def music_stub(score, fragments):
    return {
        f["id"]: {
            "bars": [],
            "scales": [],
            "shapes": [],
            "rhythm": [],
            "techniques": [],
            "center": None,
            "theory": "",
        }
        for f in fragments
    }


def test_generation_resume_and_invalidation(tmp_path):
    audio, score = tmp_path / "input.mp3", tmp_path / "input.gp3"
    audio.write_bytes(b"fixture audio")
    score.write_bytes(b"fixture score")
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    for name in ("pedagogy", "selection", "explore", "ear", "practice", "improvisation"):
        (prompts / f"{name}.md").write_text(name)
    for name in ("guitar-tutor", "ear-teacher", "improvisation-mentor"):
        (tmp_path / f"{name}.md").write_text(name)
    provider = FakeProvider()
    orchestrator = LessonGenerationOrchestrator(
        provider, prompts, lambda _: score_fixture(), lambda _: {"duration_seconds": 2}, music_stub
    )
    destination = tmp_path / "run"
    args = (audio, score, {"title": "Test", "artist": "Test"}, destination, ["2"])
    orchestrator.run(*args)
    assert provider.calls == 5
    assert (destination / "previews/example.wav").is_file()
    orchestrator.run(*args)
    assert provider.calls == 5
    (prompts / "ear.md").write_text("changed")
    orchestrator.run(*args)
    assert provider.calls == 8
    manifest = json.loads((destination / "manifest.json").read_text())
    assert manifest["status"] == "completed"
    assert manifest["stages"]["selection"]["reused"]
    assert manifest["validation"]["audio_alignment"] == "unverified"


def test_invalid_score_and_missing_model_configuration(monkeypatch):
    score = score_fixture()
    score["tracks"][0]["measures"][0]["events"][0]["notes"][0]["midi"] = 65
    with pytest.raises(ValueError, match="Pitch"):
        validate_score(score)
    for name in ("ASTRA_MODEL_ID", "ASTRA_CHAT_COMPLETIONS_URL", "ASTRA_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="ASTRA_MODEL_ID"):
        AstraConfig.from_env()


def test_existing_api_still_loads():
    from guitar_lab.main import app

    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/generated").status_code == 200


def test_invalid_ear_response_does_not_publish(tmp_path):
    class BadEar(FakeProvider):
        def respond(self, prompt, context, schema):
            result, usage = super().respond(prompt, context, schema)
            if "ear-teacher" in prompt:
                result["activities"][0]["hints"] = []
            return result, usage

    audio, score = tmp_path / "input.mp3", tmp_path / "input.gp3"
    audio.write_bytes(b"fixture")
    score.write_bytes(b"fixture")
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    for name in ("pedagogy", "selection", "explore", "ear", "practice", "improvisation"):
        (prompts / f"{name}.md").write_text(name)
    for name in ("guitar-tutor", "ear-teacher", "improvisation-mentor"):
        (tmp_path / f"{name}.md").write_text(name)
    destination = tmp_path / "run"
    provider = BadEar()
    orchestrator = LessonGenerationOrchestrator(
        provider, prompts, lambda _: score_fixture(), lambda _: {}, music_stub
    )
    with pytest.raises(ValueError, match="progressive"):
        orchestrator.run(audio, score, {"title": "Test", "artist": "Test"}, destination, ["2"])
    manifest = json.loads((destination / "manifest.json").read_text())
    assert manifest["status"] == "failed"
    assert manifest["stages"]["ear"]["calls_this_run"] == 2
    assert not (destination / "lesson.json").exists()


def test_coverage_links_repeats_and_keeps_rests():
    from copy import deepcopy

    from guitar_lab.generation.context import build_coverage

    score = score_fixture()
    measures = score["tracks"][0]["measures"]
    repeated = deepcopy(measures[0])
    repeated["measure"] = 2
    new = deepcopy(measures[0])
    new["measure"] = 3
    new["events"][0]["notes"][0].update(fret=2, midi=66)
    rest = deepcopy(measures[0])
    rest["measure"] = 4
    rest["events"][0]["notes"] = []
    measures.extend([repeated, new, rest])
    selection = [{"id": "example", "track_id": "2", "start_measure": 1, "end_measure": 1}]
    workshop, coverage = build_coverage(score, selection, ["2"])
    assert [c["kind"] for c in coverage] == ["selected", "repeat", "new", "rest"]
    assert coverage[1]["fragment_id"] == "example"
    assert coverage[2]["fragment_id"] == workshop[0]["id"]
    assert coverage[3]["fragment_id"] is None


def test_prompt_composition_uses_full_references():
    from guitar_lab.generation.orchestrator import compose_prompt
    from guitar_lab.storage import ROOT

    directory = ROOT / "prompts/generation"
    for stage, name in [
        ("selection", "guitar-tutor.md"),
        ("explore", "guitar-tutor.md"),
        ("ear", "ear-teacher.md"),
        ("practice", "guitar-tutor.md"),
        ("improvisation", "improvisation-mentor.md"),
    ]:
        prompt = compose_prompt(directory, stage, (directory / "pedagogy.md").read_text())
        assert (directory.parent / name).read_text() in prompt
        assert "JSON Schema" in prompt
