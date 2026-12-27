# R5 — first offline research lesson

Status: VERIFIED after one correction cycle. See R5-lesson-review.md and R7-final-review.md.

## Actual execution

A Codex research agent authored a Russian lesson from the real aggregate context and one bounded GP3 query. This is **offline research**, not production LLM tool calling. No external API or paid provider was used. No API key, tariff or budget was needed. The requested role is SOL; runtime model identity/usage telemetry was not supplied to this task and is not invented.

Artifacts are in `workspace/living-loving-maid/runs/offline-001/`: `lesson.json`, `run.json`, `events.jsonl`, `metrics.json`, `configuration.json`. The lesson has five sections and fifteen blocks. It includes source limitations, rhythm listening, a small source-referenced dyad, chord-finding practice, isolated A-major chord diagram, pitch/function explanation, fretboard tones, improvisation and an original creative exercise. Unsupported form labels and solo phrases are explicitly withheld.

## Evidence available to reviewer

- `research/findings/R1-tab-research.md`, R2 and R3 reports.
- `workspace/living-loving-maid/analysis/research-evidence.json`: deterministic aggregate GP3/MP3 evidence and source hashes.
- `workspace/living-loving-maid/analysis/musical-context.json`: approved facts/algorithm/interpretation contract.
- `workspace/living-loving-maid/analysis/fragment-guitar-i-1.json`: actual bounded `read_fragment` result for track 2, written measure 1, 24 events, **truncated true**.
- Source copies `workspace/living-loving-maid/sources/guitar.gp3` and `original.mp3` remain local and ignored.

Only one source selection is used. It illustrates the simultaneous open fifth-string A2 and fourth-string fret-7 A3, with the upper event ghost-marked. It does not claim a whole riff was inspected. The TAB_FRAGMENT uses canonical evidence `score:2:1-1`, with null audio timestamps. Educational chord diagrams and untimed note comparisons are original basic exercises, explicitly distinguished from the recorded part.

## Validation and metrics

`backend/.venv/bin/python` successfully validated the actual lesson using `Lesson.model_validate_json`, the run using `AnalysisRun`, and the publication event using `AgentEvent`. The substantive musical review remains independent; schema success is not a quality verdict.

One actual bounded source-reader call was made during authoring. Other context was read from saved files. `toolCalls=1` counts that observed research query; it is not a production tool-calling trace. Token counts, API cost and total authoring duration are null. Publication event logs the actual validation; earlier actions were not timestamped, and no fabricated event chronology is created. The backend production offline runner was still under implementation when this handoff was made; these artifacts are a transparent research publication.

## Reviewer focus

Check tuning direction, A2/A3 fingering, the ghost flag, source-event count semantics, cautious A-centered interpretation, refusal to equate 72 BPM with 76/152 periodicity, and the absence of fake audio alignment. Confirm exercises are understandable and teach independent listening rather than merely copying tab. If defects are found, one targeted correction cycle is authorized.

## Single correction cycle following independent review

Applied D1–D4 from `R5-lesson-review.md` in one correction pass. D1 now identifies A as the isolated chord's root (основной тон), not tonal tonic. D2 explicitly labels the displayed A2/A3 subset as a reduction of a fuller simultaneous GP3 event. D3 defines a four-count repetition, count-in, eight groups and stable-pulse/even-volume goal; it explains ghostNote and separates the original exercise from source rhythm. D4 supplies an A-reference comparison method, isolated D voicing and convenient E3/A3 positions. Chroma terminology is explained in ordinary language.

Revalidated the corrected lesson with `Lesson.model_validate_json`: five sections, fifteen blocks. Source selection, evidence pointers, null audio boundaries and offline provenance remain unchanged. No additional generation/review loop or external API call occurred. The orchestrator checked the corrected lesson and the independent R7 reviewer accepted the corrections.
