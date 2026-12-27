"""Contracts for independent musical review and subsequent lesson planning."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SectionReview(Strict):
    id: str
    label: str
    rationale: str


class RoleReview(Strict):
    section_id: str
    track_id: str
    role: Literal["riff", "rhythm", "melody", "fill", "rest", "mixed"]
    rationale: str


class BoundaryAdjustment(Strict):
    occurrence_id: str
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    rationale: str


class FamilyReview(Strict):
    id: str
    rationale: str


class MusicalReview(Strict):
    sections: list[SectionReview]
    roles: list[RoleReview]
    families: list[FamilyReview]
    boundary_adjustments: list[BoundaryAdjustment]
    unresolved: list[str]


class LessonDecision(Strict):
    family_id: str
    representative_occurrence: str
    treatment: Literal["study", "independent", "reference"]
    rationale: str
    variation_occurrences: list[str]


class LessonPlan(Strict):
    analysis_fingerprint: str
    decisions: list[LessonDecision]
    rationale: str
