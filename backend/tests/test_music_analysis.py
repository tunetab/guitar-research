from guitar_lab.music_analysis.segmentation import (
    attacks,
    compare,
    families_for,
    section_candidates,
    segment_track,
)
from guitar_lab.music_analysis.validation import SegmentationQualityValidator


def phrase(pitches, ticks=None, string=1, effects=None):
    ticks = ticks or [i * 240 for i in range(len(pitches))]
    return [
        {
            "tick": t,
            "notes": [
                {
                    "midi": p,
                    "string": string,
                    "fret": p - 40,
                    "end": t + 200,
                    "effects": effects or [],
                    "refs": [str(i)],
                }
            ],
        }
        for i, (p, t) in enumerate(zip(pitches, ticks, strict=True))
    ]


def test_similarity_distinguishes_sound_and_execution():
    a = phrase([60, 62, 64, 67])
    assert compare(a, a)["exact"]
    assert compare(a, phrase([62, 64, 66, 69]))["transpose_semitones"] == 2
    assert "ending" in compare(a, phrase([60, 62, 64, 65]))["changes"]
    assert "rhythm" in compare(a, phrase([60, 62, 64, 67], [0, 120, 480, 720]))["changes"]
    assert "fingering" in compare(a, phrase([60, 62, 64, 67], string=2))["changes"]
    assert "articulation" in compare(a, phrase([60, 62, 64, 67], effects=["vibrato"]))["changes"]


def test_ties_and_rests_do_not_create_attacks():
    def event(id, tick, typ=None):
        notes = (
            []
            if typ is None
            else [
                {
                    "type": typ,
                    "string": 1,
                    "fret": 3,
                    "midi": 67,
                    "duration_ticks": 480,
                    "effects": [],
                }
            ]
        )
        return {"id": id, "tick": tick, "voice": 0, "notes": notes}

    track = {
        "measures": [
            {"measure": 1, "events": [event("a", 480, "normal")]},
            {"measure": 2, "events": [event("b", 0, "tie"), event("c", 480)]},
        ]
    }
    ev = attacks(track, [{"length_ticks": 960}, {"length_ticks": 960}])
    assert len(ev) == 1
    assert ev[0]["notes"][0]["end"] == 1440
    assert ev[0]["notes"][0]["refs"] == ["a", "b"]


def test_markers_and_unmarked_sections():
    headers = [{"length_ticks": 960, "marker": m} for m in ["Intro", None, "Verse"]]
    sections = section_candidates(headers, [], 2880)
    assert [s["label"] for s in sections] == ["Intro", "Verse"]
    unmarked = [{"length_ticks": 960, "marker": None} for _ in range(3)]
    track = {"measures": [{"measure": i + 1, "events": []} for i in range(len(unmarked))]}
    assert section_candidates(unmarked, [track], 2880)[0]["evidence"] == "feature_change"


def test_repeated_multibar_and_cross_bar_phrase():
    base = phrase([60, 62, 64, 67], [0, 480, 960, 1440])
    ev = base + [
        {
            **e,
            "tick": e["tick"] + 1920,
            "notes": [{**n, "end": n["end"] + 1920} for n in e["notes"]],
        }
        for e in base
    ]
    headers = [{"length_ticks": 960} for _ in range(4)]
    ranges = segment_track(ev, headers, [{"start": 0, "end": 3840}])
    assert (0, 1920) in ranges and (1920, 3840) in ranges
    occ = [{"id": str(i), "track_id": "1", "start": a, "end": b} for i, (a, b) in enumerate(ranges)]
    families = families_for(occ, {"1": ev})
    assert len(families) == 1


def test_validator_blocks_unreviewed_and_bad_partition():
    a = {
        "duration_ticks": 960,
        "sections": [{"id": "s", "start": 10, "end": 960, "evidence": "gp_marker"}],
        "tracks": [],
        "families": [],
        "occurrences": [],
        "repeat_warning": None,
        "review": {"status": "pending"},
    }
    q = SegmentationQualityValidator().validate(a)
    assert not q["publishable"]
    assert q["errors"][0]["code"] == "section_partition"


def test_related_material_can_cross_tracks_without_merging_unrelated_scales():
    a = phrase([60, 62, 64, 67])
    b = phrase([62, 64, 66, 69], string=2)
    c = phrase([60, 67, 60, 64])
    occurrences = [
        {"id": "a", "track_id": "1", "start": 0, "end": 960},
        {"id": "b", "track_id": "2", "start": 0, "end": 960},
        {"id": "c", "track_id": "3", "start": 0, "end": 960},
    ]
    families = families_for(occurrences, {"1": a, "2": b, "3": c})
    assert occurrences[0]["family_id"] == occurrences[1]["family_id"]
    assert occurrences[2]["family_id"] != occurrences[0]["family_id"]
    assert len(families) == 2
