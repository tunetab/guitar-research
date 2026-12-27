"""Presentation of existing lesson evidence in the shared Explore workspace."""


def explore_view(lesson, score, mapping):
    fragments = lesson["selection"]["fragments"] + lesson["workshop"]
    activities = {a["fragment_id"]: a for a in lesson["stages"]["explore"]["activities"]}
    starts = [0]
    for h in score["headers"]:
        starts.append(starts[-1] + h["length_ticks"])
    parts = []
    for part in mapping["parts"]:
        parts.append({**part, "title": f"Гитара {len(parts) + 1}"})
    by_track = {p["track_id"]: p for p in parts}
    names = {}
    counts = {}
    labels = {"riff": "Рифф", "chords": "Аккордовый рисунок",
              "melody": "Мелодическая фраза", "phrase": "Фраза",
              "transition": "Переход"}
    result = []
    for f in fragments:
        role = f["role"]
        counts[role] = counts.get(role, 0) + 1
        title = f"{labels.get(role, 'Фраза')} {counts[role]}"
        # Preserve authored titles in Russian, avoiding generator candidate labels.
        if any('а' <= c.lower() <= 'я' for c in f["title"]) and "такт" not in f["title"]:
            title = f["title"]
        names[f["id"]] = title
        part = by_track.get(f["track_id"])
        a = activities.get(f["id"], {})
        result.append({
            "id": f["id"], "title": title, "map_label": title,
            "role": part["title"] if part else "Гитара",
            "learning_role": "EXACT_REPRODUCTION" if f in lesson["selection"]["fragments"] else "",
            "guitar_part_ids": [part["id"]] if part else [],
            "occurrences": [{"start_tick": starts[f["start_measure"] - 1],
                             "end_tick": starts[f["end_measure"]]}],
            "explanation": a.get("explanation", ""),
            "listening_guidance": a.get("action", ""),
            "audio_asset": {"status": "score_synthesis"},
        })
    patterns = []
    for p in mapping["patterns"]:
        fid = p.get("fragment_id")
        patterns.append({**p, "label": names.get(fid, p["label"])})
    # No form markers were supplied by this projection. Do not invent a song section.
    return {"schema_version": "explore-1", "song": lesson["metadata"],
            "sections": [], "guitar_parts": parts, "musical_patterns": patterns,
            "fragments": result, "score_axis": mapping["axis"],
            "score_duration_ticks": starts[-1], "recording": {"available": True},
            "explore": {"introduction": lesson["selection"]["summary"]},
            "curriculum": {"exercises": []}}
