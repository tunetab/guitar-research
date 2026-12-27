"""Bounded retrieval from a local Guitar Pro score."""

from pathlib import Path

TECHNIQUES = (
    "bend",
    "slides",
    "hammer",
    "harmonic",
    "palmMute",
    "vibrato",
    "trill",
    "tremoloPicking",
    "letRing",
    "ghostNote",
    "staccato",
)


def read_fragment(path: str | Path, track_id: str, measure_start: int, measure_end: int) -> dict:
    """Return at most 24 source note events from at most two written measures."""
    if measure_start < 1 or measure_end < measure_start or measure_end - measure_start > 1:
        raise ValueError("Request one or two consecutive written measures")
    import guitarpro

    song = guitarpro.parse(str(path))
    track = next((t for t in song.tracks if str(t.number) == str(track_id)), None)
    if track is None:
        raise ValueError("Unknown score track")
    if track.isPercussionTrack:
        raise ValueError("Percussion track has no pitched fingering")
    if measure_end > len(track.measures):
        raise ValueError("Measure outside score")
    result = {
        "track_id": str(track_id),
        "measure_start": measure_start,
        "measure_end": measure_end,
        "source_id": "score",
        "provenance": "source_fact",
    }
    notes = []
    for measure in track.measures:
        if not measure_start <= measure.number <= measure_end:
            continue
        for voice_index, voice in enumerate(measure.voices):
            for beat_index, beat in enumerate(voice.beats):
                for note in beat.notes:
                    if len(notes) == 24:
                        return {**result, "notes": notes, "truncated": True}
                    notes.append(
                        {
                            "measure": measure.number,
                            "voice": voice_index,
                            "beat_index": beat_index,
                            "start_tick": beat.startInMeasure,
                            "duration_ticks": beat.duration.time,
                            "string": note.string,
                            "fret": note.value,
                            "midi": note.realValue,
                            "type": note.type.name,
                            "techniques": [
                                key for key in TECHNIQUES if getattr(note.effect, key, None)
                            ],
                        }
                    )
    return {**result, "notes": notes, "truncated": False}
