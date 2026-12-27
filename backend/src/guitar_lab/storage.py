"""Local JSON storage. Research artifacts are read only."""

import json
import os
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import HTTPException, UploadFile

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")


def configured_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    path = Path(value).expanduser() if value else default
    return (ROOT / path).resolve() if not path.is_absolute() else path.resolve()


def upload_root() -> Path:
    return configured_path("GUITAR_LAB_STORAGE_DIR", ROOT / "workspace" / "uploads")


def research_root() -> Path:
    return configured_path("GUITAR_LAB_RESEARCH_DIR", ROOT / "workspace" / "living-loving-maid")


def read_json(path: Path):
    if not path.is_file():
        raise HTTPException(404, "Research artifact not available")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise HTTPException(500, "Invalid local artifact") from exc


def write_json(path: Path, data: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(data, encoding="utf-8")
    temporary.replace(path)


def safe_id(value: str) -> str:
    if not value or any(
        c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in value
    ):
        raise HTTPException(400, "Invalid identifier")
    return value


async def save_upload(file: UploadFile, track_id: str) -> tuple[str, str]:
    name = Path((file.filename or "source").replace("\\", "/")).name
    if name in {"", ".", ".."}:
        raise HTTPException(400, "Invalid filename")
    key = f"{safe_id(track_id)}/{uuid4().hex}/{name}"
    target = upload_root() / key
    target.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    try:
        with target.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 100 * 1024 * 1024:
                    raise HTTPException(413, "Source exceeds 100 MiB")
                out.write(chunk)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return name, key


def run_dir() -> Path:
    base = research_root() / "runs"
    selected = os.getenv("GUITAR_LAB_RESEARCH_RUN_ID")
    if selected:
        return base / safe_id(selected)
    candidates = sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []
    if not candidates:
        raise HTTPException(404, "No research run available")
    return candidates[-1]


def research_audio() -> Path:
    configured = os.getenv("GUITAR_LAB_RESEARCH_AUDIO")
    if configured:
        path = configured_path("GUITAR_LAB_RESEARCH_AUDIO", ROOT)
    else:
        track = read_json(research_root() / "track.json")
        sources = track.get("sources", [])
        audio = next((s for s in sources if s.get("type") == "AUDIO"), None)
        if not audio or not audio.get("storageKey"):
            raise HTTPException(404, "No research audio source recorded")
        root = research_root()
        path = (root / audio["storageKey"]).resolve()
        if not path.is_relative_to(root):
            raise HTTPException(400, "Audio source must be inside research directory")
    if not path.is_file():
        raise HTTPException(404, "Research audio not available")
    return path
