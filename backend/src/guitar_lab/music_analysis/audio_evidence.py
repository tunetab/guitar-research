"""Independent audio change candidates; never assumes score/audio alignment."""

import hashlib
from pathlib import Path
from statistics import median


def audio_candidates(path: Path):
    import numpy as np
    import soundfile as sf
    from scipy.signal import find_peaks, resample_poly

    features = []
    with sf.SoundFile(path) as source:
        rate = source.samplerate
        duration = len(source) / rate
        channels = source.channels
        # One-second aggregate spectra are audio-time evidence only.
        for block in source.blocks(blocksize=rate, dtype="float32", always_2d=True):
            x = block.mean(axis=1)
            x = resample_poly(x, 1, 4)
            spectrum = abs(np.fft.rfft(x, n=max(2048, len(x))))
            freq = np.fft.rfftfreq(max(2048, len(x)), 4 / rate)
            valid = (freq >= 65) & (freq <= 2000)
            pcs = np.rint(69 + 12 * np.log2(freq[valid] / 440)).astype(int) % 12
            chroma = np.bincount(pcs, weights=spectrum[valid], minlength=12)
            chroma /= max(float(chroma.sum()), 1e-12)
            features.append([*chroma, float(np.sqrt(np.mean(x * x)))])
    width = max(1, int(len(features) ** 0.5))
    novelty = []
    matrix = np.asarray(features)
    for i in range(1, len(features)):
        left = matrix[max(0, i - width) : i].mean(axis=0)
        right = matrix[i : i + width].mean(axis=0)
        novelty.append(float(np.abs(left - right).mean()))
    center = median(novelty) if novelty else 0
    mad = median(abs(n - center) for n in novelty) if novelty else 0
    peaks, _ = find_peaks(novelty, height=center + mad)
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return {
        "name": path.name,
        "sha256": digest,
        "duration_seconds": round(duration, 3),
        "channels": channels,
        "sample_rate": rate,
        "alignment": "unverified",
        "method": "one-second chroma/RMS window novelty; independent audio-time candidates",
        "candidates": [{"seconds": int(i) + 1, "novelty": round(novelty[i], 5)} for i in peaks],
    }
