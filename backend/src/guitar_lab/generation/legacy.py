"""Read-only adapter for the existing reviewed lesson."""

from functools import lru_cache

from ..analysis.catalog import learning_catalog
from ..analysis.ear import ear_lesson
from ..analysis.explore import explore_lesson
from ..storage import read_json, research_root
from .context import build_coverage
from .music import analyze_fragments
from .presentation import score_map

# A content registry, independent of screen rendering.
LEGACY_IDS = {"living-loving-maid"}


@lru_cache(maxsize=1)
def reviewed_lesson():
    root = research_root()
    score = read_json(root / "analysis/improvisation-context.json")
    catalog = learning_catalog()["fragments"]
    explore = explore_lesson()
    ear = ear_lesson()
    by_id = {f["id"]: f for f in explore["fragments"]}
    ear_by_id = {f["id"]: f for f in ear["fragments"]}
    selected = [
        {
            "id": f["id"],
            "title": f["label"],
            "track_id": f["source_track_id"],
            "start_measure": f["measure_start"],
            "end_measure": f["measure_end"],
            "role": "melody" if f["source_track_id"] == "3" else "riff",
        }
        for f in catalog
    ]
    workshop, coverage = build_coverage(score, selected, ["2", "3"])
    activities = {s: [] for s in ("explore", "ear", "practice", "improvisation")}
    for f in selected:
        fid = f["id"]
        e = by_id[fid]
        h = ear_by_id[fid]
        hints = [
            x["explanation"]
            for p in h["parts"]
            for x in p["hints"]
            if x["type"] != "LISTENING_FOCUS"
        ][:5]
        for stage, explanation, action in (
            ("explore", e["explanation"], e["listening_guidance"]),
            ("ear", h["objective"], h["instruction"]),
            ("practice", e["explanation"], "Разучи фрагмент по табулатуре в удобном темпе."),
            (
                "improvisation",
                e["selection_reason"],
                "Используй знакомый фрагмент как опору для своего ответа.",
            ),
        ):
            activities[stage].append(
                dict(
                    fragment_id=fid,
                    explanation=explanation,
                    action=action,
                    hints=hints if stage == "ear" else [],
                )
            )
    for f in workshop:
        activities["improvisation"].append(
            dict(
                fragment_id=f["id"],
                explanation="Сравни этот участок с изученными фрагментами.",
                action="Подбери опорный звук и попробуй изменить окончание.",
                hints=[],
            )
        )
    lesson = {
        "schema_version": "generated-lesson-1",
        "id": "living-loving-maid",
        "metadata": {"title": explore["song"]["title"], "artist": explore["song"]["artist"]},
        "selection": {"summary": explore["explore"]["introduction"], "fragments": selected},
        "workshop": workshop,
        "coverage": coverage,
        "alignment": "unverified",
        "stages": {s: {"introduction": "", "activities": a} for s, a in activities.items()},
    }
    from .context import fragment_preview

    previews = {f["id"]: fragment_preview(score, f) for f in workshop}
    previews.update({f["id"]: f for f in catalog})
    from ..main import get_learning_improvisation

    return {
        "explore_ui": explore,
        "improv_ui": get_learning_improvisation(),
        "lesson": lesson,
        "previews": previews,
        "musical_analysis": analyze_fragments(score, selected + workshop),
        "map": score_map(score, coverage, selected + workshop),
        "ear_ui": ear,
    }
