"""Score-based workshop. Coverage and guidance are computed per guitar track."""

import hashlib
import json
from collections import Counter

from fastapi import HTTPException

from ..storage import read_json, research_root
from .improvisation_workshop import workshop_contract

PITCH = "C C# D D# E F F# G G# A A# B".split()
SCALES = {
    "мажор": (0, 2, 4, 5, 7, 9, 11),
    "натуральный минор": (0, 2, 3, 5, 7, 8, 10),
    "мажорная пентатоника": (0, 2, 4, 7, 9),
    "минорная пентатоника": (0, 3, 5, 7, 10),
    "миксолидийский лад": (0, 2, 4, 5, 7, 9, 10),
    "блюзовый звукоряд": (0, 3, 5, 6, 7, 10),
}
DEGREES = ("1", "♭2", "2", "♭3", "3", "4", "♭5", "5", "♭6", "6", "♭7", "7")


def pitch(midi):
    return f"{PITCH[midi % 12]}{midi // 12 - 1}"


def signature(measure):
    return (
        measure["length_ticks"],
        tuple(
            (
                e["tick"],
                e["duration_ticks"],
                tuple((n["string"], n["fret"], n["type"], tuple(n["effects"])) for n in e["notes"]),
            )
            for e in measure["events"]
            if e["notes"]
        ),
    )


def features(measure):
    return {(e["tick"], n["string"], n["fret"]) for e in measure["events"] for n in e["notes"]}


def similarity(a, b):
    return len(a & b) / max(1, len(a | b))


def melodic_similarity(a, b):
    def pcs(m):
        return {n["midi"] % 12 for e in m["events"] for n in e["notes"] if n["type"] == "normal"}

    def positions(m):
        return {
            (n["string"], n["fret"])
            for e in m["events"]
            for n in e["notes"]
            if n["type"] == "normal"
        }

    return (
        0.5 * similarity(features(a), features(b))
        + 0.25 * similarity(pcs(a), pcs(b))
        + 0.25 * similarity(positions(a), positions(b))
    )


def material_kind(measure, tpq, track_index):
    events = [e for e in measure["events"] if e["notes"]]
    if not events:
        return "rest"
    if measure["length_ticks"] <= tpq:
        return "transition"
    sizes = [len(e["notes"]) for e in events]
    pitches = [n["midi"] for e in events for n in e["notes"] if n["type"] == "normal"]
    single = sum(s == 1 for s in sizes) / len(sizes)
    repeated = bool(pitches) and max(Counter(pitches).values()) >= 3
    if 0.1 <= single < 0.7 and repeated:
        return "riff"
    if sum(s > 1 for s in sizes) / len(sizes) >= 0.5:
        return "chords"
    if track_index and single >= 0.7:
        return "melody"
    if repeated:
        return "riff"
    return "phrase"


def chord_name(pcs, bass):
    """Triad labels are hypotheses over the actual simultaneous pitch classes."""
    for root in ([bass % 12] if bass is not None else []) + list(range(12)):
        for intervals, suffix in (
            ((0, 4, 7, 10), "7"),
            ((0, 4, 7), ""),
            ((0, 3, 7), "m"),
            ((0, 3, 6), "dim"),
        ):
            if {(root + i) % 12 for i in intervals} <= pcs:
                return PITCH[root] + suffix
    return None


def scale_options(source_pcs, bass_counts, chord_pcs):
    if not source_pcs:
        return []
    roots = [p for p, _ in bass_counts.most_common(3)]
    roots += [p for p in sorted(source_pcs) if p not in roots]
    options = []
    for root in roots:
        for name, intervals in SCALES.items():
            pcs = {(root + i) % 12 for i in intervals}
            fit = len(source_pcs & pcs) / len(source_pcs)
            if fit < 0.7:
                continue
            bass_support = bass_counts[root] / max(1, sum(bass_counts.values()))
            chord_fit = len(chord_pcs & pcs) / max(1, len(chord_pcs))
            rank = fit * 3 + chord_fit + bass_support - 0.04 * len(intervals)
            options.append((rank, root, name, intervals, fit))
    result = []
    for _, root, name, intervals, fit in sorted(options, reverse=True):
        if any(s["root"] == PITCH[root] and s["intervals"] == list(intervals) for s in result):
            continue
        result.append(
            {
                "name": f"{PITCH[root]} · {name}",
                "root": PITCH[root],
                "root_pc": root,
                "intervals": list(intervals),
                "notes": [PITCH[(root + i) % 12] for i in intervals],
                "degrees": [DEGREES[i] for i in intervals],
                "coverage": round(fit, 2),
                "reason": "Сопоставление высот участка с басом и созвучиями. "
                "Проверяй дополнительные звуки в момент смены гармонии.",
            }
        )
        if len(result) == 3:
            break
    return result


def make_analysis(tracks, tid, pieces, tpq, tempo, kind, headers):
    target = tracks[tid]
    tuning = target["tuning"]
    layers = {k: [] for k in tracks}
    offset = 0
    bars = []
    for m in pieces:
        length = target["measures"][m - 1]["length_ticks"]
        bars.append(
            {
                "measure": m,
                "start": offset,
                "end": offset + length,
                "meter": headers[m - 1]["meter"],
            }
        )
        for k, tr in tracks.items():
            for e in tr["measures"][m - 1]["events"]:
                if e["notes"]:
                    layers[k].append({**e, "tick": offset + e["tick"], "written_measure": m})
        offset += length
    source = layers[tid]
    # Preserve explicit rests in the target voice for the rhythmic teaching view.
    target_beats = []
    offset_at = 0
    for m in pieces:
        target_beats.extend(
            {**e, "tick": offset_at + e["tick"]} for e in target["measures"][m - 1]["events"]
        )
        offset_at += target["measures"][m - 1]["length_ticks"]
    bass_id = next((k for k, t in tracks.items() if "bass" in t["name"].lower()), None)
    bass_events = layers.get(bass_id, [])

    def sounding(events, tick):
        return [
            n
            for e in events
            for n in e["notes"]
            if n["type"] == "normal" and e["tick"] <= tick < e["tick"] + n["duration_ticks"]
        ]

    bass_counts = Counter(
        n["midi"] % 12 for e in bass_events for n in e["notes"] if n["type"] == "normal"
    )
    root = bass_counts.most_common(1)[0][0] if bass_counts else None
    source_pcs = {n["midi"] % 12 for e in source for n in e["notes"] if n["type"] == "normal"}
    harmony = []
    ticks = sorted(
        {0, offset}
        | {e["tick"] for events in layers.values() for e in events}
        | {
            e["tick"] + n["duration_ticks"]
            for events in layers.values()
            for e in events
            for n in e["notes"]
            if e["tick"] + n["duration_ticks"] < offset
        }
    )
    chord_pcs = set()
    for a, b in zip(ticks, ticks[1:], strict=False):
        bass = sounding(bass_events, a)
        bass_midi = min((n["midi"] for n in bass), default=None)
        notes = [
            n for k, t in tracks.items() if not t["percussion"] for n in sounding(layers[k], a)
        ]
        pcs = {n["midi"] % 12 for n in notes}
        if not pcs:
            continue
        label = chord_name(pcs, bass_midi)
        key = (label, PITCH[bass_midi % 12] if bass_midi is not None else None, tuple(sorted(pcs)))
        if harmony and harmony[-1]["key"] == key and harmony[-1]["end"] == a:
            harmony[-1]["end"] = b
        else:
            harmony.append(
                {
                    "start": a,
                    "end": b,
                    "key": key,
                    "chord": label,
                    "bass": key[1],
                    "notes": [PITCH[p] for p in sorted(pcs)],
                }
            )
        if label:
            chord_pcs.update(pcs)
    for h in harmony:
        del h["key"]
    scales = scale_options(source_pcs, bass_counts, chord_pcs)
    vocabulary = {
        "name": "Локальный словарь",
        "root": PITCH[root] if root is not None else None,
        "root_pc": root,
        "notes": [PITCH[p] for p in sorted(source_pcs)],
        "degrees": [
            DEGREES[(p - root) % 12] if root is not None else "—" for p in sorted(source_pcs)
        ],
        "intervals": [(p - root) % 12 if root is not None else None for p in sorted(source_pcs)],
        "reason": "Высоты непосредственно встречаются в выбранной партии.",
    }
    scales.append(vocabulary)
    fretted = [
        n["fret"] for e in source for n in e["notes"] if n["type"] == "normal" and n["fret"] > 0
    ]
    lo, hi = (max(0, min(fretted) - 1), min(24, max(fretted) + 1)) if fretted else (0, 4)
    if hi - lo > 8:
        # Keep a compact region and expose the other positions as separate ranges.
        ranges = sorted({(max(0, (f // 5) * 5 - 1), min(24, (f // 5) * 5 + 4)) for f in fretted})
    else:
        ranges = [(lo, hi)]
    boards = []
    for scale in scales:
        scale_pcs = {PITCH.index(n) for n in scale["notes"]}
        scale_root = scale.get("root_pc")
        for low, high in ranges:
            positions = []
            source_positions = {
                (n["string"], n["fret"])
                for e in source
                for n in e["notes"]
                if n["type"] == "normal"
            }
            for string, base in enumerate(tuning, 1):
                for fret in sorted(
                    set(range(low, high + 1)) | ({0} if (string, 0) in source_positions else set())
                ):
                    midi = base + fret
                    pc = midi % 12
                    if pc not in scale_pcs and (string, fret) not in source_positions:
                        continue
                    degree = DEGREES[(pc - scale_root) % 12] if scale_root is not None else "—"
                    role = (
                        "anchor"
                        if pc == root
                        else "chord"
                        if pc in chord_pcs
                        else "source"
                        if (string, fret) in source_positions
                        else "additional"
                    )
                    positions.append(
                        {
                            "string": string,
                            "fret": fret,
                            "midi": midi,
                            "name": pitch(midi),
                            "degree": degree,
                            "role": role,
                            "source": (string, fret) in source_positions,
                        }
                    )
            boards.append({"scale": scale["name"], "range": [low, high], "positions": positions})
    shapes, seen = [], set()
    for e in source:
        notes = [n for n in e["notes"] if n["type"] == "normal"]
        shape = tuple(sorted((n["string"], n["fret"]) for n in notes))
        if len(shape) > 1 and shape not in seen:
            seen.add(shape)
            shapes.append(
                {
                    "tick": e["tick"],
                    "strings": [{"string": s, "fret": f} for s, f in shape],
                    "notes": [pitch(n["midi"]) for n in notes],
                }
            )

    def preview_events(events):
        return [
            {
                "measure": e["written_measure"],
                "voice": e["voice"],
                "beat_index": e["tick"],
                "start_tick": e["tick"],
                "duration_ticks": n["duration_ticks"],
                "string": n["string"],
                "fret": n["fret"],
                "midi": n["midi"],
                "type": n["type"],
                "techniques": n["effects"],
            }
            for e in events
            for n in e["notes"]
        ]

    preview = {
        "id": "workshop",
        "label": "Исходная партия",
        "source_track_id": tid,
        "source_track_name": target["name"],
        "measure_start": pieces[0],
        "measure_end": pieces[-1],
        "tempo_bpm": tempo,
        "ticks_per_quarter": tpq,
        "duration_ticks": offset,
        "events_truncated": False,
        "selection_evidence": "События исходной партитуры",
        "events": preview_events(source),
        "accompaniment": [
            {
                "source_track_id": k,
                "percussion": tr["percussion"],
                "events": preview_events(layers[k]),
            }
            for k, tr in tracks.items()
            if k != tid
        ],
    }
    rhythm = [
        {
            "tick": e["tick"],
            "duration": e["duration_ticks"],
            "attack": bool(e["notes"]),
            "strings": [n["string"] for n in e["notes"]],
            "accent": any(
                any("accent" in effect.lower() for effect in n["effects"]) for n in e["notes"]
            ),
            "muted": any(n["type"] == "dead" or "ghostNote" in n["effects"] for n in e["notes"]),
            "palm_muted": any("palmMute" in n["effects"] for n in e["notes"]),
            "palm_strings": [n["string"] for n in e["notes"] if "palmMute" in n["effects"]],
            "open_strings": [n["string"] for n in e["notes"] if n["fret"] == 0],
            "dead_strings": [n["string"] for n in e["notes"]
                             if n["type"] == "dead" or "ghostNote" in n["effects"]],
        }
        for e in target_beats
    ]
    # Flag off-beat attacks sustained over the next beat without a new attack.
    attacks = {e["tick"] for e in rhythm if e["attack"]}
    for event in rhythm:
        bar = next((b for b in bars if b["start"] <= event["tick"] < b["end"]), None)
        event["syncopation"] = False
        if bar and event["attack"]:
            beat = tpq * 4 / bar["meter"][1]
            local = event["tick"] - bar["start"]
            next_beat = bar["start"] + (int(local // beat) + 1) * beat
            event["syncopation"] = (
                local % beat != 0
                and event["tick"] + event["duration"] > next_beat
                and next_beat not in attacks
                and next_beat < bar["end"]
            )
    guidance = {
        "riff": "Найди низкую опору и сравни повторные атаки с движением верхнего голоса.",
        "chords": "Сохрани гармоническую форму. Сравни общий удар и раздельное извлечение струн.",
        "melody": "Пропой направление фразы. Найди опорные ступени и сравни их с движением баса.",
        "transition": "Удержи счёт до следующего входа. Выбирай звуки с учётом целевой гармонии.",
        "phrase": "Отдели короткие мотивы и сравни их окончания с басом.",
    }
    theory = (
        "Сравни выбранный звук с басом, затем со звуками созвучия. "
        "Совпадение или устойчивое сочетание помогает услышать опору. "
        "Ступени описывают расстояние от выбранного центра. "
        "При смене баса тот же звук может получить другую функцию."
    )
    return {
        "duration_ticks": offset,
        "bars": bars,
        "center": PITCH[root] if root is not None else None,
        "center_status": "hypothesis",
        "scales": scales,
        "boards": boards,
        "harmony": harmony,
        "bass_motion": [
            {
                "tick": e["tick"],
                "notes": [pitch(n["midi"]) for n in e["notes"] if n["type"] == "normal"],
            }
            for e in bass_events
        ],
        "shapes": shapes,
        "rhythm": rhythm,
        "preview": preview,
        "guidance": guidance.get(kind, guidance["phrase"]),
        "theory": theory,
        "techniques": sorted({x for e in source for n in e["notes"] for x in n["effects"]}),
        "own": "Выбери опоры из локального словаря, сохрани пульс и сравни результат с басом. "
        "Оставь паузу перед следующим входом, если она помогает форме.",
    }


def build_improvisation(context, catalog, explore=None, sync_status="unverified"):
    if context.get("score_sha256") != catalog.get("score_sha256"):
        raise ValueError("Score and catalog provenance differ")
    tpq, tempo = context["ticks_per_quarter"], context["tempo"]
    if tpq <= 0 or tempo <= 0:
        raise ValueError("Invalid musical clock")
    tracks = {str(t["id"]): t for t in context["tracks"]}
    guitars = [
        k
        for k, t in tracks.items()
        if not t["percussion"] and ("guitar" in t["name"].lower() or len(t["tuning"]) == 6)
    ]
    if not guitars:
        raise ValueError("No guitar tracks")
    visits = context["playback_visits"]
    if not visits:
        raise ValueError("No playback visits")
    total = max(v["playback_start_tick"] + v["length_ticks"] for v in visits)
    references = {}
    for f in catalog["fragments"]:
        tid = str(f["source_track_id"])
        if tid not in guitars:
            continue
        for m in range(f["measure_start"], f["measure_end"] + 1):
            references.setdefault(tid, []).append((m, f["id"], tracks[tid]["measures"][m - 1]))

    blocks, lanes = {}, []
    for track_index, tid in enumerate(guitars):
        measures = tracks[tid]["measures"]
        refs = references.get(tid, [])
        classification = {}
        for m, measure in enumerate(measures, 1):
            kind = material_kind(measure, tpq, track_index)
            exact = next((r for r in refs if signature(r[2]) == signature(measure)), None)
            best = max(((melodic_similarity(measure, r[2]), r[1]) for r in refs), default=(0, None))
            selected = next((r for r in refs if r[0] == m), None)
            if kind == "rest":
                coverage, fid = "rest", None
            elif selected:
                coverage, fid = "selected", selected[1]
            elif exact:
                coverage, fid = "repeat", exact[1]
            elif best[0] >= 0.40:
                coverage, fid = "related", best[1]
            else:
                coverage, fid = "unlearned", None
            classification[m] = (coverage, kind, fid)

        groups = []
        for visit in visits:
            m = visit["measure"]
            coverage, kind, fid = classification[m]
            if visit["occurrence"] > 1 and coverage == "selected":
                coverage = "repeat"
            # Adjacent written measures with the same musical role form a block.
            # A jump or repeat begins a new occurrence.
            key = (coverage, kind, fid)
            if groups and groups[-1]["key"] == key and groups[-1]["pieces"][-1] + 1 == m:
                groups[-1]["pieces"].append(m)
                groups[-1]["end_tick"] = visit["playback_start_tick"] + visit["length_ticks"]
            else:
                groups.append(
                    {
                        "key": key,
                        "pieces": [m],
                        "start_tick": visit["playback_start_tick"],
                        "end_tick": visit["playback_start_tick"] + visit["length_ticks"],
                    }
                )
        items = []
        seen = Counter()
        for g in groups:
            coverage, kind, fid = g["key"]
            pieces = g["pieces"]
            # The same notes in a different backing context are a different task.
            fingerprint = [
                tid,
                kind,
                [signature(measures[m - 1]) for m in pieces],
                [
                    [(k, signature(t["measures"][m - 1])) for k, t in tracks.items() if k != tid]
                    for m in pieces
                ],
            ]
            bid = hashlib.sha256(json.dumps(fingerprint, ensure_ascii=False).encode()).hexdigest()[
                :16
            ]
            seen[bid] += 1
            if bid not in blocks:
                needs_study = coverage in ("related", "unlearned") and kind != "rest"
                block = {
                    "id": bid,
                    "track_id": tid,
                    "kind": kind,
                    "coverage": coverage,
                    "fragment_id": fid,
                    "measures": pieces,
                    "needs_study": needs_study,
                    "analysis": None,
                }
                if needs_study:
                    block["analysis"] = make_analysis(
                        tracks, tid, pieces, tpq, tempo, kind, context["headers"]
                    )
                    block["analysis"]["preview"]["id"] = bid
                blocks[bid] = block
            item = {
                "block_id": bid,
                "start_tick": g["start_tick"],
                "end_tick": g["end_tick"],
                "measures": pieces,
                "occurrence": seen[bid],
                "coverage": "repeat" if seen[bid] > 1 and coverage == "selected" else coverage,
            }
            if (
                items
                and items[-1]["block_id"] == bid
                and items[-1]["end_tick"] == item["start_tick"]
            ):
                items[-1]["end_tick"] = item["end_tick"]
                items[-1]["repetitions"] += 1
                items[-1]["visits"].append(item)
            else:
                items.append({**item, "repetitions": 1, "visits": [item]})
        lanes.append({"track_id": tid, "name": tracks[tid]["name"], "items": items})
    # Return only compact map data and analyses of unique, unstudied blocks.
    return {
        "schema_version": "improvisation-2",
        "tempo": tempo,
        "ticks_per_quarter": tpq,
        "duration_ticks": total,
        "alignment": sync_status,
        "lanes": lanes,
        "blocks": blocks,
        "coverage_note": "Программа показывает выбранный материал, а не фактическое освоение.",
    }


def prepared_improvisation(analysis):
    """Use reviewed teaching text only while its source files still match."""
    manifest = analysis / "improvisation-lesson-manifest.json"
    snapshot = analysis / "improvisation-lesson.json"
    required = (
        "improvisation-context.json",
        "fragment-catalog.json",
        "sync-assessment.json",
        "improvisation-lesson.json",
    )
    if not manifest.is_file() or not snapshot.is_file():
        return None
    try:
        hashes = read_json(manifest)
        for name in required:
            path = analysis / name
            actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
            if name not in hashes or hashes[name] != actual:
                return None
        lesson = read_json(snapshot)
        if lesson.get("schema_version") == "improvisation-2" and isinstance(
            lesson.get("blocks"), dict
        ):
            return lesson
    except (OSError, ValueError, TypeError, HTTPException):
        return None
    return None


def improvisation_lesson():
    root = research_root()
    path = root / "analysis" / "improvisation-context.json"
    if not path.is_file():
        raise HTTPException(503, "Обновлённый анализ Improvisation ещё не подготовлен")
    context = read_json(path)
    catalog = read_json(root / "analysis" / "fragment-catalog.json")
    score = root / "sources" / "guitar.gp3"
    if score.is_file() and hashlib.sha256(score.read_bytes()).hexdigest() != context.get(
        "score_sha256"
    ):
        raise HTTPException(503, "Партитура изменилась. Подготовьте контекст заново")
    prepared = prepared_improvisation(root / "analysis")
    if prepared is not None:
        return workshop_contract(prepared, context)
    sync_path = root / "analysis" / "sync-assessment.json"
    sync = read_json(sync_path).get("status", "unverified") if sync_path.is_file() else "unverified"
    try:
        return workshop_contract(build_improvisation(context, catalog, sync_status=sync), context)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise HTTPException(503, "Контекст Improvisation не прошёл проверку") from exc
