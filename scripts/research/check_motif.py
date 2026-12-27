"""Count occurrences of a short pitch-set sequence in written score voices."""

import argparse

import guitarpro


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", required=True)
    parser.add_argument("--track", required=True, help="Guitar Pro track number")
    parser.add_argument("--pitches", type=int, nargs="+", required=True, help="MIDI pitches")
    args = parser.parse_args()
    if not 2 <= len(args.pitches) <= 6:
        parser.error("Use two to six pitches")
    song = guitarpro.parse(args.score)
    track = next((t for t in song.tracks if str(t.number) == args.track), None)
    if track is None or track.isPercussionTrack:
        parser.error("Choose a pitched track")
    target = [(pitch,) for pitch in args.pitches]
    count, first = 0, []
    for measure in track.measures:
        for voice in measure.voices:
            beats = [beat for beat in voice.beats if beat.notes]
            pitches = [tuple(sorted(n.realValue for n in beat.notes)) for beat in beats]
            for i in range(len(pitches) - len(target) + 1):
                if pitches[i : i + len(target)] == target:
                    count += 1
                    if len(first) < 4:
                        first.append((measure.number, beats[i].startInMeasure))
    print(f"Written occurrences: {count}; first (measure, tick): {first}")
    print("Rests, durations and note types are not compared. This does not identify a song section.")


if __name__ == "__main__":
    main()
