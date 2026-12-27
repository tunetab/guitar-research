"""Generic normalized score context. Coordinates are written ticks at 960 ticks/quarter."""

import hashlib
from pathlib import Path

import guitarpro

from .score_repeats import unfold_measures

TPQ = 960
NAMES = "C C# D D# E F F# G G# A A# B".split()


def parse_score(path: Path) -> dict:
    score = guitarpro.parse(str(path))
    for track in score.tracks:
        for measure in track.measures:
            for voice in measure.voices:
                for beat in voice.beats:
                    change = beat.effect.mixTableChange
                    if change and change.tempo and change.tempo.value != score.tempo:
                        raise ValueError("Tempo changes are not supported by generated previews")
    visits = unfold_measures(score.measureHeaders)
    BPM = score.tempo

    def name(midi):
        return NAMES[midi % 12] + str(midi // 12 - 1)

    def effects(n):
        e = n.effect
        result = [
            k
            for k in (
                "ghostNote",
                "palmMute",
                "hammer",
                "vibrato",
                "letRing",
                "staccato",
                "accentuatedNote",
                "heavyAccentuatedNote",
            )
            if getattr(e, k, False)
        ]
        for k in ("bend", "slides", "harmonic", "trill", "tremoloPicking", "grace"):
            if getattr(e, k, None):
                result.append(k)
        return result

    tracks = []
    for track in score.tracks:
        measures = []
        for m in track.measures:
            events = []
            for vi, voice in enumerate(m.voices):
                for bi, beat in enumerate(voice.beats):
                    tick = beat.start - m.start
                    notes = []
                    for n in beat.notes:
                        midi = (
                            n.value
                            if track.isPercussionTrack
                            else track.strings[n.string - 1].value + n.value
                        )
                        notes.append(
                            {
                                "string": n.string,
                                "fret": n.value,
                                "midi": midi,
                                "pitch": name(midi) if not track.isPercussionTrack else None,
                                "type": n.type.name,
                                "velocity": n.velocity,
                                "duration_ticks": round(beat.duration.time * n.durationPercent),
                                "effects": effects(n),
                                "effect_parameters": {
                                    "bend_points": [
                                        {
                                            "position": p.position,
                                            "value": p.value,
                                            "vibrato": p.vibrato,
                                        }
                                        for p in n.effect.bend.points
                                    ]
                                    if n.effect.bend
                                    else [],
                                    "slides": [x.name for x in n.effect.slides],
                                    "left_finger": n.effect.leftHandFinger.name,
                                    "right_finger": n.effect.rightHandFinger.name,
                                },
                                "left_finger_source": n.effect.leftHandFinger.name,
                            }
                        )
                    events.append(
                        {
                            "id": f"{track.number}:{m.number}:{vi}:{bi}",
                            "tick": tick,
                            "quarter_position": tick / TPQ,
                            "duration_ticks": beat.duration.time,
                            "rest": not bool(notes),
                            "voice": vi,
                            "notes": notes,
                        }
                    )
            measures.append({"measure": m.number, "length_ticks": m.length, "events": events})
        tracks.append(
            {
                "id": track.number,
                "name": track.name,
                "gm_program": track.channel.instrument,
                "percussion": track.isPercussionTrack,
                "tuning": [s.value for s in track.strings],
                "measures": measures,
            }
        )

    headers = [
        {
            "measure": h.number,
            "length_ticks": h.length,
            "meter": [h.timeSignature.numerator, h.timeSignature.denominator.value],
            "repeat_open": h.isRepeatOpen,
            "repeat_close": h.repeatClose,
            "alternate": h.repeatAlternative,
        }
        for h in score.measureHeaders
    ]
    return {
        "tempo": BPM,
        "ticks_per_quarter": TPQ,
        "headers": headers,
        "playback_visits": [vars(v) for v in visits],
        "tracks": tracks,
        "score_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
