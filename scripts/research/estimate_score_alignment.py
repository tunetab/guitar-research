"""Estimate a global score/audio fit. Results require listening validation."""
import argparse
import hashlib
import json
from pathlib import Path

import guitarpro
import numpy as np
import soundfile as sf
from scipy import signal


def estimate(score_path: Path, audio_path: Path) -> dict:
    song = guitarpro.parse(str(score_path))
    drums = next(t for t in song.tracks if t.isPercussionTrack)
    measures, onsets, tick = [], [], 0
    for header in song.measureHeaders:
        # This supplied score has measure-local repeats. Reject other repeat layouts.
        if header.isRepeatOpen and header.repeatClose < 0:
            raise ValueError("Multi-measure repeats need a separate unfolding strategy")
        for occurrence in range(max(header.repeatClose, 0) + 1):
            measures.append((header.number, occurrence + 1, tick, header.length))
            for voice in drums.measures[header.number - 1].voices:
                for beat in voice.beats:
                    if beat.notes:
                        onsets.append((tick + beat.startInMeasure) / 960 * 60 / song.tempo)
            tick += header.length
    audio, rate = sf.read(audio_path, always_2d=True)
    divisor = max(1, int(rate / 2000))
    mono = signal.resample_poly(audio.mean(axis=1), 1, divisor)
    _, times, spectrum = signal.stft(mono, fs=rate / divisor, nperseg=256,
                                     noverlap=216, boundary=None)
    flux = np.maximum(np.diff(abs(spectrum), axis=1), 0).sum(axis=0)
    grid = np.arange(0, len(audio) / rate, .02)
    envelope = np.interp(grid, times[1:], flux)
    envelope = (envelope - envelope.mean()) / (envelope.std() + 1e-8)
    best = (-float("inf"), 1.0, 0.0)
    for scale in np.arange(.94, 1.041, .001):
        template = np.zeros(len(grid) + 500)
        indices = np.rint(np.array(onsets) * scale * 50).astype(int)
        np.add.at(template, indices[indices < len(template)], 1)
        template = signal.convolve(template, signal.windows.gaussian(7, 1), mode="same")
        template = (template - template.mean()) / (template.std() + 1e-8)
        for offset in np.arange(-2, 3.001, .02):
            indices = np.arange(len(grid)) - round(offset * 50)
            valid = (indices >= 0) & (indices < len(template))
            fit = float(np.mean(envelope[valid] * template[indices[valid]]))
            if fit > best[0]:
                best = (fit, float(scale), float(offset))
    fit, scale, offset = best
    seconds_per_tick = 60 / song.tempo / 960 * scale
    return {
        "source": audio_path.name,
        "sha256": hashlib.sha256(audio_path.read_bytes()).hexdigest(),
        "duration_seconds": len(audio) / rate,
        "status": "algorithmic_estimate_unverified",
        "score_seconds_scale": scale,
        "audio_offset_seconds": offset,
        "correlation": fit,
        "mapping": [
            {"measure": measure, "occurrence": occurrence,
             "start_seconds": round(offset + start * seconds_per_tick, 3),
             "end_seconds": round(offset + (start + length) * seconds_per_tick, 3)}
            for measure, occurrence, start, length in measures
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", required=True, type=Path)
    parser.add_argument("--audio", required=True, type=Path, nargs="+")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = {
        "schema_version": "research-sync-1",
        "provenance": "algorithmic_estimate",
        "limitations": ["Global linear fit cannot track drift.",
                        "Percussion correlation does not verify guitar or section identity."],
        "sources": [estimate(args.score, path) for path in args.audio],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
