"""Independently verify the local run against the supplied score, audio and read API."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import wave

from fastapi.testclient import TestClient
import guitarpro
import numpy as np
from guitar_lab.generation.contracts import GeneratedLesson
from guitar_lab.generation.validation import validate_lesson, validate_score, validate_selection
from guitar_lab.main import app

RUN = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((RUN/name).read_text())


def file_hash(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def verify(audio, score):
    lesson = GeneratedLesson.model_validate(read('lesson.json'))
    validate_lesson(lesson)
    context = read('analysis.json')['context']
    validate_score(context['score'])
    validate_selection(lesson.selection.model_dump(),context['score'],['1','2','3'])
    manifest = read('manifest.json')
    assert manifest['status'] == 'completed' and lesson.alignment == 'unverified'
    for k,path,copy in [('audio',audio,'sources/original.mp3'),('score',score,'sources/score.gp3')]:
        assert file_hash(path) == file_hash(RUN/copy) == manifest['sources'][k]['sha256']
    original = guitarpro.parse(str(score))
    raw = read('previews.json')
    tools = read('musical-analysis.json')
    fragments = lesson.selection.fragments + lesson.workshop
    assert {f.id for f in fragments} == set(raw) == set(tools)
    assert set(raw) == {p.stem for p in (RUN/'previews').glob('*.wav')}
    expected = {(str(t.number), m.number) for t in original.tracks[:3] for m in t.measures}
    coverage = {(c.track_id,c.measure) for c in lesson.coverage}
    assert coverage == expected and len(lesson.coverage) == len(expected)
    # Verify each normalized event in all six tracks against a fresh raw GP3 decode.
    checked = 0
    for gt, nt in zip(original.tracks,context['score']['tracks'],strict=True):
        assert [x.value for x in gt.strings] == nt['tuning']
        for gm,nm in zip(gt.measures,nt['measures'],strict=True):
            assert gm.number == nm['measure'] and gm.length == nm['length_ticks']
            source_events = [(vi,b) for vi,v in enumerate(gm.voices) for b in v.beats]
            for (voice,b),e in zip(source_events,nm['events'],strict=True):
                assert (voice,b.start-gm.start,b.duration.time) == (e['voice'],e['tick'],e['duration_ticks'])
                for n,p in zip(b.notes,e['notes'],strict=True):
                    assert (n.string,n.value,n.type.name,n.velocity) == (p['string'],p['fret'],p['type'],p['velocity'])
                    assert round(b.duration.time*n.durationPercent) == p['duration_ticks']
                    checked += 1
    silent = []
    for f in fragments:
        preview=raw[f.id]
        assert preview['source_track_id']==f.track_id and preview['measure_start']==f.start_measure
        assert preview['measure_end']==f.end_measure and preview['tempo_bpm']==original.tempo
        assert not preview.get('audio_bounds')
        target=original.tracks[int(f.track_id)-1]
        measures=target.measures[f.start_measure-1:f.end_measure]
        start=measures[0].start
        rows=[(m.number,vi,b.start-start,n.string,n.value,n.type.name,
               target.strings[n.string-1].value+n.value)
              for m in measures for vi,v in enumerate(m.voices) for b in v.beats for n in b.notes]
        assert rows==[(n['measure'],n['voice'],n['start_tick'],n['string'],n['fret'],n['type'],n['midi'])
                      for n in preview['events']]
        with wave.open(str(RUN/'previews'/f'{f.id}.wav')) as wav:
            assert wav.getframerate()==22050 and wav.getsampwidth()==2 and wav.getnchannels()==1
            expected_frames=int((sum(m.length for m in measures)*(60/original.tempo/960)+.1)*22050)
            assert abs(wav.getnframes()-expected_frames)<=1
            pcm=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2')
            if not np.any(pcm):
                silent.append(f.id)
                assert all(n['type']=='tie' for n in preview['events'])
            else:
                assert any(n['type']=='normal' for n in preview['events'])
    assert not (set(silent) & {f.id for f in lesson.selection.fragments})
    with TestClient(app) as client:
        base='/api/generated'
        index=client.get(base)
        assert index.status_code==200 and any(v['id']==RUN.name for v in index.json())
        response=client.get(f'{base}/{RUN.name}')
        assert response.status_code==200
        assert response.json()['lesson']['id']==RUN.name
        sample=client.get(f'{base}/{RUN.name}/audio',headers={'Range':'bytes=0-63'})
        assert sample.status_code==206 and sample.headers['content-type']=='audio/mpeg'
        with audio.open('rb') as src:
            assert sample.content==src.read(64)
        sample=client.get(f'{base}/{RUN.name}/previews/{fragments[0].id}')
        assert sample.status_code==200 and sample.content.startswith(b'RIFF')
    return dict(status='passed',verified_source_notes=checked,full_api_payload_bytes=len(response.content),
                written_track_measures=len(coverage),previews=len(raw),tie_only_silent_previews=silent,
                audio_duration_seconds=context['audio']['duration_seconds'],
                validated=['generated contract','stage references','all normalized source notes and ticks',
                           'all emitted preview notes and coordinates','source SHA-256','WAV headers, length and signal',
                           'local full-app catalog, lesson, original audio range and preview HTTP endpoints'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('audio',type=Path)
    parser.add_argument('score',type=Path)
    args=parser.parse_args()
    result=verify(args.audio,args.score)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    from guitar_lab.generation.orchestrator import write
    m=read('manifest.json')
    m['independent_verification']=result
    write(RUN/'manifest.json',m)
