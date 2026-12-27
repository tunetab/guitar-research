"""Prepare complete score evidence and optionally request independent Astra analysis."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from guitar_lab.analysis.score_context import parse_score
from guitar_lab.generation.config import AstraConfig
from guitar_lab.generation.provider import AstraProvider

from .cycles import cycle_candidates
from .pipeline import is_guitar
from .review import ROOT
from .segmentation import attacks

SCHEMA = {
    "type": "object",
    "properties": {
        "families": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "description": {"type": "string"},
                    "rationale": {"type": "string"},
                    "parent_family_id": {"type": ["string", "null"]},
                    "occurrences": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "track_id": {"type": "string"},
                                "start": {"type": "integer"},
                                "end": {"type": "integer"},
                                "differences": {"type": "string"},
                                "evidence": {"type": "array", "items": {"type": "string"}},
                            },
                        },
                    },
                },
            },
        },
        "unresolved": {"type": "array", "items": {"type": "string"}},
    },
}


def prepare(path):
    score = parse_score(path, analysis_mode=True)
    tracks = []
    for track in score["tracks"]:
        if not is_guitar(track):
            continue
        ev = attacks(track, score["headers"])
        # Preserve rests and all source note parameters, including bends.
        tracks.append(
            {
                "id": str(track["id"]),
                "name": track["name"],
                "tuning": track["tuning"],
                "measures": track["measures"],
                "cycle_evidence": cycle_candidates(ev)[:30],
            }
        )
    return {
        "score_sha256": score["score_sha256"],
        "ticks_per_quarter": 960,
        "headers": score["headers"],
        "tempo_events": score["tempo_events"],
        "tempo": score["tempo"],
        "tracks": tracks,
    }


def validate_result(result, context):
    tracks = {t["id"]: t for t in context["tracks"]}
    total = sum(h["length_ticks"] for h in context["headers"])
    errors = []
    for f in result.get("families", []):
        for o in f.get("occurrences", []):
            track = tracks.get(str(o.get("track_id")))
            if not track or not 0 <= o.get("start", -1) < o.get("end", -1) <= total:
                errors.append(f"Invalid bounds or track in {f.get('id')}")
                continue
            refs = set()
            offset = 0
            for measure in track["measures"]:
                refs.update(e["id"] for e in measure["events"]
                            if o["start"] <= offset + e["tick"] < o["end"])
                offset += measure["length_ticks"]
            if not set(o.get("evidence", [])) <= refs:
                errors.append(f"Unknown source event in {f.get('id')}")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--allow-model-calls", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    t = perf_counter()
    context = prepare(args.score)
    prompt = (ROOT / "prompts/music-analyst-experiment.md").read_text()
    (args.output / "input.json").write_text(json.dumps(context, ensure_ascii=False))
    (args.output / "prompt.md").write_text(prompt)
    (args.output / "schema.json").write_text(json.dumps(SCHEMA, indent=2))
    usage = {
        "prepare_seconds": round(perf_counter() - t, 3),
        "model_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "status": "not_requested",
    }
    if args.allow_model_calls:
        try:
            provider = AstraProvider(AstraConfig.from_env())
            t = perf_counter()
            result, measured = provider.respond(prompt, context, SCHEMA)
            (args.output / "astra-raw.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2)
            )
            usage.update(
                measured,
                model_calls=1,
                status="received",
                review_seconds=round(perf_counter() - t, 3),
                validation_errors=validate_result(result, context),
            )
        except (ValueError, RuntimeError) as exc:
            usage.update(status="blocked", reason=str(exc))
    (args.output / "usage.json").write_text(json.dumps(usage, indent=2))


if __name__ == "__main__":
    main()
