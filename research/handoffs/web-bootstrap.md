# Web bootstrap handoff

Status: READY_FOR_REVIEW

## Delivered

- React, TypeScript and Vite application in `web/`, with local API proxy to port 8000.
- Track Setup, Agent Run and Lesson routes at `/`, `/runs/{demo,research}` and `/lessons/{demo,research}`.
- Shared responsive studio layout, loading/error states, event payload inspector and basic lesson block rendering.
- Typed client for the agreed camelCase API contracts. Research content is fetched from the backend. No musical material is synthesized.
- Routing and label unit tests, dependency lockfile.

## Verification

- `cd web && npm run build` passed.
- `cd web && npm test` passed (2 tests).

## Remaining

R6 should refine the research-facing experience after R5 lesson and event payloads are accepted. Generic block details currently render as structured text. Audio controls require a backend-provided local audio URL. Browser integration with the final research data remains to be verified.
