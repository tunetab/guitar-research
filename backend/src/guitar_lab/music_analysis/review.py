"""Explicit Astra-only interpretation. Never called by deterministic analysis."""

import hashlib
import json
from pathlib import Path
from time import perf_counter

from guitar_lab.generation.config import AstraConfig
from guitar_lab.generation.provider import AstraProvider

from .contracts import LessonPlan, MusicalReview
from .segmentation import attacks, compare, slice_events
from .validation import SegmentationQualityValidator

ROOT = Path(__file__).resolve().parents[4]


def fingerprint(a):
    data = {k: v for k, v in a.items() if k not in ("usage", "review", "quality")}
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def review_analysis(a, provider=None):
    provider = provider or AstraProvider(AstraConfig.from_env())
    prompt = (ROOT / "prompts/music-analyst.md").read_text()
    # Full source events remain in the artifact. Supply concise, exact attack
    # evidence for each candidate, including its local written coordinates.
    ev = {t["id"]: attacks(t, a["headers"]) for t in a["tracks"]}
    context = {
        k: a[k]
        for k in (
            "source",
            "sections",
            "roles",
            "families",
            "occurrences",
            "tempo",
            "repeat_warning",
        )
    }
    context["audio_evidence"] = a.get("audio_evidence")
    context["phrase_attacks"] = {
        o["id"]: slice_events(ev[o["track_id"]], o["start"], o["end"]) for o in a["occurrences"]
    }
    t = perf_counter()
    raw, usage = provider.respond(prompt, context, MusicalReview.model_json_schema())
    result = MusicalReview.model_validate(raw)
    sections = {s["id"]: s for s in a["sections"]}
    roles = {(r["section_id"], r["track_id"]): r for r in a["roles"]}
    families = {f["id"]: f for f in a["families"]}
    occ = {o["id"]: o for o in a["occurrences"]}
    if (
        {s.id for s in result.sections} != set(sections)
        or len(result.sections) != len(sections)
        or {(r.section_id, r.track_id) for r in result.roles} != set(roles)
        or len(result.roles) != len(roles)
        or {f.id for f in result.families} != set(families)
        or len(result.families) != len(families)
    ):
        raise ValueError("Astra review must cover exactly the supplied IDs")
    # Apply changes on a copy so a rejected response cannot corrupt candidates.
    import copy

    out = copy.deepcopy(a)
    out_occ = {o["id"]: o for o in out["occurrences"]}
    for change in result.boundary_adjustments:
        if change.occurrence_id not in occ or change.start >= change.end:
            raise ValueError("Invalid boundary adjustment")
        o = out_occ[change.occurrence_id]
        o.update(start=change.start, end=change.end, boundary_rationale=change.rationale)
        o["event_ids"] = sorted(
            {
                ref
                for e in ev[o["track_id"]]
                if o["start"] <= e["tick"] < o["end"]
                for n in e["notes"]
                for ref in n["refs"]
            }
        )
        o["section_ids"] = [
            s["id"] for s in out["sections"] if o["start"] < s["end"] and s["start"] < o["end"]
        ]
    for s in result.sections:
        next(x for x in out["sections"] if x["id"] == s.id).update(
            label=s.label, review_rationale=s.rationale
        )
    for r in result.roles:
        target = next(
            x
            for x in out["roles"]
            if (x["section_id"], x["track_id"]) == (r.section_id, r.track_id)
        )
        target.update(role=r.role, status="reviewed", rationale=r.rationale)
    for f in result.families:
        family = next(x for x in out["families"] if x["id"] == f.id)
        family["review_rationale"] = f.rationale
        first = out_occ[family["occurrences"][0]]
        base = slice_events(ev[first["track_id"]], first["start"], first["end"])
        for oid in family["occurrences"]:
            o = out_occ[oid]
            o["comparison"] = compare(base, slice_events(ev[o["track_id"]], o["start"], o["end"]))
            if not o["comparison"] or o["comparison"]["score"] < 0.72:
                raise ValueError("Adjusted family needs regrouping before acceptance")
    out["review"] = {
        "status": "reviewed" if not result.unresolved else "needs_review",
        "unresolved": result.unresolved,
        "boundary_adjustments": [c.model_dump() for c in result.boundary_adjustments],
    }
    out["usage"]["stages"]["review_seconds"] = round(perf_counter() - t, 4)
    out["usage"].update(usage, model_calls=1)
    quality = SegmentationQualityValidator().validate(out)
    if quality["errors"]:
        raise ValueError("Astra review failed structural validation")
    return out


def plan_lesson(a, provider=None):
    """Separate future stage; requires a publishable reviewed analysis."""
    quality = SegmentationQualityValidator().validate(a)
    if not quality["publishable"]:
        raise ValueError("Reviewed music analysis required")
    provider = provider or AstraProvider(AstraConfig.from_env())
    context = {
        "analysis_fingerprint": fingerprint(a),
        "sections": a["sections"],
        "families": a["families"],
        "occurrences": a["occurrences"],
    }
    raw, usage = provider.respond(
        (ROOT / "prompts/lesson-planner.md").read_text(), context, LessonPlan.model_json_schema()
    )
    plan = LessonPlan.model_validate(raw)
    if plan.analysis_fingerprint != context["analysis_fingerprint"]:
        raise ValueError("Analysis fingerprint mismatch")
    families = {f["id"]: set(f["occurrences"]) for f in a["families"]}
    for d in plan.decisions:
        if (
            d.family_id not in families
            or not {d.representative_occurrence, *d.variation_occurrences} <= families[d.family_id]
        ):
            raise ValueError("Invalid lesson reference")
    return plan, usage
