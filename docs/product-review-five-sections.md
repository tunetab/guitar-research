# Five-section product review

Status: ACCEPT the bounded local demo. No blocking defect found in the reviewed scope. The two minor findings were corrected and independently rechecked.

## Independent verification

Reviewed the running application at `http://127.0.0.1:5173/` using an independent in-app browser, plus `Studio.tsx`, `MusicalWork.tsx`, `lesson.ts`, and the existing R1/R3 evidence contracts. This review exercised all five section routes, shared fragment selection, Ear disclosures, Practice provenance, and AI Jam controls. It did not independently audition the audio output, measure sample-level timing, complete a mobile or keyboard-only walkthrough, or reopen the GP3 to authenticate newly added individual events. Audio generation is verified by implementation inspection and observed playback state, not independent listening.

## Accepted behavior

- The lesson has five named sections: Explore, Ear, Practice, Improvisation, AI Jam. The landing entry goes to Explore. A persistent recording player remains available across them.
- Selecting fragment 3 in Explore carries that fragment into Ear, Practice, and Improvisation. The same selection survives page navigation/reload through local progress. Ear hides fragment titles and does not initially expose tab or the solution.
- Ear reveals first note, interval, direction, and fretboard area in separate steps. A further explicit action opens the solution. Retry resets disclosure. The visible attempt checkbox is self-report; the application makes no automatic assessment claim.
- Practice presents string/fret source positions separately from teacher-suggested fingers and hand position. The slide example explicitly leaves its target unspecified; the bend example says the synthesized base notes do not reproduce the bend curve. Teaching tempos and note durations are distinguished from the recording.
- Improvisation asks for a controlled change to the same fragment, with an explicit manual success criterion. The A-minor-pentatonic palette is named as a set to test by ear, and isolated A/Am chords remain educational comparisons.
- AI Jam visibly transitions from “Слушай партнёра” to “Твоя очередь”, offers pause, resume from phrase beginning, next phrase, and stop. These controls were exercised; stop returns to idle. The scheduler contains explicit rests plus four silent response beats before the next prepared call. Local oscillator synthesis, finite authored prompts, and no microphone or model invocation are clear in source and learner copy. It does not claim adaptive listening.
- Explore initially showed an unavailable metadata message while recording duration loaded. After the implementation correction, independent recheck showed the actual local title, waveform, and no unavailable status.

## Specific findings

1. **Resolved — duplicate Improvisation palette controls.** The redundant outer row was removed. Independent browser recheck found exactly one “Гамма” button and one palette row inside the fretboard.
2. **Resolved — Explore count copy.** Independent browser recheck confirmed the subtitle now says “четыре коротких фрагмента”, matching the four selectable fragments.
3. **Verification limit — audible result.** Visible AI Jam state and scheduler logic support call-and-response timing, but this reviewer did not capture or listen to the output. Do not describe this report as independent aural validation.

## Evidence boundary

The musical passport separates score facts, algorithmic pulse candidates, and educational interpretation. It preserves the absence of authoritative section/solo markers and automatic score/audio alignment. Source fragments are bounded and identify track and written measure; slide/bend excerpts are explicitly not a confirmed solo. No source recording or full note sequence was added by this review. New event-level claims remain attributable to the supplied-score extraction and should retain that provenance.
