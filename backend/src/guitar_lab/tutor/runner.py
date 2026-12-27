"""Provider loop for one tutor run. Providers are injected and never selected implicitly."""

import json
import math
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from typing import Any, Protocol
from uuid import uuid4

from guitar_lab.models import AgentEvent, AnalysisRun, Lesson, RunMetrics
from guitar_lab.storage import write_json

from .tools import SpanArgs, TutorError, TutorTools, encode


@dataclass
class ToolRequest:
    name: str
    arguments: dict
    call_id: str | None = None


@dataclass
class Reply:
    calls: list[ToolRequest] = field(default_factory=list)
    lesson: dict | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True)
class TokenRates:
    """Caller-supplied USD rates for the selected model, per million tokens."""

    input_usd_per_million: float
    output_usd_per_million: float

    def __post_init__(self):
        if any(not math.isfinite(v) or v < 0 for v in asdict(self).values()):
            raise ValueError("Token rates must be finite and nonnegative")


class Provider(Protocol):
    def respond(
        self,
        initial_context: dict,
        history: list[dict],
        tools: dict,
        output_schema: dict,
        max_output_tokens: int,
    ) -> Reply: ...


class PreparedProvider:
    """Replay a reviewed lesson after reading the standard summary views."""

    def __init__(self, lesson: dict):
        self.lesson = lesson
        self.plan = [
            ToolRequest(name, {})
            for name in (
                "get_track_overview",
                "get_tab_overview",
                "get_audio_analysis",
                "get_note_distribution",
                "get_harmonic_context",
            )
        ]
        spans = set()
        for section in lesson.get("sections", []):
            for block in section.get("blocks", []):
                ref = block.get("reference") or {}
                if all(
                    ref.get(k) is not None
                    for k in ("instrumentTrackId", "startMeasure", "endMeasure")
                ):
                    span = (str(ref["instrumentTrackId"]), ref["startMeasure"], ref["endMeasure"])
                    if span not in spans:
                        spans.add(span)
                        args = {"track_id": span[0], "start": span[1], "end": span[2]}
                        self.plan.extend(
                            [
                                ToolRequest("get_fragment_reference", args),
                                ToolRequest("get_measures", args),
                            ]
                        )

    def respond(self, initial_context, history, tools, output_schema, max_output_tokens) -> Reply:
        if len(history) < len(self.plan):
            return Reply(calls=[self.plan[len(history)]])
        return Reply(lesson=self.lesson)


def initial_summary(context: dict) -> dict:
    score = context["facts"]["score"]
    summary = {
        "track_id": context["track_id"],
        "title": score.get("title"),
        "artist": score.get("artist"),
        "sources": [{"id": s["id"], "kind": s["kind"]} for s in context["sources"]],
        "score_tempo_bpm": score.get("tempo_bpm"),
        "measure_count": score.get("measure_count"),
        "audio_duration_seconds": (context["facts"].get("audio") or {}).get("duration_seconds"),
        "limitations": context.get("limitations", []),
    }
    if len(encode(summary).encode()) > 2048:
        raise TutorError("Initial summary exceeds 2 KB")
    return summary


def validate_lesson(raw: dict, tools: TutorTools, run_id: str) -> Lesson:
    lesson = Lesson.model_validate(raw)
    if lesson.trackId != tools.context["track_id"] or lesson.analysisRunId != run_id:
        raise TutorError("Lesson track or run does not match")
    spans = set()
    for section in lesson.sections:
        for block in section.blocks:
            for evidence in block.evidence:
                if not tools.validate_evidence(evidence):
                    raise TutorError(f"Unknown evidence reference: {evidence}")
            ref = getattr(block, "reference", None)
            if ref is None:
                continue
            if ref.trackId and ref.trackId != lesson.trackId:
                raise TutorError("Fragment belongs to a different track")
            if ref.startMeasure is not None or ref.endMeasure is not None:
                if (
                    ref.instrumentTrackId is None
                    or ref.startMeasure is None
                    or ref.endMeasure is None
                ):
                    raise TutorError("Incomplete score fragment reference")
                span = tools._span(
                    SpanArgs(
                        track_id=ref.instrumentTrackId, start=ref.startMeasure, end=ref.endMeasure
                    )
                )
                spans.add(span)
            if ref.audioStartSeconds is not None or ref.audioEndSeconds is not None:
                if ref.audioStartSeconds is None or ref.audioEndSeconds is None:
                    raise TutorError("Incomplete audio fragment bounds")
                if not 0 <= ref.audioStartSeconds < ref.audioEndSeconds:
                    raise TutorError("Invalid audio fragment bounds")
                matches = [
                    f
                    for f in tools.context.get("fragments", [])
                    if f.get("sync_status") in {"manual", "verified"}
                    and f.get("audio_start_seconds") == ref.audioStartSeconds
                    and f.get("audio_end_seconds") == ref.audioEndSeconds
                    and (
                        ref.instrumentTrackId is None
                        or (
                            str(f["track_id"]) == ref.instrumentTrackId
                            and f["measure_start"] == ref.startMeasure
                            and f["measure_end"] == ref.endMeasure
                        )
                    )
                ]
                if not matches:
                    raise TutorError("Audio bounds require an explicitly mapped source fragment")
    if len(spans | tools.spans) > 3:
        raise TutorError("Lesson exceeds three distinct source fragments")
    return lesson


def run_tutor(
    context: dict,
    provider: Provider,
    run_id: str,
    output_dir: Path,
    *,
    mode: str = "offline_research",
    max_output_tokens: int = 4096,
    tools: TutorTools | None = None,
) -> AnalysisRun:
    """Persist observable events and metrics even on a failed run."""
    tools = tools or TutorTools(context)
    rates = getattr(provider, "token_rates", None)
    started = datetime.now(UTC)
    clock = perf_counter()
    events: list[AgentEvent] = []
    config = {
        "mode": mode,
        "provider": None if isinstance(provider, PreparedProvider) else type(provider).__name__,
        "model": getattr(provider, "model", None),
        "maxToolCalls": tools.max_calls,
        "maxToolBytes": tools.max_bytes,
        "maxOutputTokens": max_output_tokens,
        "tokenRates": asdict(rates) if isinstance(rates, TokenRates) else None,
    }
    run = AnalysisRun(
        id=run_id,
        trackId=context["track_id"],
        status="RUNNING",
        configuration=config,
        createdAt=started,
        startedAt=started,
    )

    def emit(kind: str, **payload: Any):
        events.append(
            AgentEvent(
                id=uuid4().hex,
                runId=run_id,
                timestamp=datetime.now(UTC),
                type=kind,
                payload=payload,
            )
        )

    history: list[dict] = []
    lesson = None
    usage_in: list[int | None] = []
    usage_out: list[int | None] = []
    emit("RUN_STARTED", mode=mode)
    try:
        if getattr(provider, "requires_provider_mode", False) and mode != "provider":
            raise TutorError("External provider requires explicit provider mode")
        summary = {**initial_summary(context), "analysisRunId": run_id}
        for _ in range(tools.max_calls + 1):
            try:
                reply = provider.respond(
                    summary,
                    history,
                    tools.definitions(),
                    Lesson.model_json_schema(),
                    max_output_tokens,
                )
            except Exception:
                usage_in.append(None)
                usage_out.append(None)
                raise
            usage_in.append(reply.input_tokens)
            usage_out.append(reply.output_tokens)
            if reply.calls and reply.lesson is not None:
                raise TutorError("Provider returned tool calls and lesson together")
            if reply.lesson is not None:
                if len(encode(reply.lesson).encode()) > 65536:
                    raise TutorError("Lesson exceeds 64 KB")
                lesson = validate_lesson(reply.lesson, tools, run_id)
                break
            if not reply.calls:
                raise TutorError("Provider returned neither a tool call nor a lesson")
            for call in reply.calls:
                emit("TOOL_CALL_STARTED", tool=call.name, arguments=call.arguments)
                call_clock = perf_counter()
                try:
                    result = tools.call(call.name, call.arguments)
                except (ValueError, KeyError, TypeError) as exc:
                    emit("TOOL_CALL_FAILED", tool=call.name, error=str(exc))
                    raise
                size = len(encode(result).encode())
                emit(
                    "TOOL_CALL_COMPLETED",
                    tool=call.name,
                    result=result,
                    resultBytes=size,
                    durationMs=round((perf_counter() - call_clock) * 1000),
                )
                history.append(
                    {
                        "tool": call.name,
                        "arguments": call.arguments,
                        "result": result,
                        "callId": call.call_id,
                    }
                )
        else:
            raise TutorError("Provider turn budget exhausted")
        emit("ARTIFACT_CREATED", artifact="lesson.json", lessonId=lesson.id)
        run.status = "COMPLETED"
    except Exception as exc:
        run.status = "FAILED"
        run.error = f"{type(exc).__name__}: {exc}"
    run.finishedAt = datetime.now(UTC)
    run.metrics = RunMetrics(
        inputTokens=sum(v for v in usage_in if v is not None)
        if usage_in and all(v is not None for v in usage_in)
        else None,
        outputTokens=sum(v for v in usage_out if v is not None)
        if usage_out and all(v is not None for v in usage_out)
        else None,
        toolCalls=tools.calls,
        durationMs=round((perf_counter() - clock) * 1000),
        estimatedCostUsd=None,
    )
    if (
        isinstance(rates, TokenRates)
        and run.metrics.inputTokens is not None
        and run.metrics.outputTokens is not None
    ):
        run.metrics.estimatedCostUsd = (
            run.metrics.inputTokens * rates.input_usd_per_million
            + run.metrics.outputTokens * rates.output_usd_per_million
        ) / 1_000_000
    if run.status == "COMPLETED":
        emit("RUN_COMPLETED", metrics=run.metrics.model_dump())
    else:
        emit("RUN_FAILED", error=run.error)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "configuration.json", json.dumps(config, indent=2))
    write_json(output_dir / "metrics.json", run.metrics.model_dump_json(indent=2))
    write_json(output_dir / "events.jsonl", "".join(e.model_dump_json() + "\n" for e in events))
    write_json(output_dir / "run.json", run.model_dump_json(indent=2))
    if lesson is not None and run.status == "COMPLETED":
        write_json(output_dir / "lesson.json", lesson.model_dump_json(indent=2))
    return run
