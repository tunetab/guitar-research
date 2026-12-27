from guitar_lab.music_analysis.refined_cycles import refined_cycles


def events(pitches, spacing=240):
    return [
        {"tick": i * spacing,
         "notes": [{"midi": pitch, "string": 1, "fret": pitch - 40,
                    "end": i * spacing + spacing, "effects": []}]}
        for i, pitch in enumerate(pitches)
    ]


def test_changed_ending_keeps_full_period():
    phrase = [60, 62, 64, 67, 64, 62, 60, 62]
    cycles = refined_cycles(events(phrase + phrase[:-1] + [65]))
    assert any(c["period_ticks"] == 1920
               and len(c["occurrences"]) == 2
               and not c["occurrences"][1]["comparison"]["exact"] for c in cycles)


def test_empty_and_nested_candidates():
    assert refined_cycles([]) == []
    a = [60, 62, 64, 67]
    b = [65, 69, 67, 64]
    cycles = refined_cycles(events(a + a + b + a + a + b))
    assert any(c["parent_id"] for c in cycles)
