"""Reproduce from repository root with backend/.venv/bin/python and both source paths."""
import argparse
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch

from curriculum import INTRO, SELECTION, TEXT
from score_adapter import offline_coverage, written_analysis, written_score
from guitar_lab.generation import orchestrator
from guitar_lab.generation.orchestrator import LessonGenerationOrchestrator, STAGES, write

RUN = Path(__file__).resolve().parents[1]
ROOT = RUN.parents[2]
MODEL = 'gpt-6.2-astra'
LIMITS = [
    'The source files are unmodified. All three guitar tracks use written GP3 measure numbers.',
    'The full MP3 has no verified mapping to the GP3. Practice excerpts use a constant 118 BPM.',
    'GP3 repeat from measure 121 and alternate endings at 128 and 129 are recorded, not unfolded. '
    'The tempo instruction at measure 129 targets 100 BPM with transition_duration 4.',
    'Reference synthesis does not reproduce performed bends or slides. A tie entering a detached '
    'excerpt has no fresh onset. A tie-only lead excerpt can therefore be silent in isolation.',
    'Coverage compares local note events, parameters, timing, dynamics, and rests on each track. '
    'A repeat does not establish that the surrounding arrangement or incoming sustain is identical.',
]


def location(event):
    return f"{1 + event['start_tick'] / 960:g}".replace('.', ',')


def describe_workshop(raw, peers):
    track, measure = raw['source_track_id'], raw['measure_start']
    by_tick = {}
    for note in raw['events']:
        by_tick.setdefault(note['start_tick'], []).append(note)
    groups = [[n for n in group if n['type'] == 'normal'] for group in by_tick.values()]
    groups = [g for g in groups if g]
    where = f"В т. {measure} ({raw['source_track_name']})"
    if not groups:
        return (f"{where} ноты продолжаются по лиге со стыка тактов. В отдельном примере начало этой ноты осталось за границей.",
                f"Возьми партию с т. {measure-1}, досчитай до т. {measure} и удерживай струну без нового удара до конца лиги.")
    notes = [n for group in groups for n in group]
    first = min(groups[0], key=lambda n:n['midi'])
    bass = f"струна {first['string']}, лад {first['fret']}"
    pitches = {n['midi'] for n in notes}
    strings = ', '.join(map(str,sorted({n['string'] for n in notes})))
    attacks = {g[0]['start_tick'] for g in groups}
    effects = {eff for n in notes for eff in n['techniques']}
    rest_start = groups[0][0]['start_tick'] > 0 and not any(
        n['start_tick'] == 0 and n['type'] == 'tie' for n in raw['events'])
    string_shapes = [tuple(sorted(n['string'] for n in g)) for g in groups]
    facts = f"{where} новых атак — {len(groups)}. "
    if track in ('2','3'):
        if any(n['fret']==0 for n in notes):
            facts += 'Среди зажатых форм появляются открытые струны.'
            action = 'Сравни первую открытую группу с ближайшей зажатой. Сохрани точки ударов, а во второй попытке сократи число звучащих струн в зажатой группе.'
        elif 'letRing' in effects:
            facts += 'У отдельной ноты есть пометка let ring — ей дают продолжать звучать.'
            action = 'Найди отмеченную струну в GP3 и послушай её отдельно. В цикле верни соседние струны и проверь, сохраняется ли протяжный голос.'
        elif len(set(string_shapes)) > 1:
            change = next(i for i,s in enumerate(string_shapes) if s != string_shapes[0])
            group = groups[change]
            changed = ' и '.join(map(str,string_shapes[change]))
            facts += f"К доле {location(group[0])} меняется группа струн."
            action = f"Сыграй нижний ориентир первого созвучия ({bass}). Добавь верхние звуки и переключись на группу {changed} в отмеченной точке. Попробуй убрать один верхний звук."
        else:
            facts += f"Повторяется группа струн {strings}."
            action = f"Возьми нижний ориентир ({bass}), дострой форму по слуху. Во втором проходе оставь один удар звучать дольше и сравни, как он ложится на бас."
    elif 'bend' in effects:
        marked = next(n for n in notes if 'bend' in n['techniques'])
        facts += f"На доле {location(marked)} записана подтяжка."
        action = f"Сыграй исходный звук на струне {marked['string']}, ладу {marked['fret']}. Проверь его отдельно с подтяжкой по GP3. В своём ответе сохрани время входа и измени одно окончание."
    elif 'hammer' in effects:
        marked = next(n for n in notes if 'hammer' in n['techniques'])
        facts += f"Возле доли {location(marked)} есть пометка легато."
        action = f"Найди связанную группу около струны {marked['string']}, лада {marked['fret']}. Сравни раздельные удары и связное движение. Удержи пульс при смене способа звукоизвлечения."
    elif rest_start:
        facts += f"Первый вход приходится на долю {location(first)}."
        action = f"Пропой начало после тишины, найди его на гитаре ({bass}). В своей версии смени высоту первого звука, оставив его момент входа прежним."
    elif len(pitches) == 1:
        facts += 'Все новые атаки здесь приходятся на одну высоту.'
        action = f"Удерживай этот ориентир ({bass}) и проговори счёт. В своём проходе сравни более короткое и более протяжное окончание."
    elif any(len(g)>1 for g in groups):
        duo = next(g for g in groups if len(g)>1)
        facts += f"На доле {location(duo[0])} несколько нот звучат вместе."
        action = f"Подбери сначала нижний голос созвучия на доле {location(duo[0])}, затем пропой самый верхний и соедини их. Сыграй второй раз с одним нижним голосом."
    else:
        lo, hi = min(n['fret'] for n in notes), max(n['fret'] for n in notes)
        facts += f"Мелодия помещается между ладами {lo} и {hi}."
        action = f"Пропой направление линии, начиная с ориентира ({bass}). Подбери последний звук отдельно и соедини границы собственной короткой репликой."
    if peers:
        facts += f" На карте тот же такт этой партии встречается ещё в т. {peers[0]}."
    return facts, action


class OfflineAuthor:
    model = MODEL

    def __init__(self):
        self.by_prompt = {orchestrator.compose_prompt(ROOT/'prompts/generation', stage,
            (ROOT/'prompts/generation/pedagogy.md').read_text()): stage for stage in STAGES}

    def respond(self, prompt, context, schema):
        stage = self.by_prompt[prompt]
        metric = dict(model=MODEL, execution='offline_codex_subagent_authorship',
                      input_tokens=None, output_tokens=None, cost=None, external_api_calls=0)
        if stage == 'selection':
            return SELECTION, metric
        activities = []
        refs = {f['id']:f for f in context['fragments']}
        for f in SELECTION['fragments']:
            explanation, action, *rest = TEXT[f['id']][stage]
            activities.append(dict(fragment_id=f['id'],explanation=explanation,action=action,
                                   hints=rest[0] if rest else []))
        if stage == 'improvisation':
            for f in context['workshop']:
                peers = [r['measure'] for r in context['coverage']
                         if r['fragment_id']==f['id'] and r['kind']=='repeat']
                explanation, action = describe_workshop(refs[f['id']], peers)
                activities.append(dict(fragment_id=f['id'],explanation=explanation,
                                       action=action,hints=[]))
        return dict(introduction=INTRO[stage],activities=activities), metric


def main(audio, score):
    engine = LessonGenerationOrchestrator(OfflineAuthor(), ROOT/'prompts/generation',
        score_parser=written_score, music_analyzer=written_analysis)
    with patch.object(orchestrator, 'build_coverage', offline_coverage):
        lesson = engine.run(audio, score, dict(artist='The Rolling Stones', title='Gimme Shelter'),
                            RUN, ['1','2','3'], rerun='selection')
    path = RUN/'manifest.json'
    manifest = json.loads(path.read_text())
    manifest['authoring'] = dict(model=MODEL, requested_model='Astra 6.2', reasoning_effort='high',
        provenance='Codex spawn_agent model override confirmed by parent agent; no external Astra API call.',
        pedagogical_selection='Seven agent-authored examples and four teaching stages. '
            'Additional workshop actions use agent-authored rules applied to measured score events.',
        external_api_calls=0, input_tokens=None, output_tokens=None,
        token_usage_status='unknown; no per-run usage supplied by the delegation tool',
        instructions='Run authoring/generate.py with the original MP3 and GP3 paths using the project research environment.',
        score_adapter='Local written-coordinate parsing and offline full-score coverage. Working tree code is unchanged by this run.')
    manifest['warnings'].extend(LIMITS)
    manifest['coverage_summary'] = dict(written_measures=130, guitar_tracks=['1','2','3'],
        selected_fragments=len(lesson.selection.fragments), workshop_fragments=len(lesson.workshop),
        map_counts=dict(Counter(row.kind for row in lesson.coverage)))
    write(path,manifest)
    print(manifest['coverage_summary'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('audio', type=Path)
    parser.add_argument('score', type=Path)
    args = parser.parse_args()
    main(args.audio, args.score)
