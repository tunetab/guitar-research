"""Guided Ear projection from the selected score excerpts, without inferred scales."""
from ..analysis.ear import project_hint


def generated_ear(lesson, previews, analyses):
    activities = {a["fragment_id"]: a for a in lesson["stages"]["ear"]["activities"]}
    result = []
    for f in lesson["selection"]["fragments"]:
        fid = f["id"]
        raw = previews[fid]
        tuning = analyses[fid]["tuning"]
        source = {**raw, "tuning_midi": tuning}
        duration = raw["duration_ticks"]
        activity = activities[fid]
        role = f["role"]
        direction = ("riff" if role == "riff" else "rhythm" if role == "chords" else
                     "solo" if role == "melody" else
                     "solo" if "lead" in raw.get("source_track_name", "").lower() else "rhythm")
        notes = [n for n in raw["events"] if n.get("type") == "normal"]
        hints = []
        if notes and duration:
            def add(key, kind, title, explanation, action, request, hints=hints, source=source):
                hints.append(project_hint(dict(id=key, type=kind, title=title,
                    explanation=explanation, action=action, request=request), source))

            region = {"type": "snapshot", "start_tick": 0, "end_tick": duration}
            add("anchor", "ANCHOR_NOTE", "Найди первый звук",
                "Сравни первый звук примера с опорной точкой на грифе.",
                "Спой начало, затем проверь звук на гитаре.", {**region, "kind": "anchor"})
            if direction == "solo":
                add("direction", "DIRECTION", "Куда движется мелодия",
                    "Сравни первые разные высоты и услышь направление.",
                    "Повтори движение голосом, затем найди его на струне.",
                    {**region, "kind": "direction"})
            else:
                add("rhythm", "RHYTHM", "Услышь ритм",
                    "Сравни атаки и паузы без высоты звука.",
                    "Повтори рисунок на приглушённых струнах.",
                    {"type": "rhythm", "start_tick": 0, "end_tick": duration})
            add("region", "FRETBOARD_REGION", "Область поиска",
                "Подсветка показывает позиции из партии. Порядок звуков попробуй найти на слух.",
                "Сравни соседние позиции со звучанием примера.", {**region, "kind": "region"})
            if direction != "solo":
                add("hand", "RIGHT_HAND", "Струны и атаки",
                    "Сравни звучащие струны и паузы. Направления ударов предложены для тренировки.",
                    "Сыграй рисунок правой рукой в удобном темпе.",
                    {"type": "right_hand", "start_tick": 0, "end_tick": duration})
        result.append({"id": fid, "direction": direction, "objective": activity["explanation"],
            "instruction": activity["action"], "self_assessment": [
                "Я сравнил свою попытку с примером и нашёл опорные звуки."],
            "tuning_midi": tuning, "duration_ticks": duration,
            "ticks_per_quarter": raw["ticks_per_quarter"],
            "parts": [{"id": "whole", "title": f["title"], "start_tick": 0,
                       "end_tick": duration, "instruction": activity["action"], "hints": hints}]})
    return {"schema_version": "ear-1", "fragments": result}
