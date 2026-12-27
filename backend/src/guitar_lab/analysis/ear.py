"""Bounded teaching projections from the prepared written-score catalog.

All ticks are relative to the selected fragment. No recording alignment is inferred.
"""

from fastapi import HTTPException

from .catalog import learning_catalog
from .explore import CURRICULUM, explore_lesson


def project_right_hand(events, tuning, start, end, ticks_per_quarter, meter=None):
    """Source attacks and string groups, with explicitly suggested picking motions."""
    if type(ticks_per_quarter) is not int or ticks_per_quarter < 2:
        raise ValueError("Invalid rhythmic unit")
    groups = {}
    for note in events:
        tick, length, string = (note.get(k) for k in ("start_tick", "duration_ticks", "string"))
        if (
            note.get("type") not in ("normal", "dead")
            or type(tick) is not int
            or type(length) is not int
            or type(string) is not int
            or not start <= tick < end
            or not 1 <= string <= len(tuning)
            or length <= 0
        ):
            continue
        group = groups.setdefault(tick - start, {"duration_ticks": 0, "strings": []})
        group["duration_ticks"] = max(group["duration_ticks"], min(length, end - tick))
        techniques = note.get("techniques", [])
        state = (
            "muted"
            if note["type"] == "dead" or "palmMute" in techniques
            else "ghost"
            if "ghostNote" in techniques
            else "open"
            if note.get("fret") == 0
            else "sounding"
        )
        group["strings"].append(
            {
                "string": string,
                "state": state,
                "open": note.get("fret") == 0,
                "palm_mute": "palmMute" in techniques,
            }
        )
        if _pitched(note, tuning):
            group.setdefault("pitches", []).append(
                {"string": string, "fret": note["fret"], "midi": note["midi"], "role": "tone"}
            )
    attacks = []
    subdivision = ticks_per_quarter // 2
    if ticks_per_quarter % 4 == 0 and any((start + tick) % subdivision for tick in groups):
        subdivision = ticks_per_quarter // 4
    first = min(groups) if groups else None
    shapes = []
    shape_ids = {}
    for tick, group in sorted(groups.items()):
        # A teaching option on a subdivision grid, never a source stroke marking.
        direction = (
            ("down" if ((start + tick) // subdivision) % 2 == 0 else "up")
            if subdivision and (start + tick) % subdivision == 0
            else None
        )
        positions = sorted(group.pop("pitches", []), key=lambda p: p["string"])
        shape_id = None
        if len(positions) > 1 and len(positions) == len(group["strings"]):
            signature = tuple((p["string"], p["fret"]) for p in positions)
            if signature not in shape_ids:
                shape_id = f"shape-{len(shapes) + 1}"
                shape_ids[signature] = shape_id
                bass = min(p["midi"] for p in positions)
                classes = {p["midi"] % 12 for p in positions}
                root = bass if classes == {bass % 12, (bass + 7) % 12} else None
                if root is not None:
                    for position in positions:
                        if position["midi"] % 12 == root % 12:
                            position["role"] = "root"
                shapes.append({"id": shape_id, "positions": positions, "root_midi": root})
            shape_id = shape_ids[signature]
        attacks.append(
            {
                "tick": tick,
                **group,
                "strings": sorted(group["strings"], key=lambda s: s["string"]),
                "suggested_direction": direction,
                "suggested_accent": tick == first,
                "shape_id": shape_id,
            }
        )
    if not attacks:
        raise ValueError("Right hand has no attacks")
    result = {
        "duration_ticks": end - start,
        "ticks_per_quarter": ticks_per_quarter,
        "direction_provenance": "teacher_suggestion",
        "attacks": attacks,
        "shapes": shapes,
    }
    if meter and meter.get("denominator") in (2, 4, 8, 16):
        result["meter"] = {**meter, "start_tick": start}
    return result


def rhythm_theory(pattern):
    """Explain only subdivisions actually present in this written pattern."""
    unit = pattern["ticks_per_quarter"]
    attacks = pattern["attacks"]
    divisions = [(a["tick"], (a["tick"] % unit) / unit) for a in attacks if a["tick"] % unit]
    text = (
        "Доля — равный шаг счёта. В такте некоторые доли ощущаются сильнее других. "
        "Попробуй ровно отбивать шаг и отдельно слушать акценты. "
        "Пауза оставляет тишину между звуками."
    )
    meter = pattern.get("meter")
    if meter:
        denominator = meter["denominator"]
        text += (
            f" В партитуре размер {meter['numerator']}/{denominator}. "
            "Первая доля такта обычно сильная, остальные относительно слабее. "
            "Сравни начало такта с ударами между долями."
        )
    if divisions:
        tick, fraction = divisions[0]
        beat = tick // unit + 1
        subdivision = (
            "Восьмая занимает половину четвертной доли."
            if fraction == 0.5
            else "Шестнадцатая занимает четверть четвертной доли."
            if fraction in (0.25, 0.75)
            else "Удар находится между четвертными долями."
        )
        text += f" В учебном счёте удар на доле {beat} находится между долями. {subdivision}"
        text += (
            " Смещение акцента на слабую часть может создавать синкопу. "
            "Попробуй сравнить его с ровным счётом."
        )
    return {
        "title": "Доли, паузы и акценты",
        "explanation": text,
        "concepts": ["beat", "subdivision", "rest", "accent", "syncopation"],
    }


def _pitched(note, tuning):
    string, fret, midi = (note.get(k) for k in ("string", "fret", "midi"))
    return (
        note.get("type") == "normal"
        and type(string) is int
        and 1 <= string <= len(tuning)
        and type(fret) is int
        and 0 <= fret <= 36
        and type(midi) is int
        and 0 <= midi <= 127
        and tuning[string - 1] + fret == midi
    )


def project_hint(hint, fragment):
    request = hint.get("request", {})
    duration = fragment["duration_ticks"]
    events = fragment["events"]
    tuning = fragment["tuning_midi"]
    result = {k: hint[k] for k in ("id", "type", "title", "explanation", "action")}
    if "theory" in hint:
        result["theory"] = hint["theory"]
    kind = request.get("type")
    if kind == "snapshot":
        tick = request.get("tick")
        if tick is not None:
            if type(tick) is not int or not 0 <= tick < duration:
                raise ValueError("Invalid snapshot tick")
            selected = [n for n in events if n.get("start_tick") == tick]
        else:
            start, end = request.get("start_tick"), request.get("end_tick")
            if type(start) is not int or type(end) is not int or not 0 <= start < end <= duration:
                raise ValueError("Invalid snapshot region")
            selected = [n for n in events if start <= n.get("start_tick", -1) < end]
        selected = sorted(
            (n for n in selected if _pitched(n, tuning)),
            key=lambda n: (n["start_tick"], n["midi"], n["string"]),
        )
        area_notes = selected.copy()
        mode = request.get("kind")
        if mode == "anchor":
            selected = selected[:1]
        elif mode == "chord":
            if selected:
                first = selected[0]["start_tick"]
                selected = [n for n in selected if n["start_tick"] == first]
        elif mode in ("direction", "key_notes"):
            limit = 2 if mode == "direction" else 3
            distinct = {}
            for n in selected:
                distinct.setdefault(n["midi"], n)
            selected = list(distinct.values())[:limit]
        elif mode == "technique":
            selected = [n for n in selected if "bend" in n.get("techniques", [])][:1]
        elif mode == "region":
            # Bound the disclosed positions to the extremes of the search area.
            if selected:
                selected = [
                    min(selected, key=lambda n: n["fret"]),
                    max(selected, key=lambda n: n["fret"]),
                    min(selected, key=lambda n: n["string"]),
                    max(selected, key=lambda n: n["string"]),
                ]
        elif mode is not None:
            raise ValueError("Unknown snapshot kind")
        root = request.get("root_midi")
        positions = {}
        for note in selected:
            if _pitched(note, tuning):
                s, f, m = (note[k] for k in ("string", "fret", "midi"))
                positions[s, f] = {
                    "string": s,
                    "fret": f,
                    "midi": m,
                    "role": "root" if m == root else "tone",
                }
        if not positions:
            raise ValueError("Snapshot has no verified pitches")
        snapshot = {"positions": [positions[key] for key in sorted(positions)]}
        if mode == "region":
            positive = [n["fret"] for n in area_notes if n["fret"] > 0]
            area_positions = {
                (n["string"], n["fret"]): {
                    "string": n["string"],
                    "fret": n["fret"],
                    "midi": n["midi"],
                    "role": "tone",
                }
                for n in area_notes
            }
            snapshot["view"] = {
                "min_positive_fret": min(positive) if positive else None,
                "max_positive_fret": max(positive) if positive else None,
                "open": any(n["fret"] == 0 for n in area_notes),
                "positions": [area_positions[k] for k in sorted(area_positions)],
            }
        if root is not None:
            if root not in [p["midi"] for p in positions.values()]:
                raise ValueError("Snapshot root absent")
            snapshot["root_midi"] = root
        result["snapshot"] = snapshot
    elif kind == "scale":
        root = request.get("root_midi")
        classes = request.get("pitch_classes")
        low, high = request.get("fret_min"), request.get("fret_max")
        strings = request.get("strings", list(range(1, len(tuning) + 1)))
        if (
            type(root) is not int
            or not 0 <= root <= 127
            or not isinstance(classes, list)
            or not classes
            or any(type(c) is not int or not 0 <= c < 12 for c in classes)
            or len(set(classes)) != len(classes)
            or root % 12 not in classes
            or type(low) is not int
            or type(high) is not int
            or not 0 <= low <= high <= 24
            or not isinstance(strings, list)
            or not strings
            or any(type(s) is not int or not 1 <= s <= len(tuning) for s in strings)
        ):
            raise ValueError("Invalid scale request")
        positions = [
            {
                "string": s,
                "fret": f,
                "midi": tuning[s - 1] + f,
                "role": "root" if (tuning[s - 1] + f) % 12 == root % 12 else "tone",
            }
            for s in sorted(set(strings))
            for f in range(low, high + 1)
            if (tuning[s - 1] + f) % 12 in classes and tuning[s - 1] + f <= 127
        ]
        available = {p["midi"] for p in positions}
        written = {n["midi"] for n in events if _pitched(n, tuning)}
        result["scale"] = {
            "root_midi": root,
            "pitch_classes": classes,
            "positions": positions,
            "coverage": {
                "covered_midi": sorted(written & available),
                "uncovered_midi": sorted(written - available),
            },
        }
    elif kind == "right_hand":
        start, end = request.get("start_tick"), request.get("end_tick")
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= duration:
            raise ValueError("Invalid right-hand region")
        result["right_hand"] = project_right_hand(
            events, tuning, start, end, fragment["ticks_per_quarter"], fragment.get("meter")
        )
        result["theory"] = rhythm_theory(result["right_hand"])
    elif kind == "rhythm":
        start, end = request.get("start_tick"), request.get("end_tick")
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= duration:
            raise ValueError("Invalid rhythm region")
        attacks = {}
        for note in events:
            tick, length = note.get("start_tick"), note.get("duration_ticks")
            if (
                note.get("type") in ("normal", "dead")
                and type(tick) is int
                and type(length) is int
                and start <= tick < end
                and length > 0
            ):
                attacks[tick - start] = max(attacks.get(tick - start, 0), min(length, end - tick))
        if not attacks:
            raise ValueError("Rhythm has no attacks")
        result["rhythm"] = {
            "duration_ticks": end - start,
            "attacks": [
                {"tick": tick, "duration_ticks": attacks[tick]} for tick in sorted(attacks)
            ],
        }
    elif request:
        raise ValueError("Unknown hint request")
    if "hand_range" in hint:
        start, end = hint["hand_range"]
        if not 0 <= start < end <= duration:
            raise ValueError("Invalid hand range")
        result["right_hand"] = project_right_hand(
            events, tuning, start, end, fragment["ticks_per_quarter"], fragment.get("meter")
        )
    if "theory" in result:
        result["theory"] = dict(result["theory"])
        if "snapshot" in result:
            result["theory"]["positions"] = result["snapshot"]["positions"]
        elif "scale" in result:
            result["theory"]["positions"] = result["scale"]["positions"]
    return result


def ear_lesson():
    from .ear_scenarios import EAR_FRAGMENTS

    catalog = learning_catalog()
    # Tuning is source metadata deliberately omitted from the public catalog.
    from ..storage import read_json, research_root

    raw = read_json(research_root() / "analysis" / "fragment-catalog.json")
    context_path = research_root() / "analysis" / "musical-context.json"
    meters = (
        read_json(context_path).get("facts", {}).get("score", {}).get("meter", [])
        if context_path.is_file()
        else []
    )
    by_id = {f["id"]: f for f in raw["fragments"]}
    explore_lesson()
    available = {f["id"] for f in catalog["fragments"]}
    order = [key for key, mode in CURRICULUM if mode == "EAR"]
    authored = {f["id"]: f for f in EAR_FRAGMENTS}
    if len(authored) != len(EAR_FRAGMENTS) or set(authored) != set(order):
        raise HTTPException(503, "Ear curriculum unavailable")
    result = []
    try:
        for key in order:
            source = by_id[key]
            if key not in available or source.get("events_truncated"):
                raise ValueError("Incomplete source")
            tuning = source["tuning_midi"]
            if len(tuning) != 6 or not all(type(m) is int and 0 <= m <= 127 for m in tuning):
                raise ValueError("Invalid tuning")
            item = authored[key]
            applicable = [m for m in meters if m["measure"] <= source.get("measure_start", 0)]
            if applicable:
                meter = max(applicable, key=lambda m: m["measure"])
                source = {
                    **source,
                    "meter": {"numerator": meter["numerator"], "denominator": meter["denominator"]},
                }
            parts = []
            for part in item["parts"]:
                start, end = part["start_tick"], part["end_tick"]
                if not 0 <= start < end <= source["duration_ticks"]:
                    raise ValueError("Invalid part bounds")
                parts.append({**part, "hints": [project_hint(h, source) for h in part["hints"]]})
            result.append(
                {
                    **item,
                    "parts": parts,
                    "tuning_midi": tuning,
                    "duration_ticks": source["duration_ticks"],
                    "ticks_per_quarter": source["ticks_per_quarter"],
                }
            )
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(503, "Ear source or teaching reference unavailable") from exc
    return {"schema_version": "ear-1", "fragments": result}
