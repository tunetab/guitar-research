"""Read-only access to explicitly generated local lessons."""

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..storage import ROOT, read_json, safe_id
from .presentation import score_map

router = APIRouter(prefix="/api/generated")


def generated_root():
    return Path(os.environ.get("GUITAR_LAB_GENERATED_DIR", ROOT / "workspace"))


def lesson_roots():
    primary = generated_root()
    if "GUITAR_LAB_GENERATED_DIR" in os.environ:
        return [primary]
    return [primary, ROOT / "workspace/generated"]


def lesson_dir(lesson_id):
    lid = safe_id(lesson_id)
    roots = lesson_roots()
    for root in roots:
        candidate = root / lid
        if (candidate / "manifest.json").is_file():
            return candidate
    return roots[0] / lid


@router.get("")
def list_lessons():
    from .legacy import LEGACY_IDS, reviewed_lesson

    lessons = [
        {"id": lid, "metadata": reviewed_lesson()["lesson"]["metadata"]}
        for lid in sorted(LEGACY_IDS)
    ]
    seen = set(LEGACY_IDS)
    for base in lesson_roots():
        if not base.is_dir():
            continue
        for path in sorted(base.iterdir()):
            manifest = path / "manifest.json"
            if path.name in seen or not path.is_dir() or not manifest.is_file():
                continue
            data = read_json(manifest)
            if data.get("status") == "completed":
                lessons.append({"id": path.name, "metadata": data["metadata"]})
                seen.add(path.name)
    return lessons


@router.get("/{lesson_id}")
def get_lesson(lesson_id: str):
    from .legacy import LEGACY_IDS, reviewed_lesson

    if lesson_id in LEGACY_IDS:
        return reviewed_lesson()
    directory = lesson_dir(lesson_id)
    manifest = read_json(directory / "manifest.json")
    if manifest.get("status") != "completed":
        raise HTTPException(409, "Lesson generation incomplete")
    lesson = read_json(directory / "lesson.json")
    score = read_json(directory / "analysis.json")["context"]["score"]
    from .ear_view import generated_ear
    from .explore_view import explore_view
    from .improv_view import generated_improvisation

    previews = read_json(directory / "previews.json")
    analyses = read_json(directory / "musical-analysis.json")
    mapping = score_map(
        score, lesson["coverage"], lesson["selection"]["fragments"] + lesson["workshop"]
    )
    from .curated_view import apply_curated

    explore = apply_curated(explore_view(lesson, score, mapping),
                            directory / "curated-music-analysis.json")
    return {
        "lesson": lesson,
        "ear_ui": generated_ear(lesson, previews, analyses),
        "explore_ui": explore,
        "improv_ui": generated_improvisation(lesson, score, previews, analyses),
        "map": mapping,
        "previews": previews,
        "musical_analysis": analyses,
    }


@router.api_route("/{lesson_id}/audio", methods=["GET", "HEAD"])
def get_audio(lesson_id: str):
    from ..storage import research_root
    from .legacy import LEGACY_IDS

    if lesson_id in LEGACY_IDS:
        return FileResponse(research_root() / "sources/original.mp3", media_type="audio/mpeg")
    directory = lesson_dir(lesson_id)
    manifest = read_json(directory / "manifest.json")
    if manifest.get("status") != "completed":
        raise HTTPException(409, "Lesson generation incomplete")
    files = list((directory / "sources").glob("original.*"))
    if len(files) != 1:
        raise HTTPException(404, "Audio unavailable")
    return FileResponse(files[0], media_type="audio/mpeg")


@router.get("/{lesson_id}/previews/{fragment_id}")
def get_preview(lesson_id: str, fragment_id: str):
    directory = lesson_dir(lesson_id)
    if read_json(directory / "manifest.json").get("status") != "completed":
        raise HTTPException(409, "Lesson generation incomplete")
    fragment_id = safe_id(fragment_id)
    previews = read_json(directory / "previews.json")
    path = directory / "previews" / f"{fragment_id}.wav"
    if fragment_id not in previews or not path.is_file():
        raise HTTPException(404, "Preview unavailable")
    return FileResponse(path, media_type="audio/wav")


@router.get("/{lesson_id}/score-preview")
def get_score_preview(lesson_id: str, track_id: str, start_tick: int, end_tick: int):
    from ..storage import research_root
    from .context import fragment_preview
    from .legacy import LEGACY_IDS

    if lesson_id in LEGACY_IDS:
        score = read_json(research_root() / "analysis/improvisation-context.json")
    else:
        directory = lesson_dir(lesson_id)
        if read_json(directory / "manifest.json").get("status") != "completed":
            raise HTTPException(409, "Lesson generation incomplete")
        score = read_json(directory / "analysis.json")["context"]["score"]
    if not any(str(t["id"]) == track_id and not t["percussion"] for t in score["tracks"]):
        raise HTTPException(404, "Track unavailable")
    starts = [0]
    for h in score["headers"]:
        starts.append(starts[-1] + h["length_ticks"])
    if not 0 <= start_tick < end_tick <= starts[-1]:
        raise HTTPException(400, "Invalid score range")
    first = next(i for i in range(len(starts) - 1) if starts[i + 1] > start_tick)
    last = next(i for i in range(len(starts) - 1) if starts[i + 1] >= end_tick)
    raw = fragment_preview(
        score,
        {
            "id": f"score-{track_id}-{start_tick}-{end_tick}",
            "title": "Партия",
            "role": "phrase",
            "track_id": track_id,
            "start_measure": first + 1,
            "end_measure": last + 1,
        },
        accompaniment=False,
    )
    offset = start_tick - starts[first]
    length = end_tick - start_tick
    raw["events"] = [
        {
            **e,
            "start_tick": e["start_tick"] - offset,
            "duration_ticks": min(e["duration_ticks"], length - (e["start_tick"] - offset)),
        }
        for e in raw["events"]
        if offset <= e["start_tick"] < offset + length
    ]
    raw["duration_ticks"] = length
    return raw
