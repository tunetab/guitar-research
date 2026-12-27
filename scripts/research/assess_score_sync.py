"""Assess local score/audio timing candidates without certifying alignment.

Run with the research environment. Only reads supplied files; no audio is generated.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import guitarpro
import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend/src"))
from guitar_lab.analysis.score_repeats import unfold_measures


def assess(score_path: Path, audio_path: Path, candidates_path: Path) -> dict:
    digest = hashlib.sha256(audio_path.read_bytes()).hexdigest()
    candidates = json.loads(candidates_path.read_text())["sources"]
    candidate = next((c for c in candidates if c["sha256"] == digest), None)
    if not candidate:
        raise ValueError("No global candidate for this exact audio file")
    song = guitarpro.parse(str(score_path))
    for track in song.tracks:
        for measure in track.measures:
            for voice in measure.voices:
                for beat in voice.beats:
                    change = getattr(beat.effect, "mixTableChange", None)
                    if change and getattr(change, "tempo", None) is not None:
                        raise ValueError(
                            "Tempo changes require a tempo-aware timing model"
                        )
    visits = unfold_measures(song.measureHeaders)
    drums = next(t for t in song.tracks if t.isPercussionTrack)
    onsets = sorted(
        {
            visit.playback_start_tick + beat.startInMeasure
            for visit in visits
            for voice in drums.measures[visit.measure - 1].voices
            for beat in voice.beats
            if beat.notes
        }
    )
    audio, rate = sf.read(audio_path, dtype="float32", always_2d=True)
    divisor = max(1, round(rate / 11025))
    mono = signal.resample_poly(audio.mean(axis=1), 1, divisor)
    _, times, spectrum = signal.stft(mono, fs=rate / divisor, nperseg=512, noverlap=384)
    flux = np.maximum(np.diff(np.abs(spectrum), axis=1), 0).sum(axis=0)
    hz = 50
    grid = np.arange(0, len(audio) / rate, 1 / hz)
    envelope = np.interp(grid, times[1:], flux)
    scale, offset = candidate["score_seconds_scale"], candidate["audio_offset_seconds"]
    mapping = candidate.get("mapping", [])
    if len(mapping) != len(visits) or any(
        m["measure"] != v.measure
        or m["occurrence"] != v.occurrence
        or abs(
            m["start_seconds"]
            - (offset + v.playback_start_tick / 960 * 60 / song.tempo * scale)
        )
        > 0.002
        for m, v in zip(mapping, visits, strict=True)
    ):
        raise ValueError("Global candidate uses a different score unfolding")
    expected = np.asarray(onsets) / 960 * 60 / song.tempo * scale + offset
    template = np.zeros(len(grid))
    indices = np.rint(expected * hz).astype(int)
    indices = indices[(indices >= 0) & (indices < len(template))]
    np.add.at(template, indices, 1)
    template = gaussian_filter1d(template, 1.8)

    def correlation(a, b):
        if a.std() == 0 or b.std() == 0:
            return 0.0
        return float(np.corrcoef(a, b)[0, 1])

    windows = []
    for start in np.arange(2, min(grid[-1], expected[-1]) - 12, 12):
        idx = np.flatnonzero((grid >= start) & (grid < start + 12))
        lags = np.arange(-50, 51)
        fits = []
        for lag in lags:
            shifted = idx + lag
            valid = (shifted >= 0) & (shifted < len(envelope))
            fits.append(correlation(template[idx[valid]], envelope[shifted[valid]]))
        best = int(np.argmax(fits))
        alternatives = [v for i, v in enumerate(fits) if abs(i - best) >= 13]
        windows.append(
            {
                "window_start_seconds": round(float(start), 2),
                "residual_lag_seconds": round(float(lags[best] / hz), 2),
                "peak_correlation": round(fits[best], 3),
                "alternative_peak": round(max(alternatives), 3),
            }
        )
    return {
        "status": "unverified",
        "audio_sha256": digest,
        "score_sha256": hashlib.sha256(score_path.read_bytes()).hexdigest(),
        "written_measures": len(song.measureHeaders),
        "playback_visits": len(visits),
        "unfolded_ticks": sum(v.length_ticks for v in visits),
        "score_initial_bpm": song.tempo,
        "global_candidate": {
            "scale": scale,
            "offset_seconds": offset,
            "fit": candidate["correlation"],
        },
        "windows": windows,
        "limitations": [
            "Drum-onset correlation can match periodic patterns at wrong bars.",
            "Local peaks are uncalibrated; no guitar or song-form alignment is verified.",
            "Constant score tempo assumed; alternate endings and nested repeats rejected.",
            "Manual anchor validation is required before publishing audio ranges.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = assess(args.score, args.audio, args.candidates)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(
        f"{result['playback_visits']} visits; {len(result['windows'])} windows; unverified"
    )


if __name__ == "__main__":
    main()
