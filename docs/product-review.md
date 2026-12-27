# Product experience review

Status: ACCEPT the bounded offline product demo, with the verification limits and low-priority improvements below.

## Review method and limits

Independent review of the Russian product brief, `web/src/product`, the saved Musical Context/fragment evidence and screenshots captured from the running app at `http://127.0.0.1:5173/`. The reviewer attempted direct browser access: this agent's CUA inventory exposed no browser provider (Chrome/iab unavailable). Native Safari was left untouched after an activity conflict. Therefore this document does **not** claim an independent interactive browser walkthrough. The implementation agent separately reported an actual browser walkthrough: start, hint, solution, retry, all seven manual completion actions to 7/7, reset, phrase tab, Jam palette/fret selection and rhythm pulse. These interaction observations are attributed to that walkthrough, not to independent reviewer execution.

## What works

- The landing screenshot presents a music lesson with strong song identity, original record artwork, readable duration/difficulty and a prominent start action. Research output does not compete with the learner's task.
- Listen and ear screenshots show a clear stage title, explicit listening and playing instructions, topic navigation and a persistent recording player with a loaded 2:42 duration. The ear exercise starts with an unmarked fretboard, preserving discovery.
- Source inspection shows separate stages, manual completion, saved progress, repeated attempts, progressive hints and solutions, adjustable playback and manual audio loops. There is no claim of microphone assessment.
- A2/A3 locations, A–E fifth and A–C/C♯ thirds, and A/Am diagrams are consistent with standard tuning. Educational quarters are distinguished from song rhythm. The two tiny source examples are labelled reductions without source durations or recording synchronization; no complete riff or solo is claimed.
- Jam screenshot shows a large legible 13-fret board, highlighted A minor pentatonic, selected open A and an always-visible scope qualification. Source inspection confirms isolated note playback, three distinct palettes and changing tasks.
- Rhythm screenshot shows a running four-beat indicator, explicit unsynchronized-practice label, tempo slider and manual completion criterion. Finish screenshot confirms a visible 7/7 completed state with revisiting, Jam and reset actions. Harmony and phrase screenshots preserve the learn-before-reveal approach.

- Research screenshot confirms the separate technical studio remains accessible with track setup, run and lesson actions. Its visual language is distinct from the learner experience.

## Specific findings

1. **Resolved — active Jam palette qualification.** The scale explanation was initially hidden in the solution. Source recheck confirms an always-visible caption now names A minor pentatonic and asks the learner to check it against the chosen section. Interval and chord palettes also name their educational content.
2. **Resolved — phrase fingering reveal.** Source recheck confirms exact practice locations moved inside the reveal; the closed state now invites listening/discovery. The separate ear exercise also preserves its answer.
3. **Low — loop entry requires exact seconds.** Numeric start/end fields work for a reproducible PoC but are less approachable than “set start/end here” actions while listening. Add current-position shortcuts in a future pass.
4. **Low — rhythm pulse is visual only.** The four-beat indicator is useful, but a learner looking down at the guitar cannot hear the training pulse. An optional isolated metronome click would improve hands-on practice; this is not required for truthful scope.

## Acceptance basis

The visual direction and authored lesson structure satisfy the intended move from research report to educational product. Musical claims checked here stay within the supplied evidence and isolated educational material. The separate browser walkthrough reports progressive disclosure, palette changes, rhythm, completion and reset working; screenshots corroborate the relevant UI states and `/research` separation. Playback metadata is loaded, but this reviewer did not independently audition audio or time a loop boundary. Mobile, keyboard-only use and independent aural transcription were not validated. No remaining blocker was identified within this review scope.
