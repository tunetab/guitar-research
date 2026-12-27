"""Audit local Explore score metadata without printing notes or changing files.

Run with backend/.venv/bin/python scripts/research/validate_explore_score.py.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import patch

import guitarpro

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))
from guitar_lab.analysis import explore


def signature(track, measure):
    """Exact written voice, onset, duration, string and fret; no repeat expansion."""
    return tuple(
        sorted(
            (
                vi,
                beat.startInMeasure,
                beat.duration.time,
                note.string,
                note.value,
                note.type.name,
            )
            for vi, voice in enumerate(track.measures[measure - 1].voices)
            for beat in voice.beats
            for note in beat.notes
        )
    )


def catalog_signature(events):
    return tuple(
        sorted(
            (
                e["voice"],
                e["start_tick"],
                e["duration_ticks"],
                e["string"],
                e["fret"],
                e["type"],
            )
            for e in events
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--score",
        type=Path,
        default=ROOT / "workspace/living-loving-maid/sources/guitar.gp3",
    )
    parser.add_argument(
        "--catalog",
        type=Path,
        default=ROOT / "workspace/living-loving-maid/analysis/fragment-catalog.json",
    )
    args = parser.parse_args()
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    digest = hashlib.sha256(args.score.read_bytes()).hexdigest()
    catalog = json.loads(args.catalog.read_text())
    check(digest == explore.SCORE_SHA256, "Score SHA differs from Explore")
    check(digest == catalog.get("score_sha256"), "Score SHA differs from catalog")
    song = guitarpro.parse(str(args.score))
    lengths = tuple(h.length for h in song.measureHeaders)
    check(lengths == explore.MEASURE_LENGTHS, "Written measure lengths differ")
    markers = tuple(
        (i, h.repeatClose)
        for i, h in enumerate(song.measureHeaders, 1)
        if h.isRepeatOpen
    )
    check(markers == explore.REPEAT_MARKERS, "Repeat markers differ")
    check(
        not any(h.repeatClose >= 0 and not h.isRepeatOpen for h in song.measureHeaders),
        "Additional repeat close markers",
    )
    print(f"SHA256 {digest}; measures {len(lengths)}; ticks {sum(lengths)}")
    print(f"Repeat markers: {markers}")

    # Read ranges from the actual Explore projection.
    with (
        patch.object(explore, "research_root", return_value=args.score.parent.parent),
        patch.object(explore, "read_json", return_value=catalog),
    ):
        projection = explore.explore_lesson()
    authored_parts = {}
    for part in projection["guitar_parts"]:
        ranges = {(r["start_tick"], r["end_tick"]) for r in part["ranges"]}
        authored_parts[part["track_id"]] = tuple(
            i
            for i in range(1, len(lengths) + 1)
            if (explore.BOUNDARIES[i - 1], explore.BOUNDARIES[i]) in ranges
        )
        check(
            len(ranges) == len(authored_parts[part["track_id"]]),
            f"Track {part['track_id']}: non-measure-aligned or duplicate ranges",
        )
    for track_id in ("2", "3"):
        track = song.tracks[int(track_id) - 1]
        active = tuple(i for i in range(1, len(lengths) + 1) if signature(track, i))
        check(
            active == authored_parts[track_id],
            f"Track {track_id}: active measures differ: {active}",
        )
        print(f"Track {track_id} active measures: {active}")

    sources = {f["id"]: f for f in catalog["fragments"]}
    for key, _, _, _, track_id, starts, *_ in explore.FRAGMENT_DEFINITIONS:
        source = sources[key]
        first, last = source["measure_start"], source["measure_end"]
        check(first == last, f"{key}: audit expects a single written measure")
        check(str(source["source_track_id"]) == track_id, f"{key}: track differs")
        track = song.tracks[int(track_id) - 1]
        base = signature(track, first)
        check(
            base == catalog_signature(source["events"]), f"{key}: catalog events differ"
        )
        matches = tuple(
            i
            for i in range(1, len(lengths) + 1)
            if lengths[i - 1] == lengths[first - 1] and signature(track, i) == base
        )
        check(bool(base), f"{key}: empty source")
        check(
            tuple(starts) == matches,
            f"{key}: authored {starts} vs exact matches {matches}",
        )
        print(f"{key}: authored {starts}; exact written matches {matches}")

    for error in errors:
        print(f"FAIL: {error}")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
