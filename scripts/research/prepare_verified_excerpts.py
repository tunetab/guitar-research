"""Prepare excerpts from user-supplied audio after manual score/audio verification.

Input JSON maps fragment IDs to start_seconds, end_seconds, evidence and
score_range (source_track_id, measure_start, measure_end). No automatic alignment.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend/src"))
from guitar_lab.analysis.fragment_audio import score_reference  # noqa: E402
from guitar_lab.analysis.catalog import FRAGMENT_IDS  # noqa: E402


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--annotations", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace
    audio, score = root / "sources/original.mp3", root / "sources/guitar.gp3"
    catalog = root / "analysis/fragment-catalog.json"
    fragments = {f["id"]: f for f in json.loads(catalog.read_text())["fragments"]}
    entries = json.loads(args.annotations.read_text())
    duration = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio),
    ], text=True).strip())
    for key, entry in entries.items():
        start, end = entry["start_seconds"], entry["end_seconds"]
        if (key not in FRAGMENT_IDS or key not in fragments or not math.isfinite(start)
            or not math.isfinite(end) or not 0 <= start < end <= duration
            or end - start > 120 or not entry.get("evidence")
            or entry.get("score_range") != score_reference(fragments[key])):
            raise ValueError(f"Invalid annotation: {key}")
    output = root / "clips"
    output.mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": "verified-excerpts-1", "score_sha256": digest(score),
                "audio_sha256": digest(audio), "catalog_sha256": digest(catalog), "clips": {}}
    for key, entry in entries.items():
        target = output / f"verified-{key}.wav"
        temporary = output / f"verified-{key}.tmp.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(entry["start_seconds"]),
                        "-i", str(audio), "-t", str(entry["end_seconds"] - entry["start_seconds"]),
                        "-vn", "-c:a", "pcm_s16le", str(temporary)], check=True)
        temporary.replace(target)
        manifest["clips"][key] = {**entry, "status": "manually_verified", "sha256": digest(target)}
    temporary_manifest = output / "verified-manifest.tmp"
    temporary_manifest.write_text(json.dumps(manifest, indent=2) + "\n")
    temporary_manifest.replace(output / "verified-manifest.json")


if __name__ == "__main__":
    main()
