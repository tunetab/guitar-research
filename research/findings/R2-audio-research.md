# R2 — supplied MP3 research

Status: READY_FOR_REVIEW.

Analyzed the actual supplied MP3 locally, without source separation, model downloads, paid APIs or transcription. SHA-256 `7e947f854b915b8ebe893e5d2958622263622b1742042962e4b497c32fa5d7c4`. Decoded using libsndfile via soundfile 0.14; spectral calculations use NumPy 2.5.5 and SciPy 1.18.1. macOS afinfo independently identifies MP3, 128000 bit/s, stereo, 44100 Hz and approximately 162.5338 seconds.

Decoded duration is **162.533878 s**, sample rate **44100 Hz**, **2 channels**. Full-file sample peak 0.74178, RMS 0.06542. Exported waveform has 400 peak-envelope bins, useful for navigation but not an exact sample waveform. Audio is downmixed then downsampled fourfold for 2048-point STFT, hop 256, for inexpensive research.

Spectral-flux autocorrelation candidates: **76.00 BPM** (relative periodicity 0.8303), **152.00** (0.7895), 99.38 (0.7233), 61.52 (0.6933). Half/double ambiguity is explicit. These are periodicities, not validated beats or confidence probabilities. Source GP tempo 72 differs from the strongest audio candidate; do not stretch the entire score by this ratio and claim sync. No beat-grid tracker is implemented. A simple flux peak detector finds 556 onsets, with 0.12 s minimum distance and one-standard-deviation prominence. These include mixed instrument attacks; neither count nor peaks identify guitar notes.

The largest coarse chroma bin is A (0.1270). Profile matching ranks A minor 0.5246, F major 0.3370, A major 0.2363, D major 0.2360, G major 0.1863. This crude global FFT-bin assignment has leakage, tuning and harmonic contamination (notably G#/A#/B energy). It cannot establish an exclusive key or scale. Score evidence supports an A-centered interpretation with both thirds; retain that nuance. No audio pitch transcription or definitive chord sequence is produced.

Section segmentation is **not established**. Waveform energy alone cannot establish verse/chorus/solo boundaries. No authoritative timestamps are available. Musical Context leaves fragment audio bounds null and exposes manual mapping. Useful lesson data: real playback, honest waveform, approximate pulse candidates, source/audio discrepancies. Avoid: generated chord labels as facts, inferred beats as exact guitar attacks, unreviewed section names, automatic score synchronization.

Reproduce (install PyGuitarPro, numpy, scipy, soundfile into a project environment first):

```sh
python scripts/research/analyze_sources.py --score /path/to/led-zeppelin-living_loving_maid.gp3 --audio '/path/to/Living Loving Maid (She’s Just a Woman) - Led Zeppelin.mp3' --output workspace/living-loving-maid/analysis/research-evidence.json
```

This research used `PYTHONPATH=/private/tmp/guitar-research-deps` for locally installed dependencies because the project environment was not yet initialized. The script accepts any actual file paths. No extra music was fetched.
