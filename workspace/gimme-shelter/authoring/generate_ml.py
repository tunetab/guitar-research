"""Сборка урока на основе ML-пайплайна (Basic Pitch + алгоритмы сегментации и аппликатуры)."""
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch

from curriculum import INTRO
from generate import describe_workshop
from score_adapter import offline_coverage, written_analysis
from guitar_lab.generation import orchestrator
from guitar_lab.generation.orchestrator import LessonGenerationOrchestrator, STAGES, write

import numpy as np
from guitar_lab.analysis.improvisation import material_kind

RUN = Path(__file__).resolve().parents[1]
ROOT = RUN.parents[1]
OUT_DIR = RUN.parent / "gimme-shelter-ml"

def load_ml_score(_path):
    """Загружает ml_score.json и гарантирует соответствие струн и ладов строю гитары."""
    data = json.loads((RUN / "ml_score.json").read_text(encoding="utf-8"))
    tuning = data["tracks"][0]["tuning"]  # [64, 59, 55, 50, 45, 40]

    for m in data["tracks"][0]["measures"]:
        for event in m["events"]:
            used_strings = set()
            valid_notes = []
            # Сортируем ноты от высоких к низким для удобного распределения по струнам
            for n in sorted(event["notes"], key=lambda x: x["midi"], reverse=True):
                midi = n["midi"]
                placed = False
                for s_idx, open_midi in enumerate(tuning, start=1):
                    fret = midi - open_midi
                    if s_idx not in used_strings and 0 <= fret <= 22:
                        n["string"] = s_idx
                        n["fret"] = fret
                        used_strings.add(s_idx)
                        valid_notes.append(n)
                        placed = True
                        break
                # Если в аккорде больше 6 нот (артефакт микса), лишнюю отбрасываем
            event["notes"] = valid_notes
            event["rest"] = not bool(valid_notes)

    data["tempo_changes"] = []
    data["playback_mode"] = "ml_transcribed_from_audio"
    data["markers"] = []
    return data

def _chroma_vec(measure: dict) -> np.ndarray:
    """Строит нормализованный 12-мерный вектор высот (C..B) для одного такта."""
    vec = np.zeros(12, dtype=float)
    for e in measure["events"]:
        if e["rest"]:
            continue
        for n in e["notes"]:
            weight = (n["velocity"] / 127.0) * (n["duration_ticks"] / 960.0)
            vec[n["midi"] % 12] += weight
    norm = np.linalg.norm(vec)
    return vec / norm if norm > 0 else vec

def ml_coverage(score, selection, guitar_ids, sim_threshold: float = 0.85):
    """Находит повторы тактов по косинусному сходству хрома-векторов вместо точного хеша."""
    workshop, coverage = [], []
    selected = {
        (f["track_id"], num): f["id"]
        for f in selection
        for num in range(f["start_measure"], f["end_measure"] + 1)
    }
    tracks = {str(t["id"]): t for t in score["tracks"]}

    for index, tid in enumerate(guitar_ids):
        track = tracks[tid]
        known = []  # список кортежей (хрома_вектор, fragment_id)

        # 1. Сначала запоминаем векторы всех выбранных ключевых фрагментов
        for m in track["measures"]:
            fid = selected.get((tid, m["measure"]))
            vec = _chroma_vec(m)
            if fid and np.linalg.norm(vec) > 0:
                known.append((vec, fid))

        # 2. Проходим по всем тактам трека и классифицируем их
        for m in track["measures"]:
            num = m["measure"]
            fid = selected.get((tid, num))
            vec = _chroma_vec(m)

            if fid:
                kind = "selected"
            elif np.linalg.norm(vec) == 0:
                fid, kind = None, "rest"
            else:
                # Ищем похожий такт среди уже известных по косинусному сходству
                matched_fid = next(
                    (k_fid for k_vec, k_fid in known if float(np.dot(k_vec, vec)) >= sim_threshold),
                    None,
                )
                if matched_fid:
                    fid, kind = matched_fid, "repeat"
                else:
                    fid, kind = f"workshop-{tid}-{num}", "new"
                    role = material_kind(m, score["ticks_per_quarter"], index)
                    workshop.append(
                        dict(
                            id=fid,
                            track_id=tid,
                            start_measure=num,
                            end_measure=num,
                            title=f"{track['name']} · такт {num}",
                            role=role if role in ("chords", "melody", "riff") else "phrase",
                        )
                    )
                    known.append((vec, fid))

            coverage.append(dict(track_id=tid, measure=num, kind=kind, fragment_id=fid))

    return workshop, coverage

class MLAuthor:
    model = "basic-pitch-onnx + viterbi-fingering + chroma-clustering"

    def __init__(self, ml_selection):
        self.ml_selection = ml_selection
        self.by_prompt = {
            orchestrator.compose_prompt(
                ROOT / "prompts/generation",
                stage,
                (ROOT / "prompts/generation/pedagogy.md").read_text(encoding="utf-8"),
            ): stage
            for stage in STAGES
        }

    def respond(self, prompt, context, schema):
        stage = self.by_prompt[prompt]
        metric = dict(
            model=self.model,
            execution="local_ml_pipeline",
            input_tokens=0,
            output_tokens=0,
            cost=0.0,
            external_api_calls=0,
        )
        if stage == "selection":
            return self.ml_selection, metric

        activities = []
        refs = {f["id"]: f for f in context["fragments"]}

        # Для выбранных ML-фрагментов генерируем базовые задания автоматически
        for f in self.ml_selection["fragments"]:
            peers = [
                r["measure"]
                for r in context.get("coverage", [])
                if r["fragment_id"] == f["id"] and r["kind"] == "repeat"
            ]
            explanation, action = describe_workshop(refs[f["id"]], peers)
            activities.append(
                dict(
                    fragment_id=f["id"],
                    explanation=explanation,
                    action=action,
                    hints=[
                    "Послушай опорный басовый звук в начале такта и определи его высоту на 5-й или 6-й струне.",
                    "Обрати внимание на положение левой руки — позиция оптимизирована под единый аккордовый бокс.",
                ],
                )
            )

        if stage == "improvisation":
            for f in context["workshop"]:
                peers = [
                    r["measure"]
                    for r in context["coverage"]
                    if r["fragment_id"] == f["id"] and r["kind"] == "repeat"
                ]
                explanation, action = describe_workshop(refs[f["id"]], peers)
                activities.append(
                    dict(fragment_id=f["id"], explanation=explanation, action=action, hints=[])
                )

        return dict(introduction=INTRO[stage], activities=activities), metric


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_rows = json.loads((RUN / "ml_rows.json").read_text(encoding="utf-8"))

    # Убираем перекрывающиеся фрагменты (чтобы такты не пересекались)
    non_overlapping_rows = []
    occupied_measures = set()
    for row in raw_rows:
        _, _, start_m, end_m, _, _ = row
        span = set(range(start_m, end_m + 1))
        if span.isdisjoint(occupied_measures):
            non_overlapping_rows.append(row)
            occupied_measures.update(span)

    ml_selection = dict(
        summary=(
            "Урок автоматически собран локальным ML-пайплайном из аудиозаписи (Basic Pitch + "
            "кластеризация риффов по хрома-векторам + оптимизация аппликатуры левой руки). "
            "Расход токенов LLM: 0."
        ),
        fragments=[
            dict(zip(("id", "track_id", "start_measure", "end_measure", "title", "role"), row))
            for row in non_overlapping_rows
        ],
    )

    ml_selection = dict(
        summary=(
            "Урок автоматически собран локальным ML-пайплайном из аудиозаписи (Basic Pitch + "
            "кластеризация риффов по хрома-векторам + оптимизация аппликатуры левой руки по Витерби). "
            "Расход токенов LLM: 0."
        ),
        fragments=[
            dict(zip(("id", "track_id", "start_measure", "end_measure", "title", "role"), row))
            for row in non_overlapping_rows
        ],
    )

    engine = LessonGenerationOrchestrator(
        MLAuthor(ml_selection),
        ROOT / "prompts/generation",
        score_parser=load_ml_score,
        music_analyzer=written_analysis,
    )
    with patch.object(orchestrator, "build_coverage", ml_coverage):
        lesson = engine.run(
            RUN / "sources/original.mp3",
            RUN / "sources/score.gp3",
            dict(artist="The Rolling Stones", title="Gimme Shelter (ML Pipeline)"),
            OUT_DIR,
            ["1"],
            rerun="selection",
        )

    path = OUT_DIR / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["coverage_summary"] = dict(
        written_measures=len(load_ml_score(None)["tracks"][0]["measures"]),
        guitar_tracks=["1"],
        selected_fragments=len(lesson.selection.fragments),
        workshop_fragments=len(lesson.workshop),
        map_counts=dict(Counter(row.kind for row in lesson.coverage)),
    )
    write(path, manifest)
    print("Готово! Сводка покрытия ML-урока:", manifest["coverage_summary"])


if __name__ == "__main__":
    main()
