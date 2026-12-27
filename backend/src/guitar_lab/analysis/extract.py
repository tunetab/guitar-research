"""Local aggregate research; does not export a full note transcription."""

import collections

import guitarpro
import numpy as np
import soundfile as sf
from scipy import signal

PCS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def score_analysis(path):
    s = guitarpro.parse(str(path))
    tracks = []
    all_pc = collections.Counter()
    tempos = []
    for t in s.tracks:
        pc = collections.Counter()
        rhythms = collections.Counter()
        tech = collections.Counter()
        n = 0
        shapes = collections.Counter()
        for m in t.measures:
            for v in m.voices:
                for b in v.beats:
                    rhythms[str(b.duration.value) + (" dotted" if b.duration.isDotted else "")] += 1
                    if b.effect.mixTableChange and b.effect.mixTableChange.tempo:
                        tempos.append(
                            {"measure": m.number, "bpm": b.effect.mixTableChange.tempo.value}
                        )
                    vals = []
                    for note in b.notes:
                        n += 1
                        if not t.isPercussionTrack:
                            midi = t.strings[note.string - 1].value + note.value
                            pc[PCS[midi % 12]] += 1
                            vals.append(midi % 12)
                        e = note.effect
                        for k in [
                            "bend",
                            "slide",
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
                        ]:
                            if getattr(e, k, None):
                                tech[k] += 1
                    if len(vals) > 1:
                        shapes[",".join(PCS[x] for x in sorted(set(vals)))] += 1
        if not t.isPercussionTrack:
            all_pc.update(pc)
        tracks.append(
            {
                "id": str(t.number),
                "name": t.name,
                "gm_program": t.channel.instrument,
                "percussion": t.isPercussionTrack,
                "tuning_midi": [x.value for x in t.strings],
                "note_count": n,
                "pitch_class_counts": dict(pc),
                "rhythm_counts": dict(rhythms),
                "technique_counts": dict(tech),
                "top_pitch_class_sets": shapes.most_common(8),
            }
        )
    headers = [
        {
            "measure": h.number,
            "numerator": h.timeSignature.numerator,
            "denominator": h.timeSignature.denominator.value,
            "repeat_open": h.isRepeatOpen,
            "repeat_close": h.repeatClose,
            "repeat_alternative": h.repeatAlternative,
            "marker": h.marker.title if h.marker else None,
        }
        for h in s.measureHeaders
    ]
    ticks = sum(h.length for h in s.measureHeaders)
    return {
        "format": s.version,
        "title": s.title,
        "artist": s.artist,
        "album": s.album,
        "tempo_bpm": s.tempo,
        "measure_count": len(headers),
        "headers": headers,
        "tempo_changes": tempos,
        "tracks": tracks,
        "pitch_class_counts": dict(all_pc),
        "written_duration_seconds_at_initial_tempo": ticks / 960 * 60 / s.tempo,
    }


def audio_analysis(path):
    a, sr = sf.read(str(path), dtype="float32", always_2d=True)
    channels = a.shape[1]
    mono = a.mean(axis=1)
    # Downsample before spectral work; native duration and peaks retained.
    x = signal.resample_poly(mono, 1, 4)
    fs = sr / 4
    hop = 256
    _, tt, z = signal.stft(x, fs=fs, nperseg=2048, noverlap=2048 - hop, boundary=None)
    mag = np.abs(z)
    freq = np.fft.rfftfreq(2048, 1 / fs)
    valid = (freq > 65) & (freq < 2000)
    midi = np.rint(69 + 12 * np.log2(freq[valid] / 440)).astype(int)
    chroma = np.array([mag[valid][midi % 12 == i].sum() for i in range(12)])
    chroma /= chroma.sum()
    novelty = np.maximum(np.diff(mag, axis=1), 0).sum(axis=0)
    novelty -= novelty.mean()
    corr = signal.fftconvolve(novelty, novelty[::-1], mode="full")[len(novelty) - 1 :]
    lags = np.arange(max(1, int(fs / hop * 60 / 200)), min(len(corr), int(fs / hop * 60 / 50)))
    peaks, _ = signal.find_peaks(corr[lags])
    ranked = sorted(peaks, key=lambda p: corr[lags[p]], reverse=True)[:6]
    candidates = [
        {
            "bpm": round(float(60 * fs / hop / lags[p]), 2),
            "relative_periodicity": round(float(corr[lags[p]] / corr[0]), 4),
        }
        for p in ranked
    ]
    onsets, _ = signal.find_peaks(
        novelty, distance=int(0.12 * fs / hop), prominence=np.std(novelty)
    )
    major = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    keys = sorted(
        [
            {
                "key": PCS[i] + " " + mode,
                "profile_correlation": round(
                    float(np.corrcoef(chroma, np.roll(profile, i))[0, 1]), 4
                ),
            }
            for i in range(12)
            for mode, profile in [("major", major), ("minor", minor)]
        ],
        key=lambda k: k["profile_correlation"],
        reverse=True,
    )[:5]
    edges = np.linspace(0, len(mono), 401, dtype=int)
    wave = [
        round(float(np.max(np.abs(mono[left:right]))), 4) if right > left else 0
        for left, right in zip(edges[:-1], edges[1:], strict=True)
    ]
    return {
        "duration_seconds": round(len(a) / sr, 6),
        "sample_rate": sr,
        "channels": channels,
        "peak": float(np.max(np.abs(a))),
        "rms": float(np.sqrt(np.mean(a * a))),
        "tempo_candidates": candidates,
        "onset_count": len(onsets),
        "onset_method": "spectral flux peaks, 0.12 s minimum distance, std prominence",
        "beat_tracking": "not implemented; autocorrelation periodicity is not a beat grid",
        "chroma": dict(zip(PCS, map(float, chroma), strict=True)),
        "key_candidates": keys,
        "waveform": wave,
        "waveform_bins": 400,
        "structure": "not established; waveform is not a section segmentation",
    }
