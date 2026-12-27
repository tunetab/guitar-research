import json
from pathlib import Path
from guitar_lab.analysis.score_context import parse_score
from guitar_lab.music_analysis.segmentation import attacks,slice_events
from guitar_lab.music_analysis.report import tab
ROOT=Path(__file__).resolve().parents[1]
base=ROOT/'workspace/music-analysis/gimme-shelter'
score=parse_score(ROOT/'workspace/gimme-shelter/sources/score.gp3',analysis_mode=True)
cycles=json.loads((base/'refined/cycles.json').read_text())
# Editorial decisions are provisional. The two rhythm tracks remain distinct sources.
rhythm={
1:('Аккордовый рисунок с верхними ответами','основной кандидат'),
2:('Короткая часть аккордового рисунка','вложенный мотив'),
3:('Аккордовый рисунок с другой высотной опорой','родственный вариант'),
4:('Короткий переход','проверить самостоятельно'),
5:('Продолжительный аккомпанемент','контекст нескольких идей'),
6:('Часть аккомпанемента I','вложенный мотив'),
7:('Короткий ритмический ответ I','вложенный мотив'),
8:('Часть аккомпанемента II','вложенный мотив'),
9:('Короткий ритмический ответ II','вложенный мотив'),
10:('Короткий аккордовый цикл I','кандидат'),
11:('Длинный аккордовый цикл','основной кандидат'),
12:('Двухчастный аккордовый цикл','кандидат'),
13:('Короткий аккордовый цикл II','кандидат'),
14:('Аккордовый цикл с вариантами','кандидат'),
15:('Короткий аккордовый ответ','кандидат')}
lead={1:('Мелодическая линия протяжённого участка','контекст нескольких фраз'),
2:('Короткий мелодический ответ','кандидат'),
3:('Повторяющийся мелодический оборот','кандидат с изменениями'),
4:('Повтор одной высоты','мотив'),
5:('Мелодический оборот с близким окончанием','кандидат')}
out={'status':'provisional_manual_review','source_sha256':score['score_sha256'],
     'notes':['Названия описательные. Родство и границы требуют прослушивания.',
              'Две ритм-гитары имеют 893 атаки каждая и сходство 0.9821 в сравнении всей партии. Их кандидаты связаны для показа, исходные партии сохранены.'],
     'decisions':[]}
tabs=['# Примеры из GP3','Колонки соответствуют атакам, время указано в тиках.']
for ti,t in enumerate(cycles):
    track=next(x for x in score['tracks'] if str(x['id'])==t['track_id'])
    ev=attacks(track,score['headers'])
    for c in t['cycles']:
        number=int(c['id'].split('-')[-1])
        name,decision=(lead if ti==0 else rhythm)[number]
        key=t['track_id']+':'+c['id']
        out['decisions'].append({'candidate':key,'name':name,'decision':decision,
          'related_display_key':('rhythm:'+c['id']) if ti in (1,2) else key,
          'parent':c['parent_id'],'occurrences':c['occurrences'],
          'rationale':('Плотная фактура созвучий и повтор ритма; длинный диапазон служит контекстом.' if ti else
                      'Преимущественно одиночные ноты; различия проверяются внутри мелодической линии.')})
        if ti==2 or number not in (1,3,11):
            continue
        tabs.append(f'## {t["name"]} · {c["id"]} · {name}')
        for o in c['occurrences'][:2]:
            phrase=slice_events(ev,o['start'],o['end'])
            tabs.extend([f'Тики {o["start"]}–{o["end"]}. Смещения: '+str([e['tick'] for e in phrase]),
                         chr(96)*3,tab(phrase,track['tuning']),chr(96)*3,
                         'Различия: '+str(o['comparison']['changes'])])
(base/'manual/review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
(base/'manual/tabs.md').write_text('\n\n'.join(tabs))
