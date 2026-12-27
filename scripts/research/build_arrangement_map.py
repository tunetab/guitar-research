"""Build a written-score guitar map. Exact repeats use normalized note events.

Different but similar measures remain distinct patterns with a suggested
variation relationship. Empty parsed measures are rests; missing measures
are unknown. No recording alignment is inferred.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

import guitarpro


def build(path):
    song = guitarpro.parse(str(path))
    patterns, parts = {}, []
    variations = {}
    for track in song.tracks:
        if track.isPercussionTrack or track.number not in (2, 3):
            continue
        part = {"id": "guitar-i" if track.number == 2 else "guitar-ii",
                "track_id": str(track.number), "title": "Ритм-гитара" if track.number == 2
                else "Соло-гитара", "occurrences": []}
        seen, counters = {}, {}
        for index, header in enumerate(song.measureHeaders):
            start = sum(h.length for h in song.measureHeaders[:index])
            end = start + header.length
            occurrence = {"start_tick": start, "end_tick": end, "measure": index + 1}
            if index >= len(track.measures):
                part["occurrences"].append({**occurrence, "state": "unknown"})
                continue
            # GuitarPro effect repr can contain object addresses; use explicit flags.
            events = []
            for vi, voice in enumerate(track.measures[index].voices):
                for beat in voice.beats:
                    for note in beat.notes:
                        flags = tuple(k for k in ("bend", "slides", "hammer", "palmMute",
                                      "vibrato", "staccato", "letRing", "harmonic")
                                      if getattr(note.effect, k, None))
                        events.append((beat.startInMeasure, beat.duration.time, vi, note.string,
                                       note.value, note.type.name, flags))
            if not events:
                part["occurrences"].append({**occurrence, "state": "rest"})
                continue
            signature = (header.length, tuple(sorted(events)))
            if signature not in seen:
                kind = "Рифф" if track.number == 2 and index == 0 else (
                    "Ритм" if track.number == 2 else "Фраза")
                counters[kind] = counters.get(kind, 0) + 1
                ident = f"g{track.number}-{hashlib.sha256(repr(signature).encode()).hexdigest()[:12]}"
                tokens = signature[1]
                related = None
                best = .8
                for other, oid in seen.items():
                    ratio = difflib.SequenceMatcher(None, tokens, other[1], autojunk=False).ratio()
                    if ratio > best:
                        best, related = ratio, oid
                label = f"{kind} {counters[kind]}"
                if related:
                    root = patterns[related].get("variation_of") or related
                    related = root
                    variations[root] = variations.get(root, 0) + 1
                    label = patterns[root]["label"] + f" · вариация {variations[root]}"
                patterns[ident] = {"id": ident, "label": label, "part_id": part["id"],
                                   "variation_of": related}
                seen[signature] = ident
            part["occurrences"].append({**occurrence, "state": "pattern",
                                        "pattern_id": seen[signature]})
        parts.append(part)
    return {"schema_version": "guitar-arrangement-1",
            "score_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "patterns": list(patterns.values()), "parts": parts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(build(args.score), ensure_ascii=False, indent=2) + "\n")
