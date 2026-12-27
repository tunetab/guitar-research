# Backend bootstrap

Status: READY_FOR_REVIEW

## Delivered

- FastAPI application in `backend/src/guitar_lab`, Pydantic contracts and synthetic demo fixtures.
- Local track creation and multipart source uploads stored under `workspace/uploads`.
- Read-only research endpoints for track, run, events, lesson, context and explicitly recorded local audio.
- `backend/pyproject.toml` and `backend/uv.lock`; root Makefile and environment example.

## Local API and storage

Start with `make backend`; inspect `/docs` for OpenAPI. Demo endpoints are
`/api/demo/{track,run,events,lesson}`. Research endpoints are
`/api/research/{track,run,events,lesson,context,audio}`. The reader uses
`workspace/living-loving-maid/track.json`, `analysis/musical-context.json` and
`runs/{runId}/{run.json,events.jsonl,lesson.json}`. Configure paths and run
selection through the variables in `.env.example`. Without a selected run the
last sorted run directory is used. Audio comes from the configured path or an
AUDIO storage key inside the research directory.

Track uploads use `POST /api/tracks` then `POST /api/tracks/{id}/sources`
(multipart fields `type` and `file`), and `GET /api/tracks/{id}` retrieves
metadata. Analysis execution is not implemented in the bootstrap.

## Verification

`backend/.venv/bin/pytest -q`: 3 passed. `backend/.venv/bin/ruff check backend`:
passed. Tests cover synthetic contracts, upload persistence and research reads.
The installed Starlette test client emits an httpx deprecation warning.
No paid API or source recording was used.
