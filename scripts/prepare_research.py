"""Rebuild the local research workspace from the two supplied files.

The tracked lesson is an authored offline research draft. The source excerpt is
read from the supplied score at publication time. Existing output is never replaced.
"""

import argparse
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

from guitar_lab.analysis.fragments import read_fragment
from guitar_lab.analysis.importer import apply_annotations, build_context
from guitar_lab.tutor.runner import PreparedProvider, run_tutor

ROOT = Path(__file__).resolve().parents[1]
PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def write_document(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def prepare(score: Path, audio: Path, destination: Path) -> None:
    if destination.exists():
        raise ValueError(f"Destination already exists: {destination}. Choose a new directory.")
    annotations = json.loads((ROOT / "research/annotations/living-loving-maid.json").read_text())
    context = apply_annotations(build_context(score, audio, "living-loving-maid"), annotations)
    destination.mkdir(parents=True)
    sources = destination / "sources"
    sources.mkdir()
    score_copy, audio_copy = sources / "guitar.gp3", sources / "original.mp3"
    shutil.copyfile(score, score_copy)
    shutil.copyfile(audio, audio_copy)
    for source in context["sources"]:
        source["path"] = str((score_copy if source["kind"] == "score" else audio_copy).resolve())
    write_document(destination / "analysis/musical-context.json", context)
    track = {
        "id": "living-loving-maid",
        "title": "Living Loving Maid (She’s Just a Woman)",
        "artist": "Led Zeppelin",
        "createdAt": datetime.now(UTC).isoformat(),
        "sources": [
            {"id": "audio", "type": "AUDIO", "filename": audio.name,
             "contentType": "audio/mpeg", "storageKey": "sources/original.mp3"},
            {"id": "score", "type": "GUITAR_PRO", "filename": score.name,
             "contentType": "application/octet-stream", "storageKey": "sources/guitar.gp3"},
        ],
    }
    write_document(destination / "track.json", track)
    lesson = json.loads((ROOT / "research/lessons/offline-001.json").read_text())
    fragment = read_fragment(score_copy, "2", 1, 1)
    first = [n for n in fragment["notes"] if n["start_tick"] == 0 and n["string"] in (4, 5)]
    if {n["string"] for n in first} != {4, 5}:
        raise ValueError("Reviewed source selection unavailable")
    first.sort(key=lambda n: n["string"])
    lines = []
    labels = []
    track = next(t for t in context["facts"]["score"]["tracks"] if t["id"] == "2")
    for note in first:
        string, fret, midi = note["string"], note["fret"], note["midi"]
        open_pitch = PITCH_NAMES[track["tuning_midi"][string - 1] % 12]
        lines.append(f"{open_pitch}|--{fret}--|")
        labels.append(f"{PITCH_NAMES[midi % 12]}{midi // 12 - 1}")
    for section in lesson["sections"]:
        for block in section["blocks"]:
            if block["type"] == "TAB_FRAGMENT":
                block["tab"] = "\n".join(lines + ["  " + " ".join(labels) + " (одновременно; без воспроизведения ритма)"])
    run = run_tutor(context, PreparedProvider(lesson), "offline-001",
                    destination / "runs/offline-001", mode="offline_research_replay")
    if run.status != "COMPLETED":
        raise RuntimeError(f"Lesson publication failed: {run.error}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--destination", type=Path, default=ROOT / "workspace/living-loving-maid")
    args = parser.parse_args()
    prepare(args.score.resolve(), args.audio.resolve(), args.destination.resolve())
    print(f"Prepared {args.destination}")


if __name__ == "__main__":
    main()
