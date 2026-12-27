"""Prepare and run an independent Astra review of refined cycle candidates."""

import argparse
import json
from pathlib import Path
from time import perf_counter
from urllib.request import Request, urlopen

from guitar_lab.analysis.score_context import parse_score
from guitar_lab.generation.config import AstraConfig

from .pipeline import is_guitar


def prepare(score_path, cycles_path):
    score = parse_score(score_path, analysis_mode=True)
    cycles = json.loads(cycles_path.read_text())
    tracks = []
    for track in score["tracks"]:
        if not is_guitar(track):
            continue
        measures = []
        for m in track["measures"]:
            events = []
            for e in m["events"]:
                events.append(
                    {
                        "id": e["id"],
                        "tick": e["tick"],
                        "duration": e["duration_ticks"],
                        "voice": e["voice"],
                        "notes": [
                            {
                                "string": n["string"],
                                "fret": n["fret"],
                                "midi": n["midi"],
                                "type": n["type"],
                                "duration": n["duration_ticks"],
                                "effects": n["effects"],
                                "parameters": n["effect_parameters"],
                            }
                            for n in e["notes"]
                        ],
                    }
                )
            measures.append(
                {"measure": m["measure"], "length": m["length_ticks"], "events": events}
            )
        tracks.append(
            {
                "id": str(track["id"]),
                "name": track["name"],
                "tuning_midi": track["tuning"],
                "tab_measures": measures,
            }
        )
    return {
        "score_sha256": score["score_sha256"],
        "ticks_per_quarter": 960,
        "headers": score["headers"],
        "tempo_events": score["tempo_events"],
        "tempo": score["tempo"],
        "tracks": tracks,
        "refined_candidates": cycles,
    }


def check_review(result, context):
    """Check source coordinates and citations without changing the model response."""
    total = sum(h["length_ticks"] for h in context["headers"])
    tracks = {}
    for track in context["tracks"]:
        offset = 0
        events = {}
        for m in track["tab_measures"]:
            for e in m["events"]:
                events[e["id"]] = offset + e["tick"]
            offset += m["length"]
        tracks[track["id"]] = events
    errors = []
    ids = set()
    for family in result.get("families", []):
        fid = family.get("id")
        if not fid or fid in ids:
            errors.append(f"Duplicate or missing family ID {fid}")
        ids.add(fid)
        for occurrence in family.get("occurrences", []):
            track = tracks.get(str(occurrence.get("track_id")))
            a, b = occurrence.get("start", -1), occurrence.get("end", -1)
            if track is None or not 0 <= a < b <= total:
                errors.append(f"Invalid track or bounds in {fid}")
                continue
            for ref in occurrence.get("evidence", []):
                if ref not in track or not a <= track[ref] < b:
                    errors.append(f"Invalid source event {ref} in {fid}")
    for family in result.get("families", []):
        parent = family.get("parent_family_id")
        if parent and (parent not in ids or parent == family.get("id")):
            errors.append(f"Invalid parent {parent}")
    return errors


PROMPT = """You are an independent musical analyst. Review the complete written
guitar score, tab events and refined cycle candidates. Treat candidates as
hypotheses. For each candidate assess musical boundaries, standalone identity,
related families, exact repeats, variations, false matches and nested motifs.
You may reject, split, merge or propose new families and boundaries.
Consider what a student could learn once and recognize throughout the song.
Return JSON with families (id, name, description, rationale, parent_family_id,
occurrences with track_id, start, end, differences, evidence event IDs),
candidate_reviews (track_id, candidate_id, decision, rationale),
and unresolved. Include all occurrences and characteristic tab references via
source event IDs. Use written ticks. Explain uncertainty and do not invent
techniques or audio alignment. No lesson generation."""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--cycles", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--allow-model-calls", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    t = perf_counter()
    context = prepare(args.score, args.cycles)
    (args.output / "input.json").write_text(json.dumps(context, ensure_ascii=False))
    (args.output / "prompt.md").write_text(PROMPT)
    usage = {"prepare_seconds": round(perf_counter() - t, 3), "model_calls": 0}
    if args.allow_model_calls:
        try:
            config = AstraConfig.from_env()
        except ValueError as exc:
            usage.update(status="blocked", reason=str(exc))
        else:
            payload = {
                "model": config.model_id,
                "max_completion_tokens": 8192,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
                ],
            }
            request = Request(
                config.endpoint,
                data=json.dumps(payload).encode(),
                headers={
                    "Authorization": "Bearer " + config.api_key,
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            usage.update(model_calls=1, model=config.model_id)
            t = perf_counter()
            try:
                with urlopen(request, timeout=120) as response:
                    body = response.read()
                (args.output / "astra-response.json").write_bytes(body)
                envelope = json.loads(body)
                usage.update(envelope.get("usage") or {})
                content = envelope["choices"][0]["message"]["content"]
                (args.output / "astra-raw.txt").write_text(content)
                result = json.loads(content)
                errors = check_review(result, context)
                (args.output / "gp3-validation.json").write_text(json.dumps(errors, indent=2))
                usage.update(status="received", validation_errors=len(errors))
            except (ValueError, KeyError, OSError) as exc:
                usage.update(status="failed", reason=type(exc).__name__)
            usage["review_seconds"] = round(perf_counter() - t, 3)
    else:
        usage["status"] = "prepared"
    (args.output / "usage.json").write_text(json.dumps(usage, indent=2))


if __name__ == "__main__":
    main()
