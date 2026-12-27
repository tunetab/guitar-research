# R7 — independent final review

Status: VERIFIED for the limited local offline research PoC; partial against the complete automatic tutor vision. Reviewer did not author the implementation or lesson. No paid API was called and no implementation was changed. This review accepts the corrected lesson; the earlier R5 review's DEFECT status describes the pre-correction version.

## Evidence and checks

- Independently ran backend pytest: **12 passed**, with one upstream Starlette/httpx deprecation warning; Ruff passed.
- Independently ran web Vitest: **3 passed**; TypeScript/Vite production build and ESLint passed. These three tests exercise formatting/routing helpers and range validation, not rendered React components.
- Recomputed SHA-256 of both actual local sources: each matches the Musical Context, R1/R2 and reviewed annotations. Source GP3 and MP3 exist at the recorded local paths. Git tracks neither source; ignore rules cover both files and generated workspace results.
- Rebuilt the full aggregate Musical Context from both actual source files plus hash-bound reviewed annotations: **exact JSON object equality** with the saved context (31.1 seconds locally).
- Fresh bounded parsing of Guitar I, written measure 1 exactly equals the saved `fragment-guitar-i-1.json`, including 24 events and truncation. Source selection is real, rather than a synthetic fixture. No full score was passed through this review's text output.
- FastAPI TestClient returned 200 for research track, context, lesson, run, events and bounded fragment; MP3 range request returned **206**, 64 bytes, and total length **2,600,541** bytes. This establishes real local media serving; it is not an aural fidelity assessment.
- Replayed the corrected prepared lesson through `run_tutor` into `/private/tmp/guitar-r7-replay`: **COMPLETED**, seven observed tool calls, null API tokens and cost. This is a new prepared replay, not regeneration or remeasurement of the original offline authoring run.
- Inspected UI data flow, source inspector, diagrams, audio controls, manual ranges, hints, lesson navigation and metrics/error rendering. No browser interaction or rendered screenshot was performed by this reviewer; browser playback and visual usability remain only partially verified.

## R5 correction acceptance

All four targeted corrections are present in the actual local lesson JSON, not only in the report:

| Defect | Result |
| --- | --- |
| D1 | A is explicitly the isolated chord's root; the lesson does not assert tonal tonic from this example. |
| D2 | The A2/A3 display is explicitly two selected notes from a fuller simultaneous GP3 event, a reduced educational view; truncation and unmapped audio remain stated. |
| D3 | A four-count count-in, four-count repetition, eight groups and stable-pulse/even-volume goal are specified. ghostNote is explained and source articulation is distinguished from the original quarter-note exercise. |
| D4 | A reference is sounded separately before C/C# comparisons; a familiar or x–x–0–2–3–2 D voicing is supplied; isolated E3/A3 positions are correct. |

Accept as a limited source-backed listening/theory lesson. The original independent scores remain a historical assessment of the earlier version (4/4/4/3/4/5); no new blind student trial or aural validation supports a higher numerical score. The lesson has clear practice instructions and supports learner independence. It does not teach a verified source solo phrase or complete song form, and correctly discloses those omissions.

## What works

**Real:** local file upload/storage; deterministic GP3 aggregates and bounded source parsing; actual MP3 decoding/peak envelope and coarse spectral analysis; persisted Musical Context with source hashes; separation of facts, algorithm outputs and reviewed interpretation; seven bounded tutor tools; evidence/reference validation; prepared-provider loop with persisted events/errors; current offline research lesson; local media and JSON API; React lesson rendering and manual listening ranges.

**Partial:** musical analysis (no authoritative key/progression/sections); score representation (written headers and bounded note queries rather than expanded performance timeline); rhythm analysis (periodicity candidates and onsets rather than validated beats); tutor execution (injectable provider protocol and prepared replay rather than a live model adapter); source fragment/lesson visual correctness (code/build/API verified, browser usability unverified); manual alignment (transient listening controls rather than durable reviewed fragment mappings); reproducibility from a clean checkout.

**Demo:** `/api/demo/*` synthetic track/run/lesson are separately labelled fixtures. Prepared replay is a deterministic demonstration of the bounded loop, not an autonomous musical reasoning experiment. The real `offline-001` lesson was authored in Codex research, and its sparse publication event is not a fabricated complete production trace.

**Unimplemented:** external LLM provider/network integration; automatic source/recording synchronization; repeat expansion into performed occurrences; validated beat grid; verified formal sections or solo phrase selection; audio pitch transcription/stem separation; persistent UI alignment editing; end-to-end rendering/playback tests. These omissions must not be presented as working automatic analysis.

## Architecture, limits and resource use

The FastAPI/local JSON + React architecture is appropriately small. Optional research dependencies keep normal API setup light. Musical Context avoids pretending score ticks are recording seconds. The GP3 has 19 unusually encoded written measures and raw repeat flags; MP3 length is about 162.534 s. Initial score tempo 72 and audio periodicities near 76/152 are not equivalent validated measurements. A-centered mixed major/minor educational interpretation is cautious and supported; exclusive A-minor key is not established.

Tutor tools enforce at most 12 calls, three distinct source spans, one or two consecutive written measures, 24 note events per query, individual byte limits and 24,576 cumulative tool-output bytes. Initial summary and lesson byte limits are present; fingering/MIDI checks and mapped-audio validation are substantive. The output-token value is passed to the provider contract but is not itself a tokenizer-based hard limit; the runner's 64 KiB JSON cap is the local hard bound. Actual API usage/cost and original research authoring duration are unknown, correctly null. The prepared replay runtime must not be reported as model latency. No unnecessary music generation, external music fetch or paid model call was observed.

## Explicit remaining defects

1. **Medium — clean-checkout reproduction is incomplete.** README's `make setup` installs default/dev dependencies, whereas real extraction and the source inspector need `make research-setup`. The tracked repository excludes the generated offline lesson/run/track artifacts and does not provide a complete publication/bootstrap recipe for recreating the current research UI from supplied sources. The extractor and CLI commands exist, so the current workspace works, but another checkout cannot reproduce the demonstrated lesson solely by following README. Preserve source privacy while documenting the research dependency step, import/annotation commands, required artifact layout and how a separately supplied prepared lesson is published.
2. **Low — UI verification coverage falls short of requested checks.** No rendered lesson-block, hint, source-selection or missing-data component test exists. Current helper tests and successful build do not establish browser behavior. Add focused rendering tests and one local playback/source-inspector smoke verification before describing the entire UI as independently accepted.
3. **Low — R5 experiment status text is stale.** Its opening says independent review is pending, although the review and correction cycle now exist. Treat the correction section plus this R7 acceptance as authoritative and update summary/status artifacts before final reporting.

These do not block showing the existing local limited demo. They prevent an unqualified claim of fully reproducible automatic tutor acceptance.

## Hypotheses

**Supported:** supplied GP3 yields useful deterministic evidence without an LLM; a small bounded source query plus aggregate context can support a useful offline educational lesson; real media playback and lesson data can share a simple local UI; null sync bounds permit an honest demonstration without automatic alignment.

**Refuted:** written measure count/initial GP tempo alone are sufficient to map this score directly onto recording time; this run demonstrates a production model agent or measured API economics; a schema-valid lesson alone establishes musical or pedagogical quality.

**Unknown:** correctness/completeness of the third-party tab against the recording; actual perceived beat grid and definitive key/progression; automatic lesson-generation quality, latency and cost; generalization across songs; learner outcomes; browser/media behavior on other platforms. No fabricated certainty is warranted by this one offline run.

## Orchestrator follow-up

The clean-checkout defect was addressed with `make research-setup`, the tracked lesson draft without source tab and `scripts/prepare_research.py`. A full rebuild from the supplied sources into a separate directory completed successfully. README now documents the procedure.

Eleven rendered component tests were added, bringing the web suite to 14 passing tests. The orchestrator opened the real lesson in a browser, inspected source events, and started and paused the audio. The UI now stores manually entered fragment ranges in browser localStorage with an unverified label. These changes were checked by the orchestrator after the independent review.

The orchestrator also requested an injected Chat Completions adapter after the review. Its synthetic client tests pass without network calls. Live provider compatibility, pricing and musical quality remain unverified.
