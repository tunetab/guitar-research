"""Versioned contracts for generated lessons. Musical coordinates come from the score."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Selection(Contract):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")
    track_id: str
    start_measure: int = Field(ge=1)
    end_measure: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=160)
    role: Literal["riff", "chords", "melody", "phrase"]


class SelectionResponse(Contract):
    summary: str
    fragments: list[Selection] = Field(min_length=1, max_length=12)


class Coverage(Contract):
    track_id: str
    measure: int
    kind: Literal["selected", "repeat", "new", "rest"]
    fragment_id: str | None


class Activity(Contract):
    fragment_id: str
    explanation: str = Field(min_length=1, max_length=1600)
    action: str = Field(min_length=1, max_length=1000)
    hints: list[str] = Field(default_factory=list, max_length=5)


class StageResponse(Contract):
    introduction: str
    activities: list[Activity]


class Metadata(Contract):
    title: str = Field(min_length=1, max_length=200)
    artist: str = Field(min_length=1, max_length=200)


class GeneratedLesson(Contract):
    schema_version: Literal["generated-lesson-1"] = "generated-lesson-1"
    id: str
    metadata: Metadata
    selection: SelectionResponse
    workshop: list[Selection]
    coverage: list[Coverage]
    stages: dict[Literal["explore", "ear", "practice", "improvisation"], StageResponse]
    alignment: Literal["unverified"] = "unverified"
