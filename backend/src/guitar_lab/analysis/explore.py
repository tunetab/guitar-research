"""Authored Explore projection for the supplied GP3. Coordinates are written-score ticks.

No recording alignment or song-form markers are inferred from the score.
"""

import hashlib
from pathlib import Path

from fastapi import HTTPException

from ..storage import read_json, research_root

SCORE_SHA256 = "dc31a60ee57c6638e8bb544231d6195d04c67037566b4a7bb7307d54731adf99"

# Written measure lengths from the supplied score, excluding repeat expansion.
MEASURE_LENGTHS = (
    11520,
    11520,
    960,
    11520,
    7680,
    11520,
    960,
    11520,
    11520,
    11520,
    3840,
    11520,
    7680,
    11520,
    960,
    11520,
    7680,
    120,
    120,
)
BOUNDARIES = (0,)
for length in MEASURE_LENGTHS:
    BOUNDARIES += (BOUNDARIES[-1] + length,)


def span(first: int, last: int, start_offset: int = 0, end_offset: int | None = None) -> dict:
    """Half-open written range, with optional offsets within the first and last measures."""
    if not 1 <= first <= last <= len(MEASURE_LENGTHS):
        raise ValueError("Invalid measure range")
    end_offset = MEASURE_LENGTHS[last - 1] if end_offset is None else end_offset
    if not 0 <= start_offset < MEASURE_LENGTHS[first - 1]:
        raise ValueError("Invalid start offset")
    if not 0 < end_offset <= MEASURE_LENGTHS[last - 1]:
        raise ValueError("Invalid end offset")
    start, end = BOUNDARIES[first - 1] + start_offset, BOUNDARIES[last - 1] + end_offset
    if end <= start:
        raise ValueError("Empty score range")
    return {"start_tick": start, "end_tick": end, "audio_range": None}


CURRICULUM = (
    ("riff", "EAR"),
    ("riff", "PRACTICE"),
    ("rhythm", "EAR"),
    ("rhythm", "PRACTICE"),
    ("solo-a", "EAR"),
    ("solo-a", "PRACTICE"),
    ("solo-a", "IMPROVISATION"),
    ("solo-b", "EAR"),
    ("solo-b", "PRACTICE"),
    ("solo-b", "IMPROVISATION"),
)

MAP_LABELS = {"riff": "Рифф", "rhythm": "Аккорды", "solo-a": "Фраза A", "solo-b": "Фраза B"}

# Raw GP3 repeat flags, in written measure coordinates. Playback order is not expanded.
REPEAT_MARKERS = ((1, 1), (3, 2), (5, 1), (7, 2), (13, 1), (15, 2), (17, 1))


SECTION_DEFINITIONS = (
    ("opening", "Рифф", 1, 1, "Сравни низкие атаки и короткие ответы верхней гитары."),
    (
        "chords",
        "Аккорды",
        2,
        2,
        "Гитара I играет плотными созвучиями. Отметь места атак и пауз.",
    ),
    (
        "rhythmic-return",
        "Повторы риффа",
        3,
        8,
        "Сравни возвращения ритмического рисунка и более короткие переходы.",
    ),
    (
        "lead-focus",
        "Переход к соло",
        9,
        11,
        "В конце этого участка Guitar II выходит вперёд отдельными нотами.",
    ),
    (
        "return",
        "Возврат и вариации",
        12,
        17,
        "Узнай знакомые рисунки и прислушайся к изменениям в конце.",
    ),
    ("end", "Конец партитуры", 18, 19, "В последних двух коротких тактах нотных атак нет."),
)

# Roles and teaching decisions are interpretations. Occurrences match exact written
# string/fret, onset and duration signatures in the relevant guitar track.
FRAGMENT_DEFINITIONS = (
    (
        "riff",
        "Основной рифф",
        "Ритмическая гитара",
        "EXACT_REPRODUCTION",
        "2",
        (1,),
        "Повторяющиеся низкие атаки помогают узнать начальную фигуру.",
        "Сохрани короткие остановки между ударами. Сравни, как низкий голос возвращает опору.",
        "Отмечай на слух возвращение низкого звука и тишину после атаки.",
        ("Узнавать ритмическую опору", "Сохранять паузы между атаками"),
    ),
    (
        "rhythm",
        "Аккордовый ритм",
        "Аккордовая партия",
        "EXACT_REPRODUCTION",
        "2",
        (2, 6, 10, 14),
        "Плотные созвучия показывают, как гитара поддерживает движение вместе с ритм-секцией.",
        "Сравни короткие удары с более длинным звучанием. "
        "Попробуй удержать пульс при смене созвучий.",
        "Слушай, какие атаки совпадают и где между ними остаётся место.",
        ("Слышать смену плотности", "Держать ровный пульс при смене аккордов"),
    ),
    (
        "solo-a",
        "Фраза A",
        "Мелодическая фраза",
        "SIGNATURE_PHRASE",
        "3",
        (10,),
        "Отдельные ноты контрастируют с аккордовым ритмом. В GP3 отмечены подтяжки.",
        "Сравни движение верхнего голоса с плотными аккордами. "
        "Синтез передаёт высоты приблизительно и не воспроизводит все подтяжки.",
        "Попробуй пропеть направление фразы и заметить тянущиеся звуки.",
        ("Различать мелодическое движение", "Понимать роль подтяжки в мелодии"),
    ),
    (
        "solo-b",
        "Фраза B",
        "Продолжение верхнего голоса",
        "IMPROVISATION",
        "3",
        (11,),
        "После предыдущего участка верхний голос продолжает движение без Guitar I.",
        "Послушай продолжение и его остановки. "
        "Возьми характер движения как отправную точку для собственного ответа.",
        "Отметь, где фраза заканчивается и сколько места остаётся для ответа.",
        ("Слышать границы фразы", "Придумывать собственное окончание"),
    ),
)


def arrangement_data(score):
    """Use the deterministic full-score fixture only for the matching source."""
    from .fragment_audio import file_hash

    fixture = Path(__file__).with_name("guitar-arrangement.json")
    data = read_json(fixture)
    if not score.is_file() or file_hash(score) != data["score_sha256"]:
        return {"parts": [
            {"id": key, "title": title, "track_id": track, "occurrences": [
                {"start_tick": 0, "end_tick": BOUNDARIES[-1], "state": "unknown"}
            ]} for key, title, track in (
                ("guitar-i", "Ритм-гитара", "2"), ("guitar-ii", "Соло-гитара", "3")
            )
        ], "patterns": []}
    return data


def explore_lesson() -> dict:
    catalog_path = research_root() / "analysis" / "fragment-catalog.json"
    catalog = (
        read_json(catalog_path)
        if catalog_path.is_file()
        else {"schema_version": "fragment-catalog-1", "score_sha256": SCORE_SHA256, "fragments": []}
    )
    if catalog.get("schema_version") != "fragment-catalog-1":
        raise HTTPException(503, "Explore catalog unavailable")
    score = research_root() / "sources" / "guitar.gp3"
    if catalog.get("score_sha256") != SCORE_SHA256 or (
        score.is_file() and hashlib.sha256(score.read_bytes()).hexdigest() != SCORE_SHA256
    ):
        raise HTTPException(503, "Explore score provenance unavailable")
    entries = catalog.get("fragments", [])
    by_id = {f["id"]: f for f in entries if isinstance(f, dict) and "id" in f}
    if len(by_id) != len(entries):
        raise HTTPException(503, "Duplicate or invalid Explore fragment IDs")
    sections = [
        {
            "id": key,
            "title": title,
            **span(first, last),
            "description": description,
            "display_on_map": key != "end",
        }
        for key, title, first, last, description in SECTION_DEFINITIONS
    ]
    from .fragment_audio import verified_excerpts

    excerpts = verified_excerpts()
    arrangement = arrangement_data(score)
    fragments = []
    for (
        key,
        title,
        role,
        learning_role,
        track,
        measures,
        reason,
        explanation,
        guidance,
        objectives,
    ) in FRAGMENT_DEFINITIONS:
        source = by_id.get(key)
        first = measures[0]
        last = source.get("measure_end", first) if source else first
        if not isinstance(last, int) or not first <= last <= len(MEASURE_LENGTHS):
            raise HTTPException(503, "Invalid Explore measure range")
        whole = span(first, last)
        bounds = source.get("score_range", whole) if source else whole
        if not isinstance(bounds, dict):
            raise HTTPException(503, "Invalid Explore score range")
        start, end = bounds.get("start_tick"), bounds.get("end_tick")
        if (
            not isinstance(start, int)
            or not isinstance(end, int)
            or not whole["start_tick"] <= start < end <= whole["end_tick"]
            or start >= BOUNDARIES[first]
            or end <= BOUNDARIES[last - 1]
        ):
            raise HTTPException(503, "Invalid Explore score range")
        if source and (
            str(source.get("source_track_id")) != track
            or source.get("measure_start") != first
            or source.get("duration_ticks") != end - start
        ):
            raise HTTPException(503, "Explore score reference unavailable")
        start_offset, end_offset = start - BOUNDARIES[first - 1], end - BOUNDARIES[last - 1]
        # Match the complete written pattern sequence, retaining the selected
        # offsets inside the first and last measures.
        part = next((p for p in arrangement["parts"] if p["track_id"] == track), None)
        blocks = part["occurrences"] if part else []
        sequence = blocks[first - 1:last]
        ids = [block.get("pattern_id") for block in sequence]
        matches = [first]
        if len(ids) == last - first + 1 and all(ids):
            matches = [
                i + 1 for i in range(len(blocks) - len(ids) + 1)
                if [block.get("pattern_id") for block in blocks[i:i + len(ids)]] == ids
            ]
        try:
            occurrences = [span(m, m + last - first, start_offset, end_offset) for m in matches]
        except ValueError as exc:
            raise HTTPException(503, "Invalid Explore occurrence") from exc
        if any(o["end_tick"] - o["start_tick"] != end - start for o in occurrences):
            raise HTTPException(503, "Explore occurrence duration mismatch")
        events = source.get("events", []) if source else []
        playable = (
            bool(events)
            and not source.get("events_truncated")
            and all(
                isinstance(n, dict)
                and isinstance(n.get("start_tick"), int)
                and isinstance(n.get("duration_ticks"), int)
                and 0 <= n["start_tick"] < n["start_tick"] + n["duration_ticks"] <= end - start
                for n in events
            )
            and any(n.get("type") not in ("rest", "tie") for n in events)
        )
        section_ids = [
            s["id"]
            for s in sections
            if any(
                o["start_tick"] < s["end_tick"] and s["start_tick"] < o["end_tick"]
                for o in occurrences
            )
        ]
        fragments.append(
            {
                "id": key,
                "title": title,
                "map_label": MAP_LABELS.get(key, title),
                "role": role,
                "learning_role": learning_role,
                "section_ids": section_ids,
                "guitar_part_ids": ["guitar-i" if track == "2" else "guitar-ii"],
                "occurrences": occurrences,
                "objectives": objectives,
                "selection_reason": reason,
                "explanation": explanation,
                "listening_guidance": guidance,
                "audio_asset": {
                    "status": "score_synthesis" if playable else "unavailable",
                    "source_track_id": track,
                    "measure_start": first,
                    "measure_end": last,
                    "score_range": {"start_tick": start, "end_tick": end},
                },
                "original_audio": excerpts.get(key),
                "audio_request": {
                    "source_id": "score",
                    "source_track_id": track,
                    "score_range": {"start_tick": start, "end_tick": end},
                    "tempo_bpm": source.get("tempo_bpm") if source else None,
                    "include_other_tracks": False,
                },
                "evidence": [
                    {"type": "SCORE_ANALYSIS", "detail": "Written GP3 track and measure ranges"},
                    {"type": "TEACHING_INTERPRETATION", "detail": "Learning role and selection"},
                ],
            }
        )
    exercises = [
        {
            "id": f"{mode.lower()}-{fragment_id}",
            "fragment_id": fragment_id,
            "mode": mode,
            "required": True,
            "order": i + 1,
        }
        for i, (fragment_id, mode) in enumerate(CURRICULUM)
    ]
    original = research_root() / "sources" / "original.mp3"
    backing = research_root() / "sources" / "drum-backing.mp3"
    same_as_backing = (
        original.is_file()
        and backing.is_file()
        and hashlib.sha256(original.read_bytes()).digest()
        == hashlib.sha256(backing.read_bytes()).digest()
    )
    return {
        "schema_version": "explore-1",
        "song": {"title": "Living Loving Maid", "artist": "Led Zeppelin"},
        "recording": {
            "available": original.is_file(),
            "matches_backing": same_as_backing,
            "mix_verified": False,
        },
        "alignment": {
            "status": "unverified",
            "reason": "Границы взяты из письменной партитуры. "
            "Привязка к секундам MP3 не подтверждена.",
        },
        "score_duration_ticks": BOUNDARIES[-1],
        "score_axis": [{"measure": m, "tick": BOUNDARIES[m - 1]} for m in (1, 4, 8, 12, 16, 19)],
        "repeat_markers": [
            {
                "measure": m,
                "start_tick": BOUNDARIES[m - 1],
                "repeat_open": True,
                "repeat_close": close,
            }
            for m, close in REPEAT_MARKERS
        ],
        "sections": sections,
        "guitar_parts": arrangement["parts"],
        "musical_patterns": arrangement["patterns"],
        "fragments": fragments,
        "explore": {
            "introduction": "В Living Loving Maid гитары меняют плотность звучания. "
            "Сначала поймай короткие низкие атаки, затем сравни их с аккордовым ритмом "
            "и верхним голосом. Мы разберём опору риффа и попробуем превратить "
            "мелодическое продолжение в свой ответ.",
            "learning_goals": [
                "Узнавать повторяющуюся фигуру",
                "Подбирать короткую фразу на слух",
                "Создавать варианты окончания",
            ],
            "summary": "Сначала послушай партии, затем подбери их на слух, "
            "разучи по табулатуре и попробуй собственные варианты.",
        },
        "curriculum": {"exercises": exercises},
    }
