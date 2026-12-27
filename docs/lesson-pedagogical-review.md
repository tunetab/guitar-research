# Independent pedagogical review

Status: accepted for the bounded local teaching PoC after revision. The experienced self-taught guitarist now receives a sound-first introduction, a usable ear method, control-focused Practice, reproducible variations and a staged Jam. This is an independent content, provenance and implementation review; it is not an independent audio audition or browser interaction test.

## Evidence and musical accuracy

Read `AGENTS.md`, final `pedagogy.ts`, `Studio.tsx`, `MusicalWork.tsx`, `lesson.ts`, and `workspace/living-loving-maid/analysis/musical-context.json`. Independently parsed the supplied local `sources/guitar.gp3` using the existing backend environment and `guitarpro`, without fetching external music or adding source music to Git.

The four source excerpts have accurate base MIDI pitches, strings/frets and bounded provenance:

| Source selection | Independently verified |
| --- | --- |
| Guitar I, written measure 1, voice 0, event 0 | The selected octave is simultaneous and is a subset of a larger chord. Its upper note carries ghostNote. |
| Guitar I, written measure 1, events 9–11 | The selected three-note return is consecutive and in the stated order. |
| Guitar II, written measure 2, event 0 | The selected upper note has shiftSlideTo and is part of a three-note chord. |
| Guitar II, written measure 10, events 8–9 | The selected upper-register notes are consecutive; the second has BendType.bend. |

These facts do not authenticate a solo, a recording timestamp, an exact slide destination, an artist fingering, or the synthesized rhythm/articulation. Current copy preserves those boundaries. The aggregate context supports the stated score tempo and written measure count, candidate pulse estimates, and cautious A-centered interpretation with both thirds. Isolated intervals have correct standard-tuning positions and interval names.

## Every exercise and learner action

| Exercise | What the learner can do and verify |
| --- | --- |
| keep-time | Hear four pulses, maintain four silent beats, compare with the returning control note. The missing returning cue found in the initial review is fixed. |
| sing-find | Retain a heard pitch by singing and checking one note. Useful diagnostic, with application self-assessment clearly disclosed. The written A/location instructions make this a guided exercise rather than a blind test. |
| move-register | Compare octave registers, sing and locate the upper pitch, then transfer to another familiar note. Correct introduction to a relation the player may already use physically. |
| compare-color | Hear both minor and major third references, compare adjacent frets, and identify the changed pitch in familiar chord shapes. Both references are now reachable. |
| choose-finish | Construct a two-note gesture with a deliberate ending and silence; repeat it and describe one change. The new worked gestures below supply the previously absent reproducible model. |
| rhythm-variation | Count subdivisions aloud, keep foot pulse and move attacks to offbeats. Onbeat/offbeat models are accessible and separately labeled educational. |
| string-control | Alternate strings, mute the preceding string and contrast long/short articulation without changing tempo. Success is audible absence of unwanted ringing. |
| bend-target | Hear and fret E4/F#4, remember the whole-tone target, then compare an optional bend with the fretted target. Correct pitches and interval; the synthesis does not pretend to demonstrate an actual bend curve. |
| gesture-rhythm | Compare the explicit four-beat base gesture and a version with one displaced attack. A timing defect found during review was corrected: the half-beat intervening rest now places E on the “and” after 2 and the returning A on 3, with silence on 4. |
| gesture-ending | Compare a return to the starting note with a different final note, keeping rhythm constant. The model and altered version are both audible; the learner then invents a third ending. |
| selected-source Practice | Read source pitches separately from suggested fingers; compare accent, articulation and alternative locations of the same MIDI pitch. The control ladder adds an appropriately demanding route beyond elementary slow repetition. |
| Guided Jam | Carry the selected educational exercise from Improvisation, repeat the stable reference, vary one detail and produce an independent answer. Silent answer time is at least the reference duration; previous/final rounds can be retried. No microphone or adaptive evaluation is implied. |

## Cross-section judgment

Explore now presents listening before names and positions, with two audible references for the third comparison and an unrestricted sounding board before disclosure. Ear provides a five-step method for the learner-selected recording phrase, then explicitly labels the separate study-tone target whose hints and solution follow. The target can be heard before an attempt; target pitch highlighting remains hidden until solution disclosure.

Practice challenges control rather than assuming unfamiliarity with guitar mechanics: counted offbeats, string muting, dynamic direction, position alternatives and target-pitch bends. Improvisation supplies explicit note/rest durations and worked comparisons before independent invention. Generic transformation controls are suppressed for the worked gesture comparisons, preserving the one-change lesson. Selection carries into Jam, making repeat → vary → independent a direct continuation of the exercise.

Source facts, signal estimates and teaching choices remain separated. Model rhythms and bend targets are educational constructions; score excerpts are supplied-user material with bounded provenance. Transfer instructions describe concrete actions for another familiar phrase or recording, while uncertain harmonic compatibility is tested by listening.

## Remaining limits and small improvements

- Source excerpt players synthesize base notes sequentially without the source rhythm or effects. The source octave remains simultaneous in the tab and is described accurately; the player is explicitly a separate-note study aid.
- Self-assessment does not prove mastery. Completion remains learner-controlled, and the app does not hear or assess the response.
- The provenance summary should mention offbeat, target-pitch and short gesture exercises as well as intervals/quarters. One offbeat exercise instruction still uses internal example IDs instead of the visible Russian titles. These are minor copy refinements, not musical defects.
- Auditory verification remains separate: code inspection confirms MIDI-to-frequency mapping, explicit rests, sufficient answer windows and audio-context cleanup, but this reviewer did not capture or independently listen to device output. Browser autoplay, timbre and sample-level timing are not certified here.


## Follow-up

The implementation pass replaced the visible internal example IDs with listening instructions and expanded the provenance description to cover the authored exercises. An isolated A/Am chord comparison was added after the third explanation. Root browser verification exercised the comparison controls, progressive Ear hint, Practice bend ladder, worked variation and all three Jam response windows. Playback state was observed; device audio was not independently auditioned.
