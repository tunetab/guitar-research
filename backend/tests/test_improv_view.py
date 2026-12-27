from guitar_lab.generation.improv_view import generated_improvisation


def test_written_order_fallback_and_references():
    score = {
        "tempo": 100, "ticks_per_quarter": 960, "playback_visits": [],
        "headers": [{"measure": i, "length_ticks": 3840} for i in range(1, 4)],
        "tracks": [{"id": 1, "name": "Guitar"}],
    }
    fragment = {"id": "a", "title": "Рифф", "role": "riff"}
    lesson = {
        "selection": {"fragments": [fragment]}, "workshop": [],
        "coverage": [
            {"track_id": "1", "measure": i, "fragment_id": fid}
            for i, fid in enumerate(["a", None, "a"], 1)
        ],
        "stages": {"improvisation": {"activities": []}},
    }
    result = generated_improvisation(lesson, score, {"a": fragment}, {})
    items = result["lanes"][0]["items"]
    assert len(items) == 3
    assert items[-1]["repeat"]
    assert items[-1]["end_tick"] == result["duration_ticks"]
    assert result["materials"][items[1]["material_id"]]["instruction"]["type"] == "rest"
    assert result["materials"]["a"]["instruction"]["practice_id"] == "a"
    assert all(v["family_id"] in result["families"] for v in items)
