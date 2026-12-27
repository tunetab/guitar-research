"""Map aggregate research evidence to the approved context contract."""
import argparse, json
from pathlib import Path

def build(r):
    s=r['score']; a=r['audio']; sources=[dict(v,id=v['kind']) for v in r['sources']]
    meter=[]; last=None
    for h in s['headers']:
        m=(h['numerator'],h['denominator'])
        if m!=last: meter.append({k:h[k] for k in ('measure','numerator','denominator')}); last=m
    return {'schema_version':'1.0','track_id':'living-loving-maid','sources':sources,
      'facts':{'score':{'title':s['title'],'artist':s['artist'],'format':s['format'],'tempo_bpm':s['tempo_bpm'],'meter':meter,'measure_count':s['measure_count'],'tracks':[{k:v for k,v in t.items() if k!='top_pitch_class_sets'} for t in s['tracks']],'repeat_headers':[{k:v for k,v in h.items() if k in ('measure','repeat_open','repeat_close','repeat_alternative')} for h in s['headers'] if h['repeat_open'] or h['repeat_close']>=0],'markers':[]},'audio':{k:a[k] for k in ('duration_seconds','sample_rate','channels')}},
      'analysis':{'audio':{k:v for k,v in a.items() if k not in ('duration_seconds','sample_rate','channels')},'score':{'pitch_class_counts':s['pitch_class_counts'],'nominal_duration_seconds':s['written_duration_seconds_at_initial_tempo']}},
      'interpretations':[{'claim':'A-centered material with both major and minor third colors; a single exclusive scale is not established.','evidence':['/analysis/score/pitch_class_counts','/analysis/audio/chroma'],'confidence':'medium'}],
      'assumptions':[], 'fragments':[],
      'limitations':['No verified beat grid, section segmentation, or audio-score synchronization.','GP3 has unusual written meter encoding; written measures are not recording bars.','Repeat headers are preserved raw; performed expansion is not verified.','Key profile correlations are algorithm scores, not confidence probabilities.','No complete note transcription is exported to the tutor.']}

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--evidence',type=Path,required=True); p.add_argument('--output',type=Path,required=True); a=p.parse_args(); a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(build(json.loads(a.evidence.read_text())),indent=2)); print(a.output)
