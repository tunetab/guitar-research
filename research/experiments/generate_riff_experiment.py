"""Local score editing experiment. Requires research dependencies in backend/.venv."""
import copy
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import guitarpro
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend/src"))
from guitar_lab.analysis.score_repeats import unfold_measures  # noqa: E402

START = time.monotonic()
BASE = ROOT / "workspace/living-loving-maid"
OUT = BASE / "runs/improvisation-riff-experiment"
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "variations").mkdir(exist_ok=True)
(OUT / "audio").mkdir(exist_ok=True)
score = guitarpro.parse(str(BASE / "sources/guitar.gp3"))
visits = unfold_measures(score.measureHeaders)
NAMES = "C C# D D# E F F# G G# A A# B".split()
TPQ = 960
BPM = score.tempo


def write(path, data):
    (OUT / path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def name(midi):
    return NAMES[midi % 12] + str(midi // 12 - 1)


def effects(n):
    e = n.effect
    result = [k for k in ("ghostNote", "palmMute", "hammer", "vibrato", "letRing",
                           "staccato", "accentuatedNote", "heavyAccentuatedNote")
              if getattr(e, k, False)]
    for k in ("bend", "slides", "harmonic", "trill", "tremoloPicking", "grace"):
        if getattr(e, k, None):
            result.append(k)
    return result


tracks = []
for track in score.tracks:
    measures = []
    for m in track.measures:
        events = []
        for vi, voice in enumerate(m.voices):
            for bi, beat in enumerate(voice.beats):
                tick = beat.start - m.start
                notes = []
                for n in beat.notes:
                    midi = n.value if track.isPercussionTrack else track.strings[n.string - 1].value + n.value
                    notes.append({
                        "string": n.string, "fret": n.value, "midi": midi,
                        "pitch": name(midi) if not track.isPercussionTrack else None,
                        "type": n.type.name, "velocity": n.velocity,
                        "duration_ticks": round(beat.duration.time * n.durationPercent),
                        "effects": effects(n),
                        "effect_parameters": {
                            "bend_points": [{"position": p.position, "value": p.value,
                                             "vibrato": p.vibrato}
                                            for p in n.effect.bend.points] if n.effect.bend else [],
                            "slides": [x.name for x in n.effect.slides],
                            "left_finger": n.effect.leftHandFinger.name,
                            "right_finger": n.effect.rightHandFinger.name,
                        },
                        "left_finger_source": n.effect.leftHandFinger.name,
                    })
                events.append({"id": f"{track.number}:{m.number}:{vi}:{bi}", "tick": tick,
                               "quarter_position": tick / TPQ,
                               "duration_ticks": beat.duration.time, "rest": not bool(notes),
                               "voice": vi, "notes": notes})
        measures.append({"measure": m.number, "length_ticks": m.length, "events": events})
    tracks.append({"id": track.number, "name": track.name, "percussion": track.isPercussionTrack,
                   "tuning": [s.value for s in track.strings], "measures": measures})

headers = [{"measure": h.number, "length_ticks": h.length,
            "meter": [h.timeSignature.numerator, h.timeSignature.denominator.value],
            "repeat_open": h.isRepeatOpen, "repeat_close": h.repeatClose,
            "alternate": h.repeatAlternative} for h in score.measureHeaders]
visit_data = [vars(v) for v in visits]
write("score-context.json", {"tempo": BPM, "ticks_per_quarter": TPQ, "headers": headers,
                              "playback_visits": visit_data, "tracks": tracks})
guitar = tracks[1]["measures"]
source = guitar[0]
write("source-riff.json", {"track": "Guitar I", "coordinate": "written measure ticks",
                           "source": source, "context_file": "score-context.json",
                           "selected_catalog_id": "riff"})

# All edits use only events and pitches from the supplied score.
# A three-visit study: first written bar, its repeat, then written bar 2.
length = source["length_ticks"]
window = (3840, 5760)
tail = (10080, 11520)


def event_notes(e, normal=True):
    return [n for n in e["notes"] if not normal or n["type"] == "normal"]


def clone(e, tick=None, dur=None, notes=None):
    v = copy.deepcopy(e)
    if tick is not None:
        v["tick"] = tick
    if dur is not None:
        v["duration_ticks"] = dur
        for n in v["notes"]:
            n["duration_ticks"] = min(n["duration_ticks"], dur)
    if notes is not None:
        v["notes"] = copy.deepcopy(notes)
        if dur is not None:
            for n in v["notes"]:
                n["duration_ticks"] = min(n["duration_ticks"], dur)
    v["quarter_position"] = v["tick"] / TPQ
    v["rest"] = not bool(v["notes"])
    v["origin_id"] = e["id"]
    v["provenance"] = "edited_from_supplied_score"
    return v


def replace(events, bounds, replacement):
    a, b = bounds
    return sorted([copy.deepcopy(e) for e in events if not a <= e["tick"] < b] + replacement,
                  key=lambda e: (e["tick"], e["voice"]))


events = source["events"]
inside = [e for e in events if window[0] <= e["tick"] < window[1] and e["notes"]]
tail_events = [e for e in events if tail[0] <= e["tick"] < tail[1] and e["notes"]]
assert len(inside) >= 4 and len(tail_events) >= 4
# 1: reduce to upper voice and redistribute attacks inside the existing window.
chosen = [inside[i] for i in (0, 2, 3, -1)]
hook = [clone(e, tick=t, dur=d, notes=[max(event_notes(e), key=lambda n: n["midi"])])
        for e, t, d in zip(chosen, (3840, 4320, 4800, 5280), (360, 240, 360, 480), strict=True)]
# 2: select the provided C and C# attacks and their neighbouring source events.
colour = []
for pc in (0, 1):
    e = next(e for e in inside if any(n["midi"] % 12 == pc for n in event_notes(e)))
    n = next(n for n in event_notes(e) if n["midi"] % 12 == pc)
    colour.append((e, n))
blue = [clone(inside[0], tick=3840, dur=360, notes=[min(event_notes(inside[0]), key=lambda n:n["midi"])])]
blue += [clone(e, tick=t, dur=d, notes=[n]) for (e,n),t,d in
         zip(colour, (4320, 4560), (240, 480), strict=True)]
blue += [clone(inside[-1], tick=5280, dur=480,
               notes=[max(event_notes(inside[-1]), key=lambda n:n["midi"])])]
# 3: arpeggiate a source voicing, preserving its actual strings and pitches.
e = tail_events[0]
voicing = sorted(event_notes(e), key=lambda n:n["midi"])
chord = [clone(e, tick=10080+i*120, dur=120, notes=[n]) for i,n in enumerate(voicing)]
chord += [clone(tail_events[-1], tick=11280, dur=240)]
# 4: shift and thin alternate attacks, keeping pitches and final boundary.
rhythm = []
for i,e in enumerate(tail_events):
    t = e["tick"] + (120 if i % 2 else 0)
    end = tail_events[i+1]["tick"] if i+1 < len(tail_events) else tail[1]
    if t < end:
        rhythm.append(clone(e, tick=t, dur=end-t))
# 5: combine a reduced upper voice with a rest and a final source voicing.
free = [clone(inside[0], tick=3840, dur=240),
        clone(inside[2], tick=4320, dur=240,
              notes=[max(event_notes(inside[2]), key=lambda n:n["midi"])]),
        clone(inside[-1], tick=5160, dur=240,
              notes=[max(event_notes(inside[-1]), key=lambda n:n["midi"])]),
        clone(inside[-1], tick=5520, dur=240)]
variants = [
    ("melodic-hook", window, hook, "Верхний голос выделен из исходных событий, атаки перераспределены."),
    ("blues-variation", window, blue, "C и C♯ выделены из исходного окна, длительности изменены."),
    ("chord-embellishment", tail, chord, "Исходное созвучие разложено по струнам."),
    ("rhythmic-variation", tail, rhythm, "Часть атак сдвинута на 1/8 четверти (120 тиков)."),
    ("free-variation", window, free, "Чередование созвучия, верхнего голоса и пауз."),
]

def validate(items):
    errors = []
    occupied = {}
    for e in items:
        t = e["tick"]
        for n in e["notes"]:
            d = n["duration_ticks"]
            s = n["string"]
            if not (0 <= t < length and d > 0 and t+d <= length):
                errors.append(f"duration/boundary {e['id']} {s}")
            if tracks[1]["tuning"][s-1] + n["fret"] != n["midi"]:
                errors.append(f"pitch {e['id']} {s}")
            if n["type"] == "normal" and n["fret"] > 0:
                pass
            if occupied.get(s, -1) > t:
                errors.append(f"overlap string {s} at {t}")
            occupied[s] = max(occupied.get(s, -1), t+d)
    return errors


def plan(items):
    result = []
    for e in items:
        ns = [n for n in e["notes"] if n["type"] == "normal" and n["fret"] > 0]
        if not ns:
            continue
        low = min(n["fret"] for n in ns)
        high = max(n["fret"] for n in ns)
        result.append({"tick": e["tick"], "position_fret": low,
                       "span": high-low, "suggested_fingers":
                       [{"string": n["string"], "fret": n["fret"],
                         "finger": min(4, n["fret"]-low+1)} for n in ns],
                       "needs_review": high-low > 3})
    return result


SR = 22050
SECONDS_PER_TICK = 60 / BPM / TPQ
total_ticks = 2*length + guitar[1]["length_ticks"]
seconds = total_ticks * SECONDS_PER_TICK


def render(layers):
    out = np.zeros(round((seconds + .3)*SR), dtype=np.float64)
    for offset, measure, track in layers:
        for e in measure["events"]:
            for n in e["notes"]:
                start = round((offset+e["tick"])*SECONDS_PER_TICK*SR)
                dur = min(n["duration_ticks"]*SECONDS_PER_TICK, 1.8)
                count = min(round((dur+.06)*SR), len(out)-start)
                if count <= 0 or start < 0:
                    continue
                t = np.arange(count)/SR
                seed = int(hashlib.sha256((e["id"]+str(n["string"])).encode()).hexdigest()[:8],16)
                rng = np.random.default_rng(seed)
                env = np.minimum(t/.006, 1) * np.exp(-2.8*t/max(.15,dur))
                env *= np.clip((dur+.06-t)/.06, 0, 1)
                if track["percussion"] or n["type"] == "dead":
                    wave = rng.normal(0,.35,count)*np.exp(-45*t)
                else:
                    f = 440*2**((n["midi"]-69)/12)
                    wave = sum(np.sin(2*np.pi*f*k*t)/k**1.5 for k in range(1,6) if f*k < SR/2)
                    if "ghostNote" in n["effects"] or "palmMute" in n["effects"]:
                        env *= .55*np.exp(-12*t)
                gain = .035 if track["id"] == 2 else .015
                out[start:start+count] += wave*env*gain*n["velocity"]/95
    return out


def layers_for(middle, backing):
    layers = []
    for off, mi, replacement in [(0,0,None),(length,0,middle),(2*length,1,None)]:
        m = copy.deepcopy(guitar[mi])
        if replacement is not None:
            m["events"] = replacement
        layers.append((off,m,tracks[1]))
        if backing:
            for tr in (tracks[0],tracks[2],tracks[3]):
                layers.append((off,tr["measures"][mi],tr))
    return layers


original = copy.deepcopy(events)
all_results = []
for slug, bounds, edited, rationale in [("original", (0,0), [], "Без изменений")] + variants:
    result = original if slug == "original" else replace(original,bounds,edited)
    errors = validate(result)
    if errors:
        raise ValueError(f"{slug}: {errors[:8]}")
    if slug != "original":
        write(f"variations/{slug}.json", {"id": slug, "source_measure": 1,
              "playback_occurrence": 2, "edit_window_ticks": bounds, "rationale": rationale,
              "events": result, "finger_recommendations": plan(result),
              "provenance": "source score with explicit edits; not performer fingering"})
    all_results.append({"id": slug, "errors": errors,
                        "max_suggested_span": max((p["span"] for p in plan(result)),default=0),
                        "finger_review_count": sum(p["needs_review"] for p in plan(result))})
    for backing in (False, True):
        audio = render(layers_for(result,backing))
        filename = ("original" if slug=="original" else f"variation-{len(all_results)-1:02d}")
        filename += "-backing" if backing else ""
        sf.write(OUT / "audio" / (filename+".wav"), audio, SR, subtype="PCM_16")
        if np.max(np.abs(audio)) >= 1:
            raise ValueError("Clipping")
write("variation-windows.json", [{"id": x[0], "measure": 1, "occurrence": 2,
       "start_tick": x[1][0], "end_tick": x[1][1], "rationale": x[3]} for x in variants])
write("validation.json", {"results": all_results, "elapsed_seconds": time.monotonic()-START,
                          "visits": len(visits), "sample_rate": SR,
                          "limitations": ["Finger assignments are heuristic.",
                           "Synth uses simplified plucked tones and noise; effects are not fully rendered.",
                           "No audio-to-score alignment or human listening validation."]})
print(OUT, "seconds", round(time.monotonic()-START,2))

# Ensemble context at every source-riff beat, including notes still sounding.
ensemble = []
for e in events:
    tick = e["tick"]
    sounding = []
    for tr in tracks:
        for prior in tr["measures"][0]["events"]:
            if prior["tick"] > tick:
                continue
            active = [n for n in prior["notes"]
                      if prior["tick"] <= tick < prior["tick"]+n["duration_ticks"]]
            if active:
                sounding.append({"track": tr["name"], "event_id": prior["id"],
                                 "onset_tick": prior["tick"], "notes": active})
    ensemble.append({"source_event": e["id"], "tick": tick,
                     "sounding": sounding})
write("ensemble-context.json", ensemble)

comparisons = []
for number in (4,5,8,9,12,13,16,17):
    m = guitar[number-1]
    a = {e["tick"]: e for e in events if e["notes"]}
    b = {e["tick"]: e for e in m["events"] if e["notes"]}
    differences = []
    def signature(e):
        return [(n["string"], n["fret"], n["type"], n["effects"]) for n in e["notes"]]
    for tick in sorted(a.keys() | b.keys()):
        old, new = a.get(tick), b.get(tick)
        if old is None or new is None or signature(old) != signature(new) or (
                old["duration_ticks"] != new["duration_ticks"]):
            differences.append({"tick": tick, "source_event": old["id"] if old else None,
                                "other_event": new["id"] if new else None,
                                "kind": "added" if old is None else "removed" if new is None else "changed"})
    comparisons.append({"measure": number, "source_attacks": len(a), "other_attacks": len(b),
                        "differences": differences})
write("riff-analysis.json", {"reference": "Guitar I written measure 1",
      "blocks": [{"start_tick": 0, "end_tick": 3840, "function": "опорное созвучие и повторные атаки"},
                 {"start_tick": 3840, "end_tick": 5760, "function": "движение отдельных звуков"},
                 {"start_tick": 5760, "end_tick": 9600, "function": "возврат к повторным атакам"},
                 {"start_tick": 9600, "end_tick": 11520, "function": "пауза и завершающие созвучия"}],
      "comparisons": comparisons, "classification": "analytical interpretation",
      "ensemble_context": "ensemble-context.json"})
# Each tab column is an actual onset. Durations are explicit in the event file.
def tab(items):
    attacks = [e for e in items if e["notes"]]
    lines = []
    for start in range(0,len(attacks),8):
        chunk = attacks[start:start+8]
        lines.append("ticks  " + " ".join(f"{e['tick']:>5}" for e in chunk))
        lines.append("dur    " + " ".join(f"{e['duration_ticks']:>5}" for e in chunk))
        for string,label in enumerate(("e","B","G","D","A","E"),1):
            cells = []
            for e in chunk:
                n = next((n for n in e["notes"] if n["string"] == string), None)
                val = ("x" if n["type"] == "dead" else str(n["fret"])) if n else "-"
                cells.append(f"{val:>5}")
            lines.append(label + "      " + " ".join(cells))
        lines.append("")
    return "\n".join(lines)

tabs = ["# Табулатуры учебного окна\n\nКолонки — атаки, ticks — начало в такте, dur — длительность. "
        "Пустая ячейка не означает обязательное глушение. Полные паузы и эффекты сохранены в JSON.\n",
        "## Исходный такт 1\n\n    " + tab(events).replace("\n","\n    ")]
for slug,bounds,edited,rationale in variants:
    result = replace(events,bounds,edited)
    tabs.append(f"## {slug}\n\n{rationale}\n\n    " + tab(result).replace("\n","\n    "))
(OUT / "tablatures.md").write_text("\n\n".join(tabs) + "\n")

template = ROOT / "research/experiments/riff-report-template.md"
if template.exists():
    (OUT / "report.md").write_text(template.read_text())
(OUT / "validation-report.md").write_text(
    "# Техническая проверка\n\n"
    "Все шесть вариантов прошли проверку MIDI = строй + лад, положительных длительностей, "
    "границ такта и отсутствия пересечений на одной струне. Проверена максимальная ширина "
    "одновременного зажатия. Рекомендации пальцев эвристические.\n\n"
    + "\n".join(f"- {r['id']}: ошибок {len(r['errors'])}, максимальный разброс ладов "
                f"{r['max_suggested_span']}, позиций на ручную проверку {r['finger_review_count']}."
                for r in all_results)
    + "\n\nГармонический контекст сохранён по всем дорожкам в ensemble-context.json. "
    "Ручная оценка гармонии и удобства переходов остаётся необходимой. Синтезатор не "
    "воспроизводит достоверно бенды, слайды, легато, точную атаку и барабанный тембр. "
    "Сопровождение синтезировано отдельно без Guitar I. Проверена амплитуда без клиппинга. "
    "Прослушивание не выполнялось.\n")

# Window boundaries and local visual data are derived without inferring audio times.
def neighbouring(e):
    if not e:
        return None
    fretted = [n["fret"] for n in e["notes"] if n["type"] == "normal" and n["fret"] > 0]
    return {"event_id": e["id"], "tick": e["tick"],
            "notes": e["notes"], "hand_fret_range": [min(fretted), max(fretted)] if fretted else None}

def ensemble_at(tick):
    result = []
    for tr in tracks:
        if tr["id"] == 2:
            continue
        for e in tr["measures"][0]["events"]:
            active = [n for n in e["notes"] if e["tick"] <= tick < e["tick"]+n["duration_ticks"]]
            if active:
                result.append({"track": tr["name"], "event_id": e["id"], "notes": active})
    return result

windows, visuals = [], []
for slug,bounds,edited,rationale in variants:
    a,b = bounds
    before = next((e for e in reversed(events) if e["tick"] < a and e["notes"]),None)
    after = next((e for e in events if e["tick"] >= b and e["notes"]),None)
    original_window = [e for e in events if a <= e["tick"] < b]
    windows.append({"id":slug,"written_measure":1,"playback_occurrence":2,
                    "start_tick":a,"end_tick":b,"duration_ticks":b-a,
                    "duration_seconds_at_score_tempo":(b-a)*SECONDS_PER_TICK,
                    "start_quarter":a/TPQ,"end_quarter":b/TPQ,
                    "previous":neighbouring(before),"next":neighbouring(after),
                    "original_events":original_window,"rationale":rationale,
                    "change_type":"replace_within_existing_window",
                    "harmonic_context_at_edited_attacks":[
                       {"tick":e["tick"],"ensemble":ensemble_at(e["tick"])}
                       for e in edited if e["notes"]]})
    local = [n for e in edited for n in e["notes"] if n["type"] == "normal"]
    positions = sorted({(n["string"],n["fret"],n["midi"],n["pitch"]) for n in local})
    visuals.append({"id":slug,"window_ticks":[a,b],"strings":6,
                    "fret_range":[min((n["fret"] for n in local),default=0),
                                  max((n["fret"] for n in local),default=0)],
                    "positions":[{"string":s,"fret":f,"midi":m,"pitch":p,
                                  "interval_from_A_semitones":(m-69)%12}
                                 for s,f,m,p in positions],
                    "rhythm":[{"tick":e["tick"],"duration_ticks":e["duration_ticks"],
                               "strings":[n["string"] for n in e["notes"]]} for e in edited],
                    "tab_file":"tablatures.md"})
write("variation-windows.json", windows)
write("visual-materials.json", visuals)
