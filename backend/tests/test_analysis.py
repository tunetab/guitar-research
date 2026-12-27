"""Tests for context annotations and bounded score access."""

import sys
from types import SimpleNamespace as NS

import pytest

from guitar_lab.analysis.fragments import read_fragment
from guitar_lab.analysis.importer import apply_annotations, digest


def context():
    return {
        "sources": [{"kind": "score", "sha256": "abc"}, {"kind": "audio", "sha256": "def"}],
        "facts": {"score": {"tracks": [{"id": "2"}], "measure_count": 5}},
        "interpretations": [],
        "fragments": [],
    }


def annotations():
    return {
        "source_sha256": {"score": "abc", "audio": "def"},
        "interpretations": [{"claim": "Reviewed", "evidence": [], "confidence": "low"}],
        "fragments": [
            {
                "id": "test",
                "track_id": "2",
                "measure_start": 1,
                "measure_end": 2,
                "source_id": "score",
                "sync_status": "unmapped",
                "audio_start_seconds": None,
                "audio_end_seconds": None,
            }
        ],
    }


def test_annotations_require_matching_sources():
    a = annotations()
    a["source_sha256"]["score"] = "other"
    with pytest.raises(ValueError, match="hashes"):
        apply_annotations(context(), a)


def test_annotations_are_bounded_and_unmapped():
    a = annotations()
    assert apply_annotations(context(), a)["fragments"] == a["fragments"]
    a["fragments"][0]["measure_end"] = 3
    with pytest.raises(ValueError, match="bounded"):
        apply_annotations(context(), a)
    a = annotations()
    a["fragments"][0]["audio_start_seconds"] = 10
    with pytest.raises(ValueError, match="review"):
        apply_annotations(context(), a)


def test_fragment_limits_and_source_metadata(monkeypatch):
    note = NS(string=1, value=3, realValue=67, type=NS(name="tie"), effect=NS(ghostNote=True))
    beat = NS(notes=[note] * 25, startInMeasure=0, duration=NS(time=480))
    track = NS(
        number=2,
        isPercussionTrack=False,
        measures=[
            NS(number=1, voices=[NS(beats=[beat])]),
        ],
    )
    monkeypatch.setitem(sys.modules, "guitarpro", NS(parse=lambda _: NS(tracks=[track])))
    result = read_fragment("unused.gp3", "2", 1, 1)
    assert result["truncated"] and len(result["notes"]) == 24
    assert result["notes"][0]["type"] == "tie"
    assert result["notes"][0]["techniques"] == ["ghostNote"]
    assert result["provenance"] == "source_fact"
    with pytest.raises(ValueError, match="two consecutive"):
        read_fragment("unused.gp3", "2", 1, 3)
    with pytest.raises(ValueError, match="outside"):
        read_fragment("unused.gp3", "2", 2, 2)


def test_digest(tmp_path):
    p = tmp_path / "source"
    p.write_bytes(b"abc")
    assert digest(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
