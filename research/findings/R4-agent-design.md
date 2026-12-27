# R4 — Guitar Tutor design

Status: READY_FOR_REVIEW. Minimal single tutor, local deterministic tools, provider adapter optional. No nested agent orchestration in the product. Offline research generation must be labeled honestly, with API token/cost fields null.

## Context and tools

Initial prompt receives title, source availability, tuning, score/audio duration and tempo distinction, limitations, and a compact summary (target 2 KB). It does not receive the complete score or entire waveform. Tool results are JSON with source IDs, evidence pointers, provenance class (`source_fact`, `algorithm`, `interpretation`, `assumption`), and `truncated` where relevant.

| Tool | Parameters | Result and limit | Purpose |
|---|---|---|---|
| get_track_overview | none | metadata, source IDs, tracks/tuning, discrepancies; 4 KB | Establish available evidence |
| get_audio_analysis | include_waveform=false | duration, tempo candidates, key candidates, limitations; 3 KB (waveform excluded from LLM) | Understand uncertainty |
| get_tab_overview | track_id optional | written meter changes, repeat flags, counts, technique counts; 5 KB | Select a track without full score |
| get_note_distribution | track_id optional | 12 pitch-class counts, source-event caveat; 2 KB | Support tonal reasoning |
| get_harmonic_context | none | reviewed interpretations with evidence/confidence; 3 KB | Avoid inventing harmony |
| get_measures | track_id, start, end | at most 2 written measures, 24 note events total, 6 KB, explicit truncation; notes/fingering/ticks/types/effects | Inspect a short user-supplied passage |
| get_fragment_reference | track_id, start, end | stable reference, source span, null/manual/verified audio bounds; 1 KB | Refer learner to local source without fabricating timestamps |

Technique summaries are already in tab overview; a separate technique tool adds no value. Waveform belongs in the UI API, not tutor context. `get_measures` should require an explicit valid pitched track, validate 1-based inclusive bounds and hard-limit output *before* serialization; string/fret/MIDI correspondence follows R3. Reject unknown tracks, reversed/out-of-range spans, and attempts to query all measures. Limit the whole run to 12 tool calls, three distinct note-bearing fragments and 24 KB cumulative tool text. A written 6/2 measure can be long: truncation is required even for one measure. Surface the truncation in the lesson if the passage cannot be fully assessed.

## Strategy and output

1. Read overview, tab overview and audio summary.
2. Compare tempo/meter representations; surface the unresolved discrepancy.
3. Read pitch distribution and reviewed harmonic context.
4. Optionally inspect up to three short source fragments, only when this improves an explanation. The three-fragment total can cover rhythm or lead; do not force three of each.
5. Produce validated Lesson JSON with title, summary, ordered blocks, fragment references and limitations. Each factual musical block carries evidence references. Exercises are original educational tasks, with no recognizable borrowed melody.

Blocks may include explanation, exercise, hint, fretboard, fragment, improvisation and limitations. Use already-approved product Lesson contract; do not introduce a second incompatible schema. A fragment block references stable fragment ID and notes only if supplied by bounded tool output. Avoid complete progressions or serial fragments that reconstruct the whole composition. A fretboard may show isolated chord/scale tones without timing. No generated audio is needed.

Sections requested by the user are goals, not mandatory fields: structure, rhythm, harmony, chord-finding, rhythm phrases, lead phrases, note functions, improvisation, creative exercise. Unsupported sections should explicitly say what is missing. In this source, “solo” and verse/chorus boundaries are unverified, so omit exact section claims. Context does not presently include note-level data: do not invent fingering examples. An original untimed A/D chord-finding exercise is supported as education, with inference labeled.

## Provider execution and metrics

Provider interface accepts initial context, tools, structured output contract, token/output limits and max calls. Validate tool requests and Lesson JSON. On exhausted budget, malformed data or provider failure, emit a typed error and preserve observed events. Never silently replace a failed production run with an offline lesson.

Observable events record tool name, safe arguments, duration, result size, evidence IDs, validation outcome and final completion. They contain no hidden reasoning. Production metrics record measured wall time and actual provider usage only. Cost is null unless a reliable configured tariff exists. Offline run configuration says `mode=offline_research`, provider/model usage and API cost null; code execution duration is not LLM API latency.

## Acceptance

Require: source paths resolve; every fragment references actual score bounds; no fabricated audio bounds; tuning/MIDI validation; uncertainty retained; bounded outputs; valid Lesson JSON; concrete playable educational exercise; no complete score generation. Prompt is `prompts/guitar-tutor.md`.
