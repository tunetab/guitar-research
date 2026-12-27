"""Presentation contract derived from the existing lesson; never generates music."""
from copy import deepcopy

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WorkshopPrompt(StrictModel):
    label: str
    action: str
    listen_for: str


class WorkshopTools(StrictModel):
    structure: WorkshopPrompt
    ear: WorkshopPrompt
    create: WorkshopPrompt
    theory: WorkshopPrompt
    source: str = "score_and_existing_lesson"


class PlanVisit(StrictModel):
    block_id: str
    track_id: str
    start_tick: int = Field(ge=0)
    end_tick: int = Field(gt=0)
    action: str
    fragment_id: str | None


def tools_for(block: dict) -> dict:
    a = block["analysis"]
    kind = block["kind"]
    actions = {
        "riff": (
            "Сравни низкую опору с движением верхних звуков.",
            "Отбивай пульс ногой и найди первую низкую атаку на слух.",
            "Оставь низкую опору и придумай короткий ответ между её повторениями.",
            "Повтор низкого звука связывает разные окончания риффа.",
        ),
        "chords": (
            "Удерживай форму созвучия и сравни общие удары с отдельными струнами.",
            "Послушай смену плотности и найди момент следующего общего удара.",
            "Сохрани длительность формы и попробуй изменить силу или место удара.",
            "Несколько звуков одновременно дают созвучие; бас может двигаться отдельно.",
        ),
        "melody": (
            "Сравни направление мелодии и места длинных звуков.",
            "Пропой начало и найди его на локальном грифе сравнением звуков.",
            "Выбери опору, сыграй короткий ответ и оставь место перед следующим входом.",
            "Один звук в разных регистрах сохраняет высотное имя, но меняет окраску.",
        ),
        "transition": (
            "Послушай переход к следующему входу.",
            "Считай паузу и найди первую атаку следующего участка.",
            "Сохрани длину перехода и попробуй короткий ответ или паузу.",
            "Пауза отделяет фразы и помогает услышать границу.",
        ),
        "phrase": (
            "Раздели звучание на короткие мотивы и сравни окончания.",
            "Пропой начало, найди его на грифе и сравни следующий звук.",
            "Выбери опору и придумай окончание, оставив место перед следующим входом.",
            "Повтор и изменение окончания помогают связать мотивы.",
        ),
    }
    structure, ear, create, theory = actions.get(kind, actions["phrase"])
    return WorkshopTools(
        structure=WorkshopPrompt(label="Как устроено", action=structure,
                                 listen_for="Сравни атаки и паузы в синтезе партии."),
        ear=WorkshopPrompt(label="Подобрать на слух", action=ear,
                           listen_for="Проверь найденное повторным прослушиванием."),
        create=WorkshopPrompt(label="Придумать свою партию", action=create,
                              listen_for="Сравни свой ответ с басом и пульсом."),
        theory=WorkshopPrompt(label="Почему это звучит именно так",
                              action=a.get("theory", theory), listen_for=theory),
    ).model_dump()


def workshop_contract(lesson: dict, context: dict | None = None) -> dict:
    """Add UI guidance and a visit plan to a copy of the validated source lesson."""
    result = deepcopy(lesson)
    blocks = result["blocks"]
    tunings = {str(t["id"]): t["tuning"] for t in (context or {}).get("tracks", [])}
    for block in blocks.values():
        if block.get("needs_study") and block.get("analysis"):
            block["workshop"] = tools_for(block)
            analysis = block["analysis"]
            tuning = tunings.get(block["track_id"], [])
            for board in analysis.get("boards", []):
                for position in board["positions"]:
                    string, fret = position["string"], position["fret"]
                    if not (1 <= string <= len(tuning) and 0 <= fret <= 24
                            and tuning[string - 1] + fret == position["midi"]):
                        raise ValueError("Invalid workshop fretboard position")
            analysis["tuning"] = tuning
            for shape in analysis.get("shapes", []):
                shape["positions"] = [
                    {"string": p["string"], "fret": p["fret"],
                     "midi": tuning[p["string"] - 1] + p["fret"]}
                    for p in shape["strings"]
                ]
    plan = []
    for lane in result["lanes"]:
        for item in lane["items"]:
            block = blocks[item["block_id"]]
            coverage = item["coverage"]
            action = ("silence" if coverage == "rest" else
                      "practice" if coverage in {"selected", "repeat"} else
                      "choose")
            visit = PlanVisit(block_id=block["id"], track_id=lane["track_id"],
                              start_tick=item["start_tick"], end_tick=item["end_tick"],
                              action=action, fragment_id=block.get("fragment_id"))
            plan.append(visit.model_dump())
    # Surface only patterns actually present in the saved analysis.
    observations = []
    labels = {
        "riff": ("Рифф", "Сравни одиночные атаки и созвучия в партии."),
        "chords": ("Аккомпанемент", "Послушай общие удары по струнам и паузы между ними."),
        "melody": ("Мелодическое движение",
                   "Пропой короткую фразу и сравни её начало и окончание."),
    }
    for kind, (title, instruction) in labels.items():
        candidates = [b for b in blocks.values() if b.get("needs_study") and b["kind"] == kind]
        if candidates:
            example = max(candidates, key=lambda b: b["analysis"].get("duration_ticks", 0))
            observations.append({"title": title, "instruction": instruction,
                                 "block_id": example["id"]})
    result["observations"] = observations
    result["performance_plan"] = plan
    result["workshop_version"] = "1"
    return result
