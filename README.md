# Guitar Lab

A local research PoC for learning guitar through source backed musical analysis. The studio displays an offline Codex lesson, bounded GP3 evidence, the supplied recording and its measured waveform. No external model API is required.

The current lesson uses the user-supplied drum backing. See [the drum-backed lesson](docs/drum-backing-lesson.md).

The regenerated teaching scenario is documented in [Lesson Regeneration](docs/lesson-regeneration.md), with [independent pedagogical review](docs/lesson-pedagogical-review.md) and the [previous source snapshot](archive/lesson-v1/README.md).

The five-section learning demo is described in [the product guide](docs/product-experience.md). See the [independent review](docs/product-review-five-sections.md) and [screenshots](docs/screenshots/five-sections/).

## Run locally

Requirements are Python 3.12, uv, Node.js 22.13 or newer, and npm.

```sh
make setup
make research-setup
```

The current workspace already contains the private research artifacts. Start the services in separate terminals.

```sh
make backend
make web
```

Open [the studio](http://127.0.0.1:5173/) or [the research lesson](http://127.0.0.1:5173/lessons/research). API documentation is at http://127.0.0.1:8000/docs.

## Rebuild private artifacts

A fresh checkout needs the same user-supplied GP3 and MP3. They are deliberately excluded from Git. After installing the research group, run the following from the repository root with your local paths.

```sh
uv run --no-sync --project backend python scripts/prepare_research.py \
  --score /path/to/led-zeppelin-living_loving_maid.gp3 \
  --audio '/path/to/Living Loving Maid (She’s Just a Woman) - Led Zeppelin.mp3'
```

The script verifies source hashes against the reviewed annotations, copies the sources into the ignored workspace, computes Musical Context and publishes the authored offline lesson through a prepared provider. This replay records its own tool calls and local duration. It does not rerun Codex authorship. Choose a new `--destination` if the default directory already exists. Existing directories are never overwritten. For a different destination, set `GUITAR_LAB_RESEARCH_DIR` to its absolute path in `.env`.

The original offline experiment remains in `workspace/living-loving-maid/runs/offline-001`. Its API token counts, cost and total authoring duration are unknown. The tracked lesson draft contains educational text and references. The source excerpt is retrieved from the supplied GP3 when publishing.

## Checks

```sh
make test
make lint
cd web && npm test && npm run build
```

The backend exposes synthetic demo endpoints and read-only research endpoints. Local track uploads are supported. Starting a new automatic analysis from the setup page is not implemented. Audio ranges can be entered manually in the browser. They remain unverified and are not inferred from score measures.

See [research status](research/task-status.md), [final review](research/findings/R7-final-review.md), [architecture](docs/architecture.md) and [contracts](docs/data-contracts.md). Private music and generated analysis stay in the ignored workspace.

The optional provider adapter and its explicit activation requirements are documented in [tutor providers](backend/src/guitar_lab/tutor/README.md). No live provider is enabled by default. The full Russian report is in [research/final-report.md](research/final-report.md).
