# R3 — Musical Context contract

Status: READY_FOR_REVIEW. Contract approved by orchestrator before production implementation.

## Version 1.0

The persisted document is `workspace/living-loving-maid/analysis/musical-context.json` (ignored). It has these required top-level keys:

- `schema_version`: string `1.0`; `track_id`: stable local string.
- `sources`: list of `{id, kind: score|audio, path, sha256}`. Paths remain local, never become public download URLs.
- `facts.score`: `{title, artist, format, tempo_bpm, meter, measure_count, tracks, repeat_headers, markers}`. `meter` is a list of `{measure,numerator,denominator}` changes. Tracks have `{id,name,gm_program,percussion,tuning_midi,note_count,pitch_class_counts,rhythm_counts,technique_counts}`. Tuning is indexed from string 1 (highest) downward, MIDI integers. Note counts include source tie/ghost events; they are not performance attack counts.
- `facts.audio`: `{duration_seconds,sample_rate,channels}` from decoded file.
- `analysis.audio`: `{tempo_candidates,chroma,key_candidates,waveform,waveform_bins,onset_count,onset_method,beat_tracking,structure}`. Candidate scores are method scores, never confidence probabilities.
- `analysis.score`: `{pitch_class_counts,nominal_duration_seconds}`; duration is the written header duration at initial tempo, before repeat expansion.
- `interpretations`: list of `{claim,evidence:[source JSON pointers or fragment IDs],confidence: low|medium|high}`. Interpretations must not be copied into facts.
- `assumptions`: list of strings (empty unless explicitly used).
- `fragments`: bounded list of `{id,track_id,measure_start,measure_end,source_id,audio_start_seconds:null|number,audio_end_seconds:null|number,sync_status:unmapped|manual|verified}`. Audio bounds start null. No fabricated alignment.
- `limitations`: list of strings.

All schema collections may be empty when unsupported. Missing values are null, not invented defaults. Source score measure IDs are 1-based written measures. They are not recording bar numbers: this file packages large spans inside 6/2 measures. Do not silently relabel them 4/4.

## Bounded source retrieval

A tool may deterministically reopen the GP3 for a requested fragment. Maximum two written measures and 24 note events per call, maximum three distinct fragment references in a lesson. A note event contains `{measure,voice,beat_index,start_tick,duration_ticks,string,fret,midi,type,techniques}`. Derive MIDI from the matching string's open pitch plus fret; preserve tie/dead types. Duration is quarter-note 960 ticks, including dots/tuplets. Report `truncated` rather than silently losing events. No full score goes into the LLM prompt.

Chord diagrams (if supplied by the file), simultaneous pitch sets, and inferred harmonic labels remain distinct. A simultaneous pitch set is not automatically a named chord. Section names need marker or reviewed evidence; none exist in this file.

## Repeat and timing policy

Keep repeat headers losslessly, including raw `repeat_close` and alternatives. Production import must implement and test repeat semantics separately; do not make a linear audio timeline from untested expansion. Store written measure number and performed occurrence number separately if expansion is added. Repeats and odd meter encoding make a single tempo ratio insufficient. Current PoC supports explicit manual fragment audio boundaries; it claims no automatic synchronization.

## Interpretation from R1/R2

A-centered material is supported by score pitch counts and the largest audio chroma bin. Score includes both C and C#, frequent A/E dyads and D major triads: an A-centered rock/blues interpretation is defensible; an exclusive A-minor key or single scale is not. Basic spectral key estimation favors A minor but has substantial non-score energy and should not dictate the lesson. Distinguish A-major chord spelling from minor-pentatonic improvisational color.

Evidence and reproduction: see R1/R2 and `scripts/research/analyze_sources.py`. Research artifacts are aggregate evidence; production importer can implement this contract without rerunning exploratory research.

## Deterministic evidence mapping

`scripts/research/build_context.py` maps `research-evidence.json` into the version 1.0 document, without rerunning audio analysis. Source IDs equal kind (`score`, `audio`). `score.headers` become meter-change entries and repeat headers; counts and decoded metadata copy directly into facts. Method scores and waveform copy into analysis. Interpretations are authored explicitly with evidence pointers. Fragments start empty until selected using bounded source retrieval.

```sh
python scripts/research/build_context.py --evidence workspace/living-loving-maid/analysis/research-evidence.json --output workspace/living-loving-maid/analysis/musical-context.json
```
