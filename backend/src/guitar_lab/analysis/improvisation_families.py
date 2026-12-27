"""Musical families over the written score and its expanded performance order."""
from collections import Counter
from difflib import SequenceMatcher
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .improvisation import make_analysis


def events_for(track, measures):
    """Normalize ticks across written bars without losing simultaneous notes."""
    events = []
    offset = 0
    for m in measures:
        bar = track["measures"][m - 1]
        for e in bar["events"]:
            notes = tuple(sorted(
                (n["string"], n["fret"], n["midi"], n["type"],
                 tuple(n["effects"]), n["duration_ticks"])
                for n in e["notes"]
            ))
            events.append((offset + e["tick"], e["duration_ticks"], notes))
        offset += bar["length_ticks"]
    return events, offset


def compare_events(base, other):
    """Compare musical events, including timing, positions and articulation."""
    a, alen = base
    b, blen = other
    if a == b and alen == blen:
        return {"exact": True, "score": 1.0, "changes": [], "shared": len(a)}
    # Match pitch groups and rhythmic shape, independent of absolute onset.
    def tokens(events):
        return [(duration, tuple(sorted(n[2] for n in notes if n[3] == "normal")),
                 bool(notes)) for _, duration, notes in events]
    matcher = SequenceMatcher(None, tokens(a), tokens(b), autojunk=False)
    matches = matcher.get_matching_blocks()
    shared = sum(m.size for m in matches if m.size)
    sounding = sum(1 for m in matches for i in range(m.size) if a[m.a + i][2])
    score = 2 * shared / max(1, len(a) + len(b))
    changes = []
    if alen != blen:
        changes.append({"kind": "length", "tick": min(alen, blen)})
    for op, i, j, k, stop in matcher.get_opcodes():
        if op != "equal":
            tick = b[k][0] if k < len(b) else blen
            where = "start" if k == 0 else "end" if stop == len(b) else "middle"
            if op == "replace" and j - i == stop - k:
                for x, y in zip(a[i:j], b[k:stop], strict=True):
                    if x[0] != y[0] or x[1] != y[1]:
                        changes.append({"kind": "timing", "tick": y[0]})
                    if tuple(n[2] for n in x[2]) != tuple(n[2] for n in y[2]):
                        changes.append({"kind": "pitch", "tick": y[0]})
                    if tuple(n[4] for n in x[2]) != tuple(n[4] for n in y[2]):
                        changes.append({"kind": "technique", "tick": y[0]})
            else:
                changes.append({"kind": "events", "tick": tick, "where": where,
                                "removed": j - i, "added": stop - k})
        else:
            for x, y in zip(a[i:j], b[k:stop], strict=True):
                kinds = []
                if x[0] != y[0]:
                    kinds.append("timing")
                if x[2] != y[2]:
                    if [(n[0], n[1]) for n in x[2]] != [(n[0], n[1]) for n in y[2]]:
                        kinds.append("position")
                    if [n[5] for n in x[2]] != [n[5] for n in y[2]]:
                        kinds.append("duration")
                    if [n[4] for n in x[2]] != [n[4] for n in y[2]]:
                        kinds.append("technique")
                changes.extend({"kind": kind, "tick": y[0]} for kind in kinds)
    # Detect a uniform transposition only when the entire rhythmic sequence agrees.
    if len(a) == len(b) and a and alen == blen:
        shifts = set()
        for x, y in zip(a, b, strict=True):
            xp = sorted(n[2] for n in x[2] if n[3] == "normal")
            yp = sorted(n[2] for n in y[2] if n[3] == "normal")
            if x[:2] != y[:2] or len(xp) != len(yp):
                break
            shifts.update(v - u for u, v in zip(xp, yp, strict=True))
        else:
            if len(shifts) == 1 and 0 not in shifts:
                return {"exact": False, "score": 1.0, "shared": len(a),
                        "changes": [{"kind": "transpose", "semitones": shifts.pop(), "tick": 0}]}
    # Summarize repeated differences instead of repeating the same advice for every attack.
    by_kind = {}
    for change in changes:
        key = (change["kind"], change.get("where"))
        if key not in by_kind or change["tick"] < by_kind[key]["tick"]:
            by_kind[key] = change
    return {"exact": False, "score": round(score, 3), "shared": sounding,
            "changes": list(by_kind.values())[:6]}


def change_text(change):
    kind = change["kind"]
    if kind == "events":
        place = {"start": "в начале", "end": "в конце", "middle": "в середине"}[change["where"]]
        return f"Изменились атаки {place}. Сравни число звуков и остановки."
    return {
        "length": "Длина рисунка изменилась. Сравни момент остановки.",
        "timing": "Некоторые атаки сместились по счёту.",
        "pitch": "Изменились высоты. Сравни движение звуков в этом месте.",
        "duration": "Изменилась длительность звука. Сравни, когда его остановить.",
        "position": "Те же высоты записаны в другой области грифа.",
        "technique": "Изменились исполнительские пометки.",
        "transpose": "Рисунок перенесён по высоте. Найди новую отправную точку.",
    }[kind]


def family_lesson(lesson, context, catalog):
    """Return one analysis per family, unique material records and lightweight visits."""
    tracks = {str(t["id"]): t for t in context["tracks"]}
    fragments = {f["id"]: f for f in catalog["fragments"]}
    original = lesson["blocks"]
    # Prefer a curriculum fragment as a family base.
    ordered = sorted(original.values(), key=lambda b: (
        b["coverage"] != "selected", b["coverage"] != "repeat", b["measures"][0], b["id"]
    ))
    materials, families, mapping, fingerprints = {}, {}, {}, {}
    analyses = {}
    candidates = []
    for block in ordered:
        bid, tid = block["id"], block["track_id"]
        score = events_for(tracks[tid], block["measures"])
        exact_key = (tid, repr(score))
        if exact_key in fingerprints:
            mapping[bid] = fingerprints[exact_key]
            continue
        fid = "family-" + bid
        base = None
        delta = None
        if block["kind"] != "rest":
            possible = []
            for candidate in candidates:
                if candidate["track"] != tid or candidate["kind"] != block["kind"]:
                    continue
                comparison = compare_events(candidate["score"], score)
                if comparison["shared"] >= 3 and comparison["score"] >= .60:
                    possible.append((comparison["score"], candidate, comparison))
            if possible:
                _, candidate, delta = max(possible, key=lambda x: x[0])
                fid, base = candidate["family"], candidate["id"]
        mid = bid
        fingerprints[exact_key] = mid
        mapping[bid] = mid
        covered = block["coverage"] in {"selected", "repeat"} and bool(block["fragment_id"])
        fragment_id = block["fragment_id"] if covered else None
        if fragment_id and fragment_id not in fragments:
            raise ValueError("Invalid Practice reference")
        analysis = block.get("analysis")
        if not analysis and block["kind"] != "rest":
            analysis = make_analysis(tracks, tid, block["measures"],
                                     context["ticks_per_quarter"], context["tempo"],
                                     block["kind"], context["headers"])
        if analysis:
            tuning = tracks[tid]["tuning"]
            analysis = {**analysis, "tuning": tuning}
            analysis["shapes"] = [
                {**shape, "positions": [
                    {**p, "midi": tuning[p["string"] - 1] + p["fret"]}
                    for p in shape["strings"]
                ]} for shape in analysis.get("shapes", [])
            ]
            preview = analysis["preview"]
            # Keep sound playback separate from the shared teaching tools.
            tools = {k: v for k, v in analysis.items() if k != "preview"}
        else:
            preview, tools = None, None
        analyses[bid] = tools
        materials[mid] = {
            "id": mid, "family_id": fid, "base_id": base, "kind": block["kind"],
            "covered": covered, "practice_id": fragment_id,
            "measures": block["measures"], "audio": preview,
            "changes": [{**c, "text": change_text(c)} for c in (delta or {}).get("changes", [])],
        }
        if base:
            base_pcs = {n[2] % 12 for _, _, notes in candidate["score"][0]
                        for n in notes if n[3] == "normal"}
            focus = {(n[0], n[1], n[2]) for _, _, notes in score[0] for n in notes
                     if n[3] == "normal" and n[2] % 12 not in base_pcs}
            materials[mid]["focus"] = [
                {"string": st, "fret": fret, "midi": midi}
                for st, fret, midi in sorted(focus, key=lambda x: (x[1], x[0]))[:6]
            ]
        if fid not in families:
            families[fid] = {"id": fid, "base_id": mid, "members": [], "tools": tools,
                             "track_id": tid, "kind": block["kind"]}
            if block["kind"] != "rest":
                candidates.append({"id": mid, "family": fid, "track": tid, "kind": block["kind"],
                                   "score": score})
        families[fid]["members"].append(mid)
    # Resolve exact repeats even when they were separate blocks in the older map.
    lanes, seen, backing, audio_contexts = [], Counter(), {}, {}
    for lane in lesson["lanes"]:
        visits = []
        for item in lane["items"]:
            for occurrence in item.get("visits", [item]):
                mid = mapping[occurrence["block_id"]]
                seen[mid] += 1
                accompaniment = repr([
                    (tid, events_for(track, occurrence["measures"]))
                    for tid, track in tracks.items()
                    if tid != lane["track_id"] and not track["percussion"]
                ])
                changed_context = mid in backing and backing[mid] != accompaniment
                backing.setdefault(mid, accompaniment)
                canonical_measures = materials[mid]["measures"]
                canonical_backing = repr([
                    (tid, events_for(track, canonical_measures))
                    for tid, track in tracks.items()
                    if tid != lane["track_id"] and not track["percussion"]
                ])
                audio_context_id = None
                if accompaniment != canonical_backing and materials[mid]["kind"] != "rest":
                    import hashlib
                    audio_context_id = hashlib.sha256(
                        (mid + accompaniment).encode()
                    ).hexdigest()[:16]
                    if audio_context_id not in audio_contexts:
                        analysis = make_analysis(
                            tracks, lane["track_id"], occurrence["measures"],
                            context["ticks_per_quarter"], context["tempo"],
                            materials[mid]["kind"], context["headers"]
                        )
                        audio_contexts[audio_context_id] = analysis["preview"]
                visits.append({"material_id": mid, "family_id": materials[mid]["family_id"],
                               "measures": occurrence["measures"],
                               "start_tick": occurrence["start_tick"],
                               "end_tick": occurrence["end_tick"],
                               "repeat": seen[mid] > 1, "appearance": seen[mid],
                               "audio_context_id": audio_context_id,
                               "context_note": (
                                   "Партия повторяется, но сопровождение отличается. "
                                   "Послушай другие партии вместе с гитарой."
                               ) if changed_context else None})
        lanes.append({"track_id": lane["track_id"], "name": lane["name"], "items": visits})
    # Only curriculum data may be shown as tablature.
    for material in materials.values():
        pid = material["practice_id"]
        material["tab"] = None
        if pid:
            fragment = fragments[pid]
            offset, bounds = 0, []
            for measure in range(fragment["measure_start"], fragment["measure_end"] + 1):
                length = context["headers"][measure - 1]["length_ticks"]
                bounds.append({"measure": measure, "start": offset, "end": offset + length})
                offset += length
            material["tab"] = {**fragment, "measure_bounds": bounds}
    for family in families.values():
        base = materials[family["base_id"]]
        label = {"riff": "Рифф", "chords": "Аккордовый рисунок", "melody": "Мелодическая фраза",
                 "transition": "Переход", "rest": "Пауза", "phrase": "Фраза"}[family["kind"]]
        family["name"] = f"{label} · такт {base['measures'][0]}"
        for number, mid in enumerate(family["members"]):
            materials[mid]["name"] = family["name"] + (f" · Вариация {number}" if number else "")
            materials[mid]["first_measure"] = min(
                (v for lane in lanes for v in lane["items"] if v["material_id"] == mid),
                key=lambda v: v["start_tick"], default={"measures": materials[mid]["measures"]}
            )["measures"][0]
            materials[mid]["occurrences"] = sum(
                v["material_id"] == mid for lane in lanes for v in lane["items"]
            )
    # Teaching is scoped to the material, not to each performance visit.
    for mid, material in materials.items():
        family = families[material["family_id"]]
        if material["kind"] == "rest":
            instruction = {"type": "rest"}
        elif material["covered"]:
            instruction = {"type": "practice", "practice_id": material["practice_id"]}
        elif material["base_id"]:
            kinds = {change["kind"] for change in material["changes"]}
            tools = analyses[mid] or {}
            ticks = [change["tick"] for change in material["changes"]]
            bars = [bar for bar in tools.get("bars", [])
                    if any(bar["start"] <= tick < bar["end"] for tick in ticks)]
            scoped = {key: tools.get(key, [])
                      for key in ("tuning", "scales", "boards", "techniques")}
            scoped["bars"] = bars
            scoped["rhythm"] = [e for e in tools.get("rhythm", []) if any(
                b["start"] <= e["tick"] < b["end"] for b in bars)]
            scoped["shapes"] = [s for s in tools.get("shapes", []) if s["tick"] in ticks]
            components = []
            if kinds & {"timing", "duration", "events", "length"}:
                components.append("rhythm")
            if "pitch" in kinds or "transpose" in kinds or "events" in kinds:
                components.append("positions")
            if "position" in kinds:
                components.append("position")
            if "technique" in kinds:
                components.append("technique")
            if material["kind"] == "chords" and scoped["shapes"] and kinds & {
                "pitch", "position", "transpose", "events"
            }:
                components.append("chords")
            if not set(components) & {"positions", "position"}:
                scoped["boards"], scoped["scales"] = [], []
            else:
                score, _ = events_for(tracks[family["track_id"]], material["measures"])
                frets = [n[1] for tick, _, notes in score if tick in ticks
                         for n in notes if n[3] == "normal" and n[1] > 0]
                if frets:
                    lo, hi = max(1, min(frets) - 1), max(frets) + 1
                    scoped["boards"] = [
                        {**board, "range": [lo, hi], "positions": [
                            p for p in board["positions"] if lo <= p["fret"] <= hi or p["fret"] == 0
                        ]} for board in scoped["boards"]
                        if board["range"][0] <= hi and board["range"][1] >= lo
                    ][:1]
            if "chords" not in components:
                scoped["shapes"] = []
            if "technique" not in components:
                scoped["techniques"] = []
            else:
                score, _ = events_for(tracks[family["track_id"]], material["measures"])
                scoped["techniques"] = sorted({
                    effect for tick, _, notes in score if tick in ticks
                    for n in notes for effect in n[4]
                })
            base_tools = analyses[family["base_id"]] or {}
            scoped["base_rhythm"] = [e for e in base_tools.get("rhythm", []) if any(
                b["start"] <= e["tick"] < b["end"] for b in bars)] if "rhythm" in components else []
            if "rhythm" not in components:
                scoped["rhythm"] = []
                scoped["bars"] = []
            instruction = {"type": "variation", "components": components, "tools": scoped}
        else:
            tools = analyses[mid] or {}
            components = ["listening", "creation"]
            if tools.get("boards") and material["kind"] in {
                "riff", "melody", "phrase", "transition"
            }:
                components.append("positions")
            if tools.get("shapes") and material["kind"] in {"chords", "riff"}:
                components.append("chords")
            if tools.get("rhythm"):
                components.append("rhythm")
            if tools.get("techniques"):
                components.append("technique")
            if tools.get("theory"):
                components.append("theory")
            instruction = {"type": "new", "components": components}
        material["instruction"] = instruction
    for family in families.values():
        base = materials[family["base_id"]]
        if base["instruction"]["type"] != "new":
            family["tools"] = None
    result = {"schema_version": "improvisation-families-1", "tempo": lesson["tempo"],
            "ticks_per_quarter": lesson["ticks_per_quarter"],
            "duration_ticks": lesson["duration_ticks"], "alignment": lesson["alignment"],
            "lanes": lanes, "materials": materials, "families": families,
            "audio_contexts": audio_contexts,
            "performance_bars": [
                {"measure": v["measure"], "start": v["playback_start_tick"],
                 "end": v["playback_start_tick"] + v["length_ticks"], "occurrence": v["occurrence"]}
                for v in context["playback_visits"]
            ],
            "counts": {"families": sum(f["kind"] != "rest" for f in families.values()),
                       "bases": sum(f["kind"] != "rest" for f in families.values()),
                       "variations": sum(bool(m["base_id"]) for m in materials.values()),
                       "repeated_visits": sum(max(0, n - 1) for mid, n in seen.items()
                                              if materials[mid]["kind"] != "rest"),
                       "rest_visits": sum(n for mid, n in seen.items()
                                          if materials[mid]["kind"] == "rest")}}
    validate_families(result, fragments)
    return result


def validate_families(result, fragments):
    materials, families = result["materials"], result["families"]
    for mid, material in materials.items():
        family = families.get(material["family_id"])
        if not family or mid not in family["members"]:
            raise ValueError("Invalid family reference")
        if material["base_id"] and material["base_id"] != family["base_id"]:
            raise ValueError("Invalid base reference")
        if material["practice_id"] and material["practice_id"] not in fragments:
            raise ValueError("Invalid Practice reference")
        if bool(material["tab"]) != bool(material["covered"]):
            raise ValueError("Only curriculum material can expose a tab")
    for lane in result["lanes"]:
        end = 0
        for visit in lane["items"]:
            if visit["material_id"] not in materials or visit["start_tick"] != end:
                raise ValueError("Invalid performance sequence")
            if visit["end_tick"] <= end:
                raise ValueError("Invalid occurrence duration")
            end = visit["end_tick"]
        if end != result["duration_ticks"]:
            raise ValueError("Incomplete performance sequence")


class TeachingExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    explanation: str = Field(min_length=1, max_length=1200)
    action: str = Field(min_length=1, max_length=800)
    components: list[Literal["positions", "position", "chords", "rhythm", "technique",
                             "theory", "listening", "creation"]] | None = None


class FamilyInterpretation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    families: list[TeachingExplanation]
    variations: list[TeachingExplanation]


def apply_family_interpretation(result, response):
    """Validate an explicitly supplied teacher response; never select a provider."""
    parsed = FamilyInterpretation.model_validate(response)
    family_ids = [e.id for e in parsed.families]
    variation_ids = [e.id for e in parsed.variations]
    if len(set(family_ids)) != len(family_ids) or len(set(variation_ids)) != len(variation_ids):
        raise ValueError("Duplicate teaching reference")
    if any(i not in result["families"] for i in family_ids):
        raise ValueError("Unknown teaching family")
    if any(i not in result["materials"] or
           result["materials"][i]["instruction"]["type"] != "variation"
           for i in variation_ids):
        raise ValueError("Unknown teaching variation")
    from copy import deepcopy

    updated = deepcopy(result)
    for entry in parsed.families:
        updated["families"][entry.id]["teaching"] = entry.model_dump(exclude={"id", "components"})
        instruction = updated["materials"][updated["families"][entry.id]["base_id"]]["instruction"]
        if entry.components is not None and instruction["type"] == "new":
            instruction["components"] = [
                c for c in instruction["components"] if c in entry.components
            ]
    for entry in parsed.variations:
        material = updated["materials"][entry.id]
        material["teaching"] = entry.model_dump(exclude={"id", "components"})
        if entry.components is not None:
            instruction = material["instruction"]
            instruction["components"] = [
                c for c in instruction["components"] if c in entry.components
            ]
    return updated


def generate_family_interpretation(result, provider, system_prompt, max_output_tokens=4096):
    """Explicit single Astra request for the offline generation orchestrator.

    No endpoint or credentials are selected here. The caller supplies the provider.
    """
    if str(getattr(provider, "model", "")).casefold() != "astra":
        raise ValueError("Astra is required; model substitution is disabled")
    def evidence(family):
        tools = family.get("tools") or {}
        rhythm = tools.get("rhythm", [])
        return {
            "attacks": sum(e["attack"] for e in rhythm),
            "rests": sum(not e["attack"] for e in rhythm),
            "accents": sum(e["accent"] for e in rhythm),
            "palm_mutes": sum(e.get("palm_muted", False) for e in rhythm),
            "shapes": len(tools.get("shapes", [])),
            "scale_hypotheses": [s["name"] for s in tools.get("scales", [])],
            "score_techniques": tools.get("techniques", []),
        }
    context = {
        "families": [
            {"id": f["id"], "name": f["name"], "kind": f["kind"],
             "base_covered": result["materials"][f["base_id"]]["covered"],
             "score_evidence": evidence(f),
             "available_components": result["materials"][f["base_id"]]["instruction"].get(
                 "components", []),
             "variations": [
                 {"id": mid, "changes": result["materials"][mid]["changes"],
                  "available_components": result["materials"][mid]["instruction"]["components"]}
                 for mid in f["members"]
                 if result["materials"][mid]["instruction"]["type"] == "variation"
             ]}
            for f in result["families"].values()
            if result["materials"][f["base_id"]]["instruction"]["type"] == "new"
            or any(result["materials"][mid]["instruction"]["type"] == "variation"
                   for mid in f["members"])
        ]
    }
    # The injected adapter must be configured with the current system prompt.
    if getattr(provider, "system_prompt", system_prompt) != system_prompt:
        raise ValueError("Provider prompt differs from the current prompt")
    reply = provider.respond(context, [], {}, FamilyInterpretation.model_json_schema(),
                             max_output_tokens)
    if reply.calls or reply.lesson is None:
        raise ValueError("Astra did not return a structured interpretation")
    updated = apply_family_interpretation(result, reply.lesson)
    return updated, {"model": "Astra", "input_tokens": reply.input_tokens,
                     "output_tokens": reply.output_tokens}


def interpretation_fingerprint(analysis, prompt_path):
    import hashlib

    names = ("improvisation-context.json", "fragment-catalog.json",
             "improvisation-lesson.json", "improvisation-lesson-manifest.json")
    paths = [analysis / name for name in names] + [prompt_path]
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
            if path.is_file()}


def prepare_family_interpretation(result, provider, analysis, prompt_path):
    """Explicit offline generation only. Never called by the web API."""
    import json

    from ..storage import write_json

    prompt = prompt_path.read_text(encoding="utf-8")
    updated, usage = generate_family_interpretation(result, provider, prompt)
    response = {
        "families": [{"id": f["id"], **f["teaching"], "components":
                      updated["materials"][f["base_id"]]["instruction"].get("components")}
                     for f in updated["families"].values()
                     if "teaching" in f],
        "variations": [{"id": m["id"], **m["teaching"],
                        "components": m["instruction"]["components"]}
                       for m in updated["materials"].values()
                       if "teaching" in m],
    }
    artifact = {"usage": usage, "inputs": interpretation_fingerprint(analysis, prompt_path),
                "response": response}
    write_json(analysis / "improvisation-family-teaching.json",
               json.dumps(artifact, ensure_ascii=False, indent=2))
    return updated, usage


def load_family_interpretation(result, analysis, prompt_path):
    """Read a matching offline artifact if one was explicitly prepared."""
    import json

    path = analysis / "improvisation-family-teaching.json"
    if not path.is_file():
        return result
    artifact = json.loads(path.read_text(encoding="utf-8"))
    if artifact.get("usage", {}).get("model") != "Astra":
        raise ValueError("Unexpected teaching model")
    if artifact.get("inputs") != interpretation_fingerprint(analysis, prompt_path):
        raise ValueError("Stale family teaching artifact")
    return apply_family_interpretation(result, artifact["response"])
