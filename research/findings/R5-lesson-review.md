# R5 independent lesson review

Status: DEFECT — one bounded correction cycle recommended before acceptance.

Reviewed `workspace/living-loving-maid/runs/offline-001/lesson.json` against `analysis/musical-context.json`, `analysis/research-evidence.json`, and the saved 24-event `analysis/fragment-guitar-i-1.json`. No implementation or lesson was changed. Review is of source consistency and pedagogy, not an independent aural transcription or proof that the supplied tab faithfully represents the recording.

## Scores (1–5)

| Criterion | Score | Concrete basis |
| --- | --- | --- |
| Musical correctness | 4 | Standard guitar tuning, A2/A3 octave mapping, C3/C#3 positions, A-major diagram and major/minor-third explanation are correct. A is the largest score pitch-class count and audio chroma bin. Calling A the tonic merely inside an isolated chord confuses harmonic root with tonal tonic. |
| Reliability | 4 | Four tracks, 19 written measures, unusual meters, 72 BPM, 162.534 s duration, and Guitar II technique totals agree with stored evidence. All 14 JSON-pointer references resolve. Tempo/key estimates and absent synchronization are clearly qualified. The selected dyad is a reduction of a larger source event and should be explicitly labelled as such. |
| Pedagogical value | 4 | Listening before naming sections, separating pulse from accents, comparing thirds and recording an original response support understanding. The lesson does not explain ghost-note execution, despite making that source marking salient; the rhythm exercise also lacks an unambiguous unit for its eight repetitions. |
| Practical applicability | 3 | Exercises can be played without external services and avoid fictitious timestamps. A beginner lacks a D voicing or locations for the E/A response, a clear sustained A reference for comparing thirds, and a count-in/completion target. No source solo phrase or validated song rhythm is taught, which is an honestly declared scope limitation. |
| Quality of explanation | 4 | Facts, estimates and educational examples are usually visibly separated; the two time scales are explained well. Terms such as chroma bin and ghostNote are unexplained. The TAB block's description could be mistaken for the entire opening sonority. |
| Learner independence | 5 | Student generates section labels, tests single bass notes, records confidence, compares major/minor color and creates original material. Tab use is bounded; no full transcription is substituted for listening. |

## Verified details and references

- The bounded fragment is track `2`, written measure 1, 24 note events, `truncated=true`. Its first event contains the stated open fifth-string A2 and fourth-string fret-7 A3 simultaneously; the upper note has `ghostNote`. Additional simultaneous upper notes are present. The displayed dyad is a valid subset, not the complete event.
- `score:2:1-1` agrees with the fragment range and the Musical Context fragment entry. It is a custom score reference, not a JSON pointer. Its validity was checked against the saved fragment; this does not prove that the UI resolves it.
- Fretboard MIDI values 45, 48, 49 agree with standard fifth-string tuning. The A diagram contains only A, C# and E pitch classes, with octave duplication.
- Guitar II counts 42 slide-marked and 6 bend-marked note events match the evidence. These are counts of parser markings, not validated audible techniques or complete solo phrases.
- No audio start/end boundaries are invented. The record's waveform, periodicity and key candidates do not establish formal sections or a beat grid. The lesson correctly declines those claims.

## Actionable defects

1. **D1, medium: distinguish root from tonic.** In harmony / “Роль терции”, replace the role of A in the isolated chord with “основной тон”; a tonic requires a tonal context. Keep the existing caveat about the unconfirmed progression.
2. **D2, medium: label the source reduction.** In rhythm / TAB_FRAGMENT, state explicitly that only two selected voices of a fuller simultaneous GP3 event are displayed. Explain that this is a reduced educational view; do not imply that the complete opening sonority consists solely of the octave. Existing measure/truncation warnings should remain.
3. **D3, low: make practice instructions reproducible.** Define one repetition as a four-count group, count in, specify eight groups and a success criterion (stable pulse and even volume). Explain ghostNote in ordinary language and distinguish its source marking from the invented even-quarter exercise. No source rhythm needs to be reconstructed.
4. **D4, low: supply a clear comparison setup.** For the isolated-third exercise, ask the learner to sound an A reference before each separate C/C# comparison, or sustain that reference if convenient. Provide a simple isolated D fingering or explicitly let the student use a familiar D voicing. Give one convenient position for the isolated E/A response if the lesson targets beginners. These are general educational aids, not claims about the recording.

## Scope and acceptance

The missing full form, selected solo phrase and verified recording rhythm are declared omissions permitted by the specification when evidence is insufficient. They limit this lesson's usefulness as a song lesson; they are not reasons to fabricate material. No major factual contradiction with saved evidence was found. Accept as a limited offline research lesson after D1–D2; D3–D4 improve usability within the same single correction cycle. Do not describe this review as validation of automatic musical understanding or production-agent quality.
