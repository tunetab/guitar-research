# R6 — Web studio

Status: READY_FOR_REVIEW

## Delivered

- React Router routes for setup, run and lesson, with responsive studio navigation.
- Research recording playback from the local audio endpoint and peak-envelope visualization from the Musical Context.
- Manual listening ranges validate against the loaded duration. Bounds remain unverified and are never inferred from score measures.
- Lesson section navigation, expandable hints and evidence references, tab display, bounded source-event inspection with note selection, fretboard and chord diagrams driven by lesson data.
- Run metrics, event list and payload inspector remain visible in the run workspace.

## Verification

From `web/`, `npm run build`, `npm run lint` and `npm test` passed. Three tests cover workspace routing, labels and listening-range validation. Node 22.13 or newer is required by the lint tooling.

## Limits

The waveform is a peak envelope and does not establish synchronization. Chord diagrams assume standard six-string open-position fingering. Browser playback depends on the local backend and browser MP3 support. The source inspector requests only the referenced bounded fragment.

## Setup follow-up

Track Setup now creates local tracks and uploads audio and Guitar Pro sources through the existing API. Agent model and phrase limit controls are previews. Analyze Track is disabled with an explanation because new-upload analysis execution is unavailable. Missing metrics display “Not available”. Build, lint and tests passed again.
