from pathlib import Path

import pytest
from fastapi import HTTPException

from guitar_lab.analysis.explore import BOUNDARIES
from guitar_lab.analysis.explore_preview import explore_preview

ROOT = Path(__file__).resolve().parents[2] / "workspace/living-loving-maid"


def test_preview_uses_non_curriculum_score_events(monkeypatch):
    if not (ROOT / "analysis/improvisation-context.json").is_file():
        pytest.skip("Local research material unavailable")
    monkeypatch.setenv("GUITAR_LAB_RESEARCH_DIR", str(ROOT))
    start, end = BOUNDARIES[3:5]
    preview = explore_preview("2", start, end)
    assert preview["measure_start"] == preview["measure_end"] == 4
    assert preview["events"]
    assert all(0 <= n["start_tick"] < end - start for n in preview["events"])
    assert all(n["start_tick"] + n["duration_ticks"] <= end - start for n in preview["events"])
    assert all(not t["percussion"] for t in preview["accompaniment"])


def test_preview_rejects_invalid_ranges():
    with pytest.raises(HTTPException) as exc:
        explore_preview("4", 0, 100)
    assert exc.value.status_code == 422
    with pytest.raises(HTTPException):
        explore_preview("2", 100, 0)
