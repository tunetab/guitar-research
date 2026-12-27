from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from . import demo
from .analysis.catalog import learning_catalog, learning_clip_path
from .analysis.ear import ear_lesson
from .analysis.explore import explore_lesson
from .analysis.explore_preview import explore_preview
from .analysis.fragment_audio import verified_clip_path
from .analysis.improvisation import improvisation_lesson
from .analysis.improvisation_families import family_lesson, load_family_interpretation
from .generation.api import router as generated_router
from .models import (
    AgentEvent,
    AnalysisRun,
    Lesson,
    SourceType,
    Track,
    TrackCreate,
    TrackSource,
)
from .storage import (
    read_json,
    research_audio,
    research_root,
    run_dir,
    safe_id,
    save_upload,
    upload_root,
    write_json,
)

app = FastAPI(title="Guitar Lab", version="0.1.0")
app.include_router(generated_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/demo/track", response_model=Track)
def demo_track():
    return demo.TRACK


@app.get("/api/demo/run", response_model=AnalysisRun)
def demo_run():
    return demo.RUN


@app.get("/api/demo/events", response_model=list[AgentEvent])
def demo_events():
    return demo.EVENTS


@app.get("/api/demo/lesson", response_model=Lesson)
def demo_lesson():
    return demo.LESSON


@app.get("/api/research/track", response_model=Track)
def research_track():
    return Track.model_validate(read_json(research_root() / "track.json"))


@app.get("/api/research/run", response_model=AnalysisRun)
def research_run():
    return AnalysisRun.model_validate(read_json(run_dir() / "run.json"))


@app.get("/api/research/lesson", response_model=Lesson)
def research_lesson():
    return Lesson.model_validate(read_json(run_dir() / "lesson.json"))


@app.get("/api/research/events", response_model=list[AgentEvent])
def research_events():
    path = run_dir() / "events.jsonl"
    if not path.is_file():
        raise HTTPException(404, "Research events not available")
    try:
        return [
            AgentEvent.model_validate_json(line) for line in path.read_text().splitlines() if line
        ]
    except ValueError as exc:
        raise HTTPException(500, "Invalid local event artifact") from exc


@app.get("/api/research/context")
def research_context() -> dict:
    return read_json(research_root() / "analysis" / "musical-context.json")


@app.get("/api/research/fragments/{track_id}/{start}/{end}")
def research_fragment(track_id: str, start: int, end: int) -> dict:
    from .analysis.fragments import read_fragment

    context = research_context()
    score = context.get("facts", {}).get("score", {})
    tracks = score.get("tracks", [])
    if not any(
        str(track.get("id")) == track_id and not track.get("percussion") for track in tracks
    ):
        raise HTTPException(400, "Unknown or unpitched track")
    if start < 1 or end < start or end - start > 1 or end > score.get("measure_count", 0):
        raise HTTPException(400, "Request one or two written measures within the score")
    source = next((s for s in context.get("sources", []) if s.get("kind") == "score"), None)
    if not source or not source.get("path"):
        raise HTTPException(404, "Score source unavailable")
    try:
        return read_fragment(source["path"], track_id, start, end)
    except (ValueError, OSError, ImportError) as exc:
        raise HTTPException(422, "Unable to read score fragment") from exc


@app.get("/api/research/audio")
def audio():
    return FileResponse(research_audio(), media_type="audio/mpeg")


@app.get("/api/learning/track")
def learning_track() -> dict:
    track = read_json(research_root() / "track.json")
    context = research_context()
    score = context.get("facts", {}).get("score", {})
    audio_facts = context.get("facts", {}).get("audio") or {}
    audio_analysis = context.get("analysis", {}).get("audio") or {}
    return {
        "id": track["id"],
        "title": track["title"],
        "artist": track["artist"],
        "duration_seconds": audio_facts.get("duration_seconds"),
        "waveform": audio_analysis.get("waveform", []),
        "score_tracks": [
            {"id": str(t["id"]), "name": t["name"], "measures": score["measure_count"]}
            for t in score.get("tracks", [])
            if not t.get("percussion")
        ],
    }


@app.get("/api/learning/catalog")
def get_learning_catalog() -> dict:
    return learning_catalog()


@app.get("/api/learning/explore")
def get_learning_explore() -> dict:
    return explore_lesson()


@app.get("/api/learning/explore-preview")
def get_explore_preview(track_id: str, start_tick: int, end_tick: int) -> dict:
    return explore_preview(track_id, start_tick, end_tick)


@app.get("/api/learning/improvisation")
def get_learning_improvisation() -> dict:
    import os
    from pathlib import Path

    from .storage import ROOT, read_json, research_root

    analysis = research_root() / "analysis"
    result = family_lesson(
        improvisation_lesson(), read_json(analysis / "improvisation-context.json"),
        read_json(analysis / "fragment-catalog.json")
    )
    prompt = Path(os.environ.get(
        "GUITAR_LAB_IMPROVISATION_PROMPT", ROOT / "prompts/improvisation-mentor.md"
    ))
    return load_family_interpretation(result, analysis, prompt)


@app.get("/api/learning/ear")
def get_learning_ear() -> dict:
    return ear_lesson()


@app.get("/api/learning/track-audio")
def get_learning_track_audio():
    path = (research_root() / "sources" / "original.mp3").resolve()
    if not path.is_relative_to(research_root().resolve()) or not path.is_file():
        raise HTTPException(404, "Track audio unavailable")
    return FileResponse(path, media_type="audio/mpeg", headers={"Cache-Control": "no-cache"})


@app.get("/api/learning/original-clips/{fragment_id}")
def get_verified_original_clip(fragment_id: str):
    return FileResponse(verified_clip_path(fragment_id), media_type="audio/wav")


@app.get("/api/learning/clips/{fragment_id}")
def get_learning_clip(fragment_id: str):
    return FileResponse(learning_clip_path(fragment_id), media_type="audio/wav")


@app.get("/api/learning/backing-context")
def learning_backing_context() -> dict:
    root = research_root()
    backing = read_json(root / "analysis" / "drum-backing.json")
    track = read_json(root / "track.json")
    return {
        "id": track["id"],
        "title": track["title"],
        "artist": track["artist"],
        "role": "drum_backing",
        "duration_seconds": backing["duration_seconds"],
        "waveform": backing["waveform"],
        "tempo_candidates": backing["tempo_candidates"],
    }


@app.get("/api/learning/backing")
def learning_backing():
    path = (research_root() / "sources" / "drum-backing.mp3").resolve()
    if not path.is_relative_to(research_root().resolve()) or not path.is_file():
        raise HTTPException(404, "Drum backing not available")
    return FileResponse(path, media_type="audio/mpeg")


@app.get("/api/learning/audio")
def learning_audio():
    # FileResponse supports HTTP byte ranges for seeking and looping.
    return FileResponse(research_audio(), media_type="audio/mpeg")


@app.get("/api/learning/fragments/{track_id}/{start}/{end}")
def learning_fragment(track_id: str, start: int, end: int) -> dict:
    fragment = research_fragment(track_id, start, end)
    return {
        key: fragment[key]
        for key in ("track_id", "measure_start", "measure_end", "notes", "truncated")
    }


def track_path(track_id: str):
    return upload_root() / safe_id(track_id) / "track.json"


@app.post("/api/tracks", response_model=Track, status_code=201)
def create_track(data: TrackCreate):
    track = Track(
        id=uuid4().hex,
        title=data.title,
        artist=data.artist,
        createdAt=datetime.now(UTC),
    )
    write_json(track_path(track.id), track.model_dump_json(indent=2))
    return track


@app.get("/api/tracks/{track_id}", response_model=Track)
def get_track(track_id: str):
    return Track.model_validate(read_json(track_path(track_id)))


@app.post("/api/tracks/{track_id}/sources", response_model=Track, status_code=201)
async def add_source(
    track_id: str,
    type: Annotated[SourceType, Form()],
    file: Annotated[UploadFile, File()],
):
    path = track_path(track_id)
    track = Track.model_validate(read_json(path))
    filename, key = await save_upload(file, track_id)
    track.sources.append(
        TrackSource(
            id=uuid4().hex,
            type=type,
            filename=filename,
            contentType=file.content_type or "application/octet-stream",
            storageKey=key,
        )
    )
    write_json(path, track.model_dump_json(indent=2))
    return track
