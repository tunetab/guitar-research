import json
from types import SimpleNamespace

import pytest

from guitar_lab.tutor.openai_adapter import OpenAICompatibleProvider, ProviderError
from guitar_lab.tutor.runner import TokenRates, run_tutor


class FakeCompletions:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        response = next(self.responses)
        if isinstance(response, Exception):
            raise response
        return response


def fake_provider(responses, **limits):
    completions = FakeCompletions(responses)
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    return OpenAICompatibleProvider(
        client, "test-model", "Tutor instructions", **limits
    ), completions


def response(message, finish="stop", usage=None):
    return {"choices": [{"message": message, "finish_reason": finish}], "usage": usage}


def test_maps_tool_calls_history_and_lesson():
    tool = {
        "id": "call_1",
        "type": "function",
        "function": {"name": "get_track_overview", "arguments": "{}"},
    }
    provider, client = fake_provider(
        [
            response(
                {"tool_calls": [tool]}, "tool_calls", {"prompt_tokens": 12, "completion_tokens": 3}
            ),
            response(
                {"content": '{"id":"lesson"}'}, usage={"prompt_tokens": 15, "completion_tokens": 5}
            ),
        ]
    )
    tools = {"get_track_overview": {"type": "object"}}
    first = provider.respond({"track_id": "test"}, [], tools, {"type": "object"}, 100)
    assert first.calls[0].call_id == "call_1"
    assert first.input_tokens == 12
    history = [
        {
            "tool": first.calls[0].name,
            "arguments": {},
            "callId": "call_1",
            "result": {"data": "summary"},
        }
    ]
    second = provider.respond({"track_id": "test"}, history, tools, {}, 100)
    assert second.lesson == {"id": "lesson"}
    assert second.output_tokens == 5
    request = client.requests[1]
    assert request["messages"][-2]["tool_calls"][0]["id"] == "call_1"
    assert request["messages"][-1]["tool_call_id"] == "call_1"
    assert json.loads(request["messages"][-1]["content"]) == {"data": "summary"}
    assert request["max_completion_tokens"] == 100
    assert request["tools"][0]["function"]["name"] == "get_track_overview"


@pytest.mark.parametrize(
    "bad_response",
    [
        response({"content": "not json"}),
        response({"content": "{}"}, "length"),
        response({"refusal": "no"}),
        response(
            {"tool_calls": [{"id": "x", "function": {"name": "unknown", "arguments": "{}"}}]},
            "tool_calls",
        ),
        response({"content": "{}"}, usage={"completion_tokens": 101}),
        RuntimeError("secret credential"),
    ],
)
def test_bad_provider_responses_are_rejected(bad_response):
    provider, _ = fake_provider([bad_response])
    with pytest.raises(ProviderError) as err:
        provider.respond({}, [], {}, {}, 100)
    assert "secret credential" not in str(err.value)


def test_limits_checked_before_client_call():
    provider, client = fake_provider([], max_request_bytes=10, max_output_tokens=100)
    with pytest.raises(ProviderError):
        provider.respond({}, [], {}, {}, 101)
    with pytest.raises(ProviderError):
        provider.respond({}, [], {}, {}, 100)
    assert not client.requests


def test_external_adapter_requires_explicit_mode(tmp_path):
    provider, client = fake_provider([])
    context = {
        "track_id": "test",
        "sources": [],
        "facts": {"score": {}},
        "analysis": {},
        "limitations": [],
    }
    run = run_tutor(context, provider, "run", tmp_path)
    assert run.status == "FAILED"
    assert "explicit provider mode" in run.error
    assert not client.requests


def test_runner_integrates_adapter_with_fake_client(tmp_path):
    lesson = {
        "id": "lesson",
        "trackId": "test",
        "analysisRunId": "run",
        "title": "Study",
        "description": "Synthetic",
        "sections": [],
    }
    provider, client = fake_provider(
        [
            response(
                {
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "function": {"name": "get_track_overview", "arguments": "{}"},
                        }
                    ]
                },
                "tool_calls",
                {"prompt_tokens": 10, "completion_tokens": 2},
            ),
            response(
                {"content": json.dumps(lesson)}, usage={"prompt_tokens": 20, "completion_tokens": 4}
            ),
        ]
    )
    context = {
        "track_id": "test",
        "sources": [],
        "facts": {"score": {"tracks": []}},
        "analysis": {},
        "limitations": [],
    }
    run = run_tutor(context, provider, "run", tmp_path, mode="provider")
    assert run.status == "COMPLETED"
    assert run.metrics.inputTokens == 30
    assert run.metrics.outputTokens == 6
    assert run.metrics.estimatedCostUsd is None
    assert run.configuration["model"] == "test-model"
    assert len(client.requests) == 2


def test_partial_usage_is_unknown_and_rates_are_explicit(tmp_path):
    lesson = {
        "id": "lesson",
        "trackId": "test",
        "analysisRunId": "run",
        "title": "Study",
        "description": "Synthetic",
        "sections": [],
    }
    rates = TokenRates(input_usd_per_million=2, output_usd_per_million=4)
    provider, _ = fake_provider(
        [
            response(
                {
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "function": {"name": "get_track_overview", "arguments": "{}"},
                        }
                    ]
                },
                "tool_calls",
                {"prompt_tokens": 10, "completion_tokens": 2},
            ),
            response({"content": json.dumps(lesson)}, usage={"prompt_tokens": 20}),
        ],
        token_rates=rates,
    )
    context = {
        "track_id": "test",
        "sources": [],
        "facts": {"score": {"tracks": []}},
        "analysis": {},
        "limitations": [],
    }
    run = run_tutor(context, provider, "run", tmp_path, mode="provider")
    assert run.status == "COMPLETED"
    assert run.metrics.inputTokens == 30
    assert run.metrics.outputTokens is None
    assert run.metrics.estimatedCostUsd is None
    provider, _ = fake_provider(
        [
            response(
                {"content": json.dumps(lesson)}, usage={"prompt_tokens": 10, "completion_tokens": 2}
            ),
        ],
        token_rates=rates,
    )
    run = run_tutor(context, provider, "run", tmp_path, mode="provider")
    assert run.metrics.estimatedCostUsd == pytest.approx(28 / 1_000_000)
