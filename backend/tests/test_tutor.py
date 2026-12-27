import json

import pytest

from guitar_lab.tutor.runner import PreparedProvider, Reply, ToolRequest, run_tutor
from guitar_lab.tutor.tools import TutorError, TutorTools


@pytest.fixture
def context():
    return {
        "track_id": "test",
        "sources": [{"id": "score", "kind": "score", "path": "unused.gp3"}],
        "facts": {
            "score": {
                "title": "Synthetic",
                "artist": "Test",
                "measure_count": 8,
                "tempo_bpm": 100,
                "tracks": [
                    {
                        "id": "1",
                        "name": "Guitar",
                        "percussion": False,
                        "tuning_midi": [64, 59],
                        "pitch_class_counts": [1] * 12,
                    }
                ],
            },
            "audio": {"duration_seconds": 10},
        },
        "analysis": {
            "score": {"pitch_class_counts": [1] * 12},
            "audio": {"tempo_candidates": [], "key_candidates": []},
        },
        "interpretations": [],
        "fragments": [],
        "limitations": [],
    }


@pytest.fixture
def lesson():
    return {
        "id": "lesson",
        "trackId": "test",
        "analysisRunId": "run",
        "title": "Study",
        "description": "Synthetic",
        "sections": [
            {
                "id": "s",
                "title": "Overview",
                "blocks": [
                    {
                        "type": "THEORY",
                        "title": "Pulse",
                        "text": "Count slowly.",
                        "evidence": ["/facts/score/tempo_bpm"],
                    },
                ],
            }
        ],
    }


def test_tools_bound_requests(context):
    def reader(path, track, start, end):
        return {"notes": [{"string": 1, "fret": 0, "midi": 64}], "truncated": False}

    tools = TutorTools(context, reader=reader)
    assert tools.call("get_measures", {"track_id": "1", "start": 2, "end": 2})["data"]["notes"]
    with pytest.raises(TutorError):
        tools.call("get_measures", {"track_id": "1", "start": 1, "end": 8})
    with pytest.raises(TutorError):
        tools.call("get_audio_analysis", {"include_waveform": True})
    with pytest.raises(TutorError):
        tools.call("get_tab_overview", {"unknown": True})
    tools.call("get_fragment_reference", {"track_id": "1", "start": 3, "end": 3})
    tools.call("get_fragment_reference", {"track_id": "1", "start": 4, "end": 4})
    with pytest.raises(TutorError):
        tools.call("get_measures", {"track_id": "1", "start": 5, "end": 5})


def test_prepared_run_persists_observable_results(context, lesson, tmp_path):
    run = run_tutor(context, PreparedProvider(lesson), "run", tmp_path)
    assert run.status == "COMPLETED"
    assert run.metrics.toolCalls == 5
    assert run.metrics.inputTokens is None
    assert run.metrics.estimatedCostUsd is None
    saved = json.loads((tmp_path / "lesson.json").read_text())
    assert saved["sections"][0]["blocks"][0]["evidence"] == ["/facts/score/tempo_bpm"]
    events = [json.loads(line) for line in (tmp_path / "events.jsonl").read_text().splitlines()]
    assert events[0]["type"] == "RUN_STARTED"
    assert events[-1]["type"] == "RUN_COMPLETED"


def test_rejects_unmapped_audio_and_invalid_evidence(context, lesson, tmp_path):
    block = lesson["sections"][0]["blocks"][0]
    block["evidence"] = ["/facts/no_such_fact"]
    run = run_tutor(context, PreparedProvider(lesson), "run", tmp_path)
    assert run.status == "FAILED"
    assert not (tmp_path / "lesson.json").exists()
    block.update(
        type="AUDIO_FRAGMENT", evidence=[], reference={"audioStartSeconds": 1, "audioEndSeconds": 2}
    )
    run = run_tutor(context, PreparedProvider(lesson), "run", tmp_path)
    assert run.status == "FAILED"
    assert "mapped" in run.error


def test_provider_budget_failure_keeps_events(context, tmp_path):
    class Loop:
        def respond(self, *args):
            return Reply(calls=[ToolRequest("get_track_overview", {})])

    run = run_tutor(context, Loop(), "run", tmp_path, tools=TutorTools(context, max_calls=2))
    assert run.status == "FAILED"
    assert run.metrics.toolCalls == 2
    assert json.loads((tmp_path / "run.json").read_text())["status"] == "FAILED"
