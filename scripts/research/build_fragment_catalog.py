"""Build a private, bounded catalog from the user-supplied local score."""

import argparse
import hashlib
import json
from pathlib import Path

import guitarpro
from guitar_lab.analysis.fragments import TECHNIQUES


def measure_events(track, measure):
    events = []
    for voice_index, voice in enumerate(track.measures[measure - 1].voices):
        for beat_index, beat in enumerate(voice.beats):
            for note in beat.notes:
                events.append(
                    {
                        "measure": measure,
                        "voice": voice_index,
                        "beat_index": beat_index,
                        "start_tick": beat.startInMeasure,
                        "duration_ticks": beat.duration.time,
                        "string": note.string,
                        "fret": note.value,
                        "midi": note.realValue,
                        "type": note.type.name,
                        "techniques": [
                            k for k in TECHNIQUES if getattr(note.effect, k, None)
                        ],
                    }
                )
    if len(events) > 256:
        raise ValueError("Measure exceeds catalog note bound")
    return events


SELECTIONS = [
    (
        "riff",
        "Opening riff candidate",
        "2",
        1,
        "Opening Guitar I passage; role is an educational interpretation, not a score section marker.",
    ),
    (
        "rhythm",
        "Chordal rhythm candidate",
        "2",
        2,
        "31 pitched beats and 124 notes in the written measure; dense chordal texture supports a rhythm exercise.",
    ),
    (
        "solo-a",
        "Lead phrase candidate A",
        "3",
        10,
        "24 single-note beats and five bend annotations support a lead role.",
    ),
    (
        "solo-b",
        "Lead phrase candidate B",
        "3",
        11,
        "20 single-note beats follow the bend-heavy lead passage; the score has no explicit solo marker.",
    ),
]


def build(score_path):
    song = guitarpro.parse(str(score_path))
    fragments = []
    for key, label, track_id, measure, reason in SELECTIONS:
        track = song.tracks[int(track_id) - 1]
        header = song.measureHeaders[measure - 1]
        events = measure_events(track, measure)
        accompaniment = [
            {
                "source_track_id": str(other.number),
                "source_track_name": other.name,
                "percussion": other.isPercussionTrack,
                "tuning_midi": [string.value for string in other.strings],
                "events": measure_events(other, measure),
            }
            for other in song.tracks
            if other.number != track.number
        ]
        fragments.append(
            {
                "id": key,
                "label": label,
                "role": key.split("-")[0],
                "role_provenance": "educational_interpretation",
                "selection_evidence": reason,
                "selection_confidence": "candidate_requires_auditory_review",
                "source_id": "score",
                "source_track_id": track_id,
                "source_track_name": track.name,
                "measure_start": measure,
                "measure_end": measure,
                "tempo_bpm": song.tempo,
                "tempo_provenance": "source_fact_initial_tempo",
                "ticks_per_quarter": 960,
                "tuning_midi": [string.value for string in track.strings],
                "measure_duration_ticks": header.length,
                "measure_duration_seconds_at_score_tempo": header.length
                / 960
                * 60
                / song.tempo,
                "meter": {
                    "numerator": header.timeSignature.numerator,
                    "denominator": header.timeSignature.denominator.value,
                },
                "events": events,
                "events_truncated": False,
                "accompaniment": accompaniment,
                "duration_ticks": header.length,
                "event_limit": 256,
                "event_provenance": "source_fact",
                "audio_bounds": None,
                "audio_alignment_status": "unverified",
                "limitations": [
                    "Complete written measure events are retained; silence is represented by absolute start ticks and total duration.",
                    "Written measure numbers do not account for repeat occurrences.",
                    "Score timing is not verified recording timing.",
                ],
            }
        )
    return {
        "schema_version": "fragment-catalog-1",
        "score_sha256": hashlib.sha256(Path(score_path).read_bytes()).hexdigest(),
        "source_path": str(score_path),
        "provenance": "user_provided_local_score",
        "demo": False,
        "fragments": fragments,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(build(args.score), indent=2) + "\n")
    print(args.output)


if __name__ == "__main__":
    main()
