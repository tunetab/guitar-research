"""Read-only access to explicitly generated local lessons."""

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..storage import ROOT, read_json, safe_id
from .presentation import score_map

router = APIRouter(prefix="/api/generated")


def generated_root():
    return Path(os.environ.get("GUITAR_LAB_GENERATED_DIR", ROOT / "workspace/generated"))


def lesson_dir(lesson_id):
    return generated_root() / safe_id(lesson_id)


@router.get("")
def list_lessons():
    base = generated_root()
    from .legacy import LEGACY_IDS, reviewed_lesson

    lessons = [
        {"id": lid, "metadata": reviewed_lesson()["lesson"]["metadata"]}
        for lid in sorted(LEGACY_IDS)
    ]
    if base.is_dir():
        for path in sorted(base.iterdir()):
            manifest = path / "manifest.json"
            if path.is_dir() and manifest.is_file():
                data = read_json(manifest)
                if data.get("status") == "completed":
                    lessons.append({"id": path.name, "metadata": data["metadata"]})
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
    from .improv_view import generated_improvisation

    previews = read_json(directory / "previews.json")
    analyses = read_json(directory / "musical-analysis.json")
    return {
        "lesson": lesson,
        "improv_ui": generated_improvisation(lesson, score, previews, analyses),
        "map": score_map(
            score, lesson["coverage"], lesson["selection"]["fragments"] + lesson["workshop"]
        ),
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
