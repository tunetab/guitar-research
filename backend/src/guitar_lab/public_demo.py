"""Read-only public demo surface. Research and write routes are deliberately absent."""

from fastapi import FastAPI

from .generation.api import router as generated_router
from .main import (
    get_explore_preview,
    get_learning_catalog,
    get_learning_ear,
    get_learning_explore,
    get_learning_improvisation,
    get_learning_track_audio,
    get_verified_original_clip,
    health,
)

app = FastAPI(title="Guitar Lab demo", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(generated_router)
app.add_api_route("/api/health", health, methods=["GET"])
app.add_api_route("/api/learning/catalog", get_learning_catalog, methods=["GET"])
app.add_api_route("/api/learning/improvisation", get_learning_improvisation, methods=["GET"])
app.add_api_route("/api/learning/ear", get_learning_ear, methods=["GET"])
app.add_api_route("/api/learning/explore", get_learning_explore, methods=["GET"])
app.add_api_route("/api/learning/explore-preview", get_explore_preview, methods=["GET"])
app.add_api_route("/api/learning/track-audio", get_learning_track_audio, methods=["GET", "HEAD"])

app.add_api_route(
    "/api/learning/original-clips/{fragment_id}",
    get_verified_original_clip,
    methods=["GET", "HEAD"],
)
