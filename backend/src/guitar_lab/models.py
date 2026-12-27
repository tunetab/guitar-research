from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

SourceType = Literal["AUDIO", "GUITAR_PRO", "TEXT_TAB", "BACKING_TRACK"]
RunStatus = Literal["PENDING", "RUNNING", "COMPLETED", "FAILED", "CANCELLED"]
EventType = Literal[
    "RUN_STARTED",
    "STAGE_STARTED",
    "STAGE_COMPLETED",
    "TOOL_CALL_STARTED",
    "TOOL_CALL_COMPLETED",
    "TOOL_CALL_FAILED",
    "ARTIFACT_CREATED",
    "USAGE_UPDATED",
    "RUN_COMPLETED",
    "RUN_FAILED",
]


class TrackSource(BaseModel):
    id: str
    type: SourceType
    filename: str
    contentType: str
    storageKey: str


class Track(BaseModel):
    id: str
    title: str
    artist: str
    sources: list[TrackSource] = Field(default_factory=list)
    createdAt: datetime


class RunMetrics(BaseModel):
    inputTokens: int | None = None
    outputTokens: int | None = None
    toolCalls: int | None = None
    durationMs: int | None = None
    estimatedCostUsd: float | None = None


class AnalysisRun(BaseModel):
    id: str
    trackId: str
    status: RunStatus
    configuration: dict[str, Any] = Field(default_factory=dict)
    createdAt: datetime
    startedAt: datetime | None = None
    finishedAt: datetime | None = None
    metrics: RunMetrics = Field(default_factory=RunMetrics)
    error: str | None = None


class AgentEvent(BaseModel):
    id: str
    runId: str
    timestamp: datetime
    type: EventType
    payload: dict[str, Any] = Field(default_factory=dict)


class MusicalFragmentReference(BaseModel):
    trackId: str | None = None
    instrumentTrackId: str | None = None
    startMeasure: int | None = None
    endMeasure: int | None = None
    audioStartSeconds: float | None = None
    audioEndSeconds: float | None = None


class BlockBase(BaseModel):
    title: str
    text: str
    evidence: list[str] = Field(default_factory=list)


class TheoryBlock(BlockBase):
    type: Literal["THEORY"]


class ExerciseBlock(BlockBase):
    type: Literal["EXERCISE"]


class HintBlock(BlockBase):
    type: Literal["HINT"]


class AudioFragmentBlock(BlockBase):
    type: Literal["AUDIO_FRAGMENT"]
    reference: MusicalFragmentReference | None = None


class TabFragmentBlock(BlockBase):
    type: Literal["TAB_FRAGMENT"]
    reference: MusicalFragmentReference | None = None
    tab: str | None = None


class FretboardBlock(BlockBase):
    type: Literal["FRETBOARD"]
    notes: list[dict[str, Any]] = Field(default_factory=list)


class ChordDiagramBlock(BlockBase):
    type: Literal["CHORD_DIAGRAM"]
    chord: str | None = None
    frets: list[int] | None = None


class JamBlock(BlockBase):
    type: Literal["JAM"]


LessonBlock = Annotated[
    TheoryBlock
    | ExerciseBlock
    | HintBlock
    | AudioFragmentBlock
    | TabFragmentBlock
    | FretboardBlock
    | ChordDiagramBlock
    | JamBlock,
    Field(discriminator="type"),
]


class LessonSection(BaseModel):
    id: str
    title: str
    blocks: list[LessonBlock]


class Lesson(BaseModel):
    id: str
    trackId: str
    analysisRunId: str
    title: str
    description: str
    sections: list[LessonSection]


class TrackCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    artist: str = Field(min_length=1, max_length=200)
