from pathlib import Path
import numpy as np
from basic_pitch.inference import predict
from basic_pitch import ICASSP_2022_MODEL_PATH
import json
from collections import Counter

TPQ = 960
STANDARD_TUNING = [64, 59, 55, 50, 45, 40]  # 1-я (E4) -> 6-я (E2) струна
NAMES = "C C# D D# E F F# G G# A A# B".split()


def midi_to_name(midi: int) -> str:
    return NAMES[midi % 12] + str(midi // 12 - 1)


def get_candidate_positions(midi: int, max_fret: int = 19) -> list[tuple[int, int]]:
    """Все возможные пары (струна 1..6, лад) для данной MIDI-ноты."""
    positions = []
    for string_idx, open_midi in enumerate(STANDARD_TUNING, start=1):
        fret = midi - open_midi
        if 0 <= fret <= max_fret:
            positions.append((string_idx, fret))
    return positions


def optimize_fingering_viterbi(chord_events: list[list[int]]) -> list[list[tuple[int, int]]]:
    """
    Решает проблему №3 друга (поведение левой руки):
    Находит последовательность позиций (струна, лад), минимизируя
    перемещение кисти между ударами и удерживая аккордовые формы.
    """
    if not chord_events:
        return []

    # Генерируем допустимые аппликатуры (состояния) для каждого события
    states_per_step = []
    for midis in chord_events:
        # Для простоты берем базовые комбинации без дублирования струн
        valid_combos = []
        candidates = [get_candidate_positions(m) for m in sorted(midis)]

        def backtrack(idx, current, used_strings):
            if idx == len(candidates):
                frets = [f for _, f in current if f > 0]
                span = (max(frets) - min(frets)) if frets else 0
                if span <= 4:  # Физическое ограничение растяжки руки (4 лада)
                    valid_combos.append(list(current))
                return
            for s, f in candidates[idx]:
                if s not in used_strings:
                    used_strings.add(s)
                    current.append((s, f))
                    backtrack(idx + 1, current, used_strings)
                    current.pop()
                    used_strings.remove(s)

        backtrack(0, [], set())
        if not valid_combos:  # Fallback, если аккорд слишком широкий
            valid_combos = [[c[0] for c in candidates if c]]
        states_per_step.append(valid_combos)

    # Динамическое программирование по времени
    def hand_center(combo):
        frets = [f for _, f in combo if f > 0]
        return np.mean(frets) if frets else 0.0

    dp = [{i: 0.0 for i in range(len(states_per_step[0]))}]
    backptr = [{}]

    for t in range(1, len(states_per_step)):
        dp.append({})
        backptr.append({})
        for j, curr_combo in enumerate(states_per_step[t]):
            curr_center = hand_center(curr_combo)
            best_cost, best_prev = float("inf"), 0
            for i, prev_combo in enumerate(states_per_step[t - 1]):
                # Штраф за сдвиг центра кисти + бонус за удержание тех же пальцев
                shift_cost = abs(curr_center - hand_center(prev_combo)) * 2.0
                same_notes_bonus = len(set(curr_combo) & set(prev_combo)) * -1.5
                cost = dp[t - 1][i] + shift_cost + same_notes_bonus
                if cost < best_cost:
                    best_cost, best_prev = cost, i
            dp[t][j] = best_cost
            backptr[t][j] = best_prev

    # Восстанавливаем оптимальный путь левой руки
    last_state = min(dp[-1], key=dp[-1].get)
    path = [states_per_step[-1][last_state]]
    for t in range(len(states_per_step) - 1, 0, -1):
        last_state = backptr[t][last_state]
        path.append(states_per_step[t - 1][last_state])
    return list(reversed(path))


def audio_to_score(audio_path: Path, bpm: int = 118, min_amp: float = 0.35) -> dict:
    """Конвертирует аудио через Basic Pitch в формат score_context.py."""
    onnx_path = str(ICASSP_2022_MODEL_PATH).replace("nmp", "nmp.onnx")
    _, _, note_events = predict(str(audio_path), model_or_model_path=ICASSP_2022_MODEL_PATH)

    # 1. Фильтрация шумов и сортировка по времени старта
    clean_notes = [
        (start, end, int(pitch), float(amp))
        for start, end, pitch, amp, _ in note_events
        if amp >= min_amp and (end - start) >= 0.05 and 40 <= pitch <= 88
    ]
    clean_notes.sort(key=lambda x: x[0])

    sec_per_tick = 60.0 / (bpm * TPQ)
    quantize_step = TPQ // 4  # Квантизация до 16-х нот (240 тиков)

    def sec_to_tick(sec: float) -> int:
        raw_tick = round(sec / sec_per_tick)
        return round(raw_tick / quantize_step) * quantize_step

    # 2. Группировка одновременных нот в аккорды/удары
    grouped = {}
    for start, end, midi, amp in clean_notes:
        tick = sec_to_tick(start)
        dur = max(quantize_step, sec_to_tick(end - start))
        grouped.setdefault(tick, []).append((midi, dur, amp))

    sorted_ticks = sorted(grouped.keys())
    chord_midis = [[n[0] for n in grouped[t]] for t in sorted_ticks]
    fingerings = optimize_fingering_viterbi(chord_midis)

    # 3. Разбиение на такты 4/4 (3840 тиков) с явным сохранением пауз (проблемы №1 и №2)
    measure_len = TPQ * 4
    max_tick = sorted_ticks[-1] + measure_len if sorted_ticks else measure_len
    num_measures = (max_tick // measure_len) + 1

    measures = []
    event_idx = 0
    for m_num in range(1, num_measures + 1):
        m_start = (m_num - 1) * measure_len
        m_end = m_num * measure_len
        m_events = []
        cursor = m_start

        while event_idx < len(sorted_ticks) and sorted_ticks[event_idx] < m_end:
            t = sorted_ticks[event_idx]
            # Если между нотами есть тишина — вставляем явную паузу!
            if t > cursor:
                m_events.append({
                    "id": f"1:{m_num}:0:rest_{cursor}",
                    "tick": cursor - m_start,
                    "quarter_position": (cursor - m_start) / TPQ,
                    "duration_ticks": t - cursor,
                    "rest": True,
                    "voice": 0,
                    "notes": [],
                })

            raw_notes = grouped[t]
            fingering = fingerings[event_idx]
            event_dur = max(n[1] for n in raw_notes)

            notes_payload = []
            for (midi, dur, amp), (string, fret) in zip(raw_notes, fingering):
                notes_payload.append({
                    "string": string,
                    "fret": fret,
                    "midi": midi,
                    "pitch": midi_to_name(midi),
                    "type": "normal",
                    "velocity": int(amp * 127),
                    "duration_ticks": dur,
                    "effects": [],
                    "effect_parameters": {
                        "bend_points": [],
                        "slides": [],
                        "left_finger": "none",
                        "right_finger": "none",
                    },
                    "left_finger_source": "none",
                })

            m_events.append({
                "id": f"1:{m_num}:0:{event_idx}",
                "tick": t - m_start,
                "quarter_position": (t - m_start) / TPQ,
                "duration_ticks": event_dur,
                "rest": False,
                "voice": 0,
                "notes": notes_payload,
            })
            cursor = t + event_dur
            event_idx += 1

        measures.append({"measure": m_num, "length_ticks": measure_len, "events": m_events})

    return {
        "tempo": bpm,
        "ticks_per_quarter": TPQ,
        "headers": [
            {
                "measure": i,
                "length_ticks": measure_len,
                "meter": list((4, 4)),
                "repeat_open": False,
                "repeat_close": 0,
                "alternate": 0,
            }
            for i in range(1, num_measures + 1)
        ],
        "playback_visits": [],
        "tracks": [
            {
                "id": 1,
                "name": "ML Transcribed Guitar",
                "gm_program": 29,
                "percussion": False,
                "tuning": STANDARD_TUNING,
                "measures": measures,
            }
        ],
    }

def measure_chroma(measure: dict) -> np.ndarray:
    """Строит 12-мерный вектор интенсивности нот (C..B) для такта."""
    vec = np.zeros(12, dtype=float)
    for e in measure["events"]:
        if e["rest"]:
            continue
        for n in e["notes"]:
            # Учитываем громкость и длительность ноты, чтобы отсеять случайные шумы
            weight = (n["velocity"] / 127.0) * (n["duration_ticks"] / TPQ)
            vec[n["midi"] % 12] += weight
    norm = np.linalg.norm(vec)
    return vec / norm if norm > 0 else vec

def extract_ml_rows(score: dict, min_rest_ticks: int = TPQ, sim_threshold: float = 0.85) -> list[tuple]:
    """
    Находит повторяющиеся риффы через косинусное сходство хрома-векторов
    и не склеивает фразы через длинные паузы.
    """
    measures = score["tracks"][0]["measures"]
    chromas = [measure_chroma(m) for m in measures]
    has_big_rest = [
        any(e["rest"] and e["duration_ticks"] >= min_rest_ticks for e in m["events"])
        for m in measures
    ]

    # Собираем кандидатов в 2-тактовые фразы (без разрыва паузой посередине)
    candidates = []
    for i in range(len(measures) - 1):
        if np.linalg.norm(chromas[i]) == 0 or np.linalg.norm(chromas[i + 1]) == 0:
            continue
        if has_big_rest[i]:
            continue
        pair_vec = np.concatenate([chromas[i], chromas[i + 1]])
        pair_vec /= np.linalg.norm(pair_vec)
        candidates.append((i + 1, pair_vec))

    # Кластеризация похожих риффов по порогу сходства
    clusters = []  # список из [эталонный_вектор, [номера_тактов]]
    for start_m, vec in candidates:
        matched = False
        for c in clusters:
            if float(np.dot(c[0], vec)) >= sim_threshold:
                # Не учитываем перекрывающиеся соседние такты (например, 1-2 и 2-3)
                if start_m - c[1][-1] >= 2:
                    c[1].append(start_m)
                matched = True
                break
        if not matched:
            clusters.append([vec, [start_m]])

    # Сортируем кластеры по количеству повторений в песне
    clusters.sort(key=lambda c: len(c[1]), reverse=True)

    rows = []
    for idx, (_, occurrences) in enumerate(clusters[:6], start=1):
        start_m = occurrences[0]
        end_m = start_m + 1
        count = len(occurrences)
        role = "riff" if count >= 3 else "phrase"
        title = f"ML-паттерн #{idx} (повторов: {count}, такты {occurrences[:5]})"
        rows.append((f"ml-frag-{idx}", "1", start_m, end_m, title, role))

    return rows

if __name__ == "__main__":
    out_dir = Path("workspace/gimme-shelter")
    score_file = out_dir / "ml_score.json"

    # Если ml_score.json уже есть, не тратим время на повторный прогон Basic Pitch
    if score_file.exists():
        score_data = json.loads(score_file.read_text(encoding="utf-8"))
    else:
        score_data = audio_to_score(out_dir / "sources/original.mp3", bpm=118)
        score_file.write_text(json.dumps(score_data, ensure_ascii=False, indent=2), encoding="utf-8")

    ml_rows = extract_ml_rows(score_data)
    (out_dir / "ml_rows.json").write_text(json.dumps(ml_rows, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Найденные повторяющиеся риффы (кластеры):")
    for r in ml_rows:
        print(" ", r)