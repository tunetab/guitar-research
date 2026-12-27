"""Render selected score events as simple, unaligned teaching WAV previews."""

import wave
from pathlib import Path


def render_preview(raw, path: Path):
    import numpy as np

    rate = 22050
    seconds_per_tick = 60 / raw["tempo_bpm"] / raw["ticks_per_quarter"]
    duration = raw["duration_ticks"] * seconds_per_tick
    if not 0 < duration <= 60:
        raise ValueError("Preview duration outside supported range")
    samples = np.zeros(int((duration + 0.1) * rate), dtype=np.float64)
    for note in raw["events"]:
        if note["type"] in ("dead", "tie"):
            continue
        start = int(note["start_tick"] * seconds_per_tick * rate)
        length = min(int(note["duration_ticks"] * seconds_per_tick * rate), len(samples) - start)
        if length <= 0:
            continue
        t = np.arange(length) / rate
        frequency = 440 * 2 ** ((note["midi"] - 69) / 12)
        signal = (
            np.sin(2 * np.pi * frequency * t)
            + 0.25 * np.sin(4 * np.pi * frequency * t)
            + 0.1 * np.sin(6 * np.pi * frequency * t)
        )
        envelope = np.minimum(1, t / 0.006) * np.exp(-3 * t)
        envelope *= np.minimum(1, (length / rate - t) / 0.025)
        samples[start : start + length] += signal * envelope
    peak = max(1.0, float(np.max(np.abs(samples))))
    pcm = (samples / peak * 26000).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm.tobytes())
