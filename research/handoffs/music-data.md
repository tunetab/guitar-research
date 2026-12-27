# Music data implementation

Status: READY_FOR_REVIEW

## Delivered

- `backend/src/guitar_lab/analysis/importer.py` builds schema 1.0 from local GP and audio sources using the deterministic aggregate extraction in `extract.py`.
- Generic imports have no inferred claims or selected fragments. Explicit reviewed annotations in `research/annotations/living-loving-maid.json` are checked against source SHA-256 and bounded to three references of at most two measures each.
- `guitar_lab.analysis.fragments.read_fragment(path, track_id, measure_start, measure_end)` returns at most 24 source note events and an explicit truncation flag, with source provenance and written timing. It rejects invalid ranges and percussion.
- Generated `workspace/living-loving-maid/analysis/musical-context.json` from the actual local sources. The reviewed A-centered interpretation and guitar-i-m1 reference are included. No audio synchronization is claimed.
- Research dependency pins are in `backend/src/guitar_lab/analysis/requirements.txt`; backend owner is coordinating the uv research group.

## Reproduce

From the repository root with research dependencies installed in the backend environment:

```sh
PYTHONPATH=backend/src python -m guitar_lab.analysis.importer \
  --score workspace/living-loving-maid/sources/guitar.gp3 \
  --audio workspace/living-loving-maid/sources/original.mp3 \
  --track-id living-loving-maid \
  --annotations research/annotations/living-loving-maid.json \
  --output workspace/living-loving-maid/analysis/musical-context.json
```

## Verification and limits

- Four analysis unit tests pass; Ruff passes for changed analysis code and tests.
- Actual source import and bounded reader succeeded. The context records raw repeat headers, and no performed repeat expansion is claimed.
- Audio analysis estimates spectral periodicities and coarse chroma. No validated beat grid, section boundaries or score/audio alignment is available.
- Source paths and generated analysis remain local under ignored workspace storage.
