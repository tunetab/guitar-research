"""Build the versioned Musical Context from local files.

Run with python -m guitar_lab.analysis.importer --help.
"""

import argparse
import hashlib
import json
from pathlib import Path


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build_context(score: Path, audio: Path, track_id: str) -> dict:
    from .extract import audio_analysis, score_analysis

    score_hash, audio_hash = digest(score), digest(audio)
    s, a = score_analysis(score), audio_analysis(audio)
    meter = []
    for header in s["headers"]:
        if not meter or (header["numerator"], header["denominator"]) != (
            meter[-1]["numerator"],
            meter[-1]["denominator"],
        ):
            meter.append({k: header[k] for k in ("measure", "numerator", "denominator")})
    tracks = [
        {
            k: t[k]
            for k in (
                "id",
                "name",
                "gm_program",
                "percussion",
                "tuning_midi",
                "note_count",
                "pitch_class_counts",
                "rhythm_counts",
                "technique_counts",
            )
        }
        for t in s["tracks"]
    ]
    headers = [
        {k: h[k] for k in ("measure", "repeat_open", "repeat_close", "repeat_alternative")}
        for h in s["headers"]
        if h["repeat_open"] or h["repeat_close"] >= 0 or h["repeat_alternative"]
    ]
    markers = [{"measure": h["measure"], "title": h["marker"]} for h in s["headers"] if h["marker"]]
    return {
        "schema_version": "1.0",
        "track_id": track_id,
        "sources": [
            {"id": "score", "kind": "score", "path": str(score.resolve()), "sha256": score_hash},
            {"id": "audio", "kind": "audio", "path": str(audio.resolve()), "sha256": audio_hash},
        ],
        "facts": {
            "score": {
                "title": s["title"],
                "artist": s["artist"],
                "format": s["format"],
                "tempo_bpm": s["tempo_bpm"],
                "meter": meter,
                "measure_count": s["measure_count"],
                "tracks": tracks,
                "repeat_headers": headers,
                "markers": markers,
            },
            "audio": {k: a[k] for k in ("duration_seconds", "sample_rate", "channels")},
        },
        "analysis": {
            "score": {
                "pitch_class_counts": s["pitch_class_counts"],
                "nominal_duration_seconds": s["written_duration_seconds_at_initial_tempo"],
            },
            "audio": {
                k: a[k]
                for k in (
                    "tempo_candidates",
                    "chroma",
                    "key_candidates",
                    "waveform",
                    "waveform_bins",
                    "onset_count",
                    "onset_method",
                    "beat_tracking",
                    "structure",
                )
            },
        },
        "interpretations": [],
        "assumptions": [],
        "fragments": [],
        "limitations": [
            "Score counts include ties and ghost notes, not only distinct attacks.",
            "Written duration uses initial tempo before repeat expansion.",
            "Audio periodicities and chroma are estimates; no validated beat grid or key.",
            "Score and audio are not automatically synchronized.",
        ],
    }


def apply_annotations(context: dict, annotations: dict) -> dict:
    """Apply explicitly reviewed annotations only to the matching local sources."""
    actual = {source["kind"]: source["sha256"] for source in context["sources"]}
    if annotations.get("source_sha256") != actual:
        raise ValueError("Annotation source hashes do not match")
    fragments = annotations.get("fragments", [])
    if len(fragments) > 3:
        raise ValueError("At most three fragment references are supported")
    tracks = {track["id"] for track in context["facts"]["score"]["tracks"]}
    count = context["facts"]["score"]["measure_count"]
    for fragment in fragments:
        start, end = fragment["measure_start"], fragment["measure_end"]
        if fragment["track_id"] not in tracks or not 1 <= start <= end <= count or end - start > 1:
            raise ValueError("Invalid bounded fragment")
        if fragment["source_id"] != "score" or fragment["sync_status"] != "unmapped":
            raise ValueError("Importer accepts only unmapped score annotations")
        if (
            fragment.get("audio_start_seconds") is not None
            or fragment.get("audio_end_seconds") is not None
        ):
            raise ValueError("Manual audio bounds require separate review")
    for interpretation in annotations.get("interpretations", []):
        if interpretation["confidence"] not in ("low", "medium", "high"):
            raise ValueError("Invalid interpretation confidence")
    context["interpretations"] = annotations.get("interpretations", [])
    context["fragments"] = fragments
    return context


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--track-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--annotations", type=Path, help="Reviewed annotations matching source hashes"
    )
    args = parser.parse_args()
    context = build_context(args.score, args.audio, args.track_id)
    if args.annotations:
        context = apply_annotations(context, json.loads(args.annotations.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(context, indent=2, ensure_ascii=False) + "\n")
    print(args.output)


if __name__ == "__main__":
    main()
