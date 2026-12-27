import guitarpro,numpy as np,soundfile as sf,json,hashlib
from scipy import signal
from pathlib import Path
root=Path('workspace/living-loving-maid'); s=guitarpro.parse(str(root/'sources/guitar.gp3'))
# Each repeat opens and closes on the same measure in this supplied score.
seq=[];tick=0
for h in s.measureHeaders:
 for rep in range(max(h.repeatClose,0)+1):
  seq.append(dict(measure=h.number,occurrence=rep+1,start_tick=tick,duration_ticks=h.length)); tick+=h.length
srgrid=50; duration=tick/960*60/s.tempo
ons=[]
for m in seq:
 for v in s.tracks[3].measures[m['measure']-1].voices:
  for b in v.beats:
   if b.notes: ons.append((m['start_tick']+b.startInMeasure)/960*60/s.tempo)
results=[]
for filename in ['original.mp3','drum-backing.mp3']:
 p=root/'sources'/filename;a,sr=sf.read(p,dtype='float32',always_2d=True); x=signal.resample_poly(a.mean(axis=1),1,int(sr/2000)); fs=sr/int(sr/2000)
 _,ts,z=signal.stft(x,fs=fs,nperseg=256,noverlap=216,boundary=None); flux=np.maximum(np.diff(abs(z),axis=1),0).sum(axis=0); t=ts[1:]
 grid=np.arange(0,len(a)/sr,1/srgrid); env=np.interp(grid,t,flux); env=(env-env.mean())/(env.std()+1e-8)
 candidates=[]
 for scale in np.arange(.94,1.041,.001):
  template=np.zeros(len(grid)+500)
  inds=np.rint(np.array(ons)*scale*srgrid).astype(int); inds=inds[inds<len(template)];np.add.at(template,inds,1)
  template=signal.convolve(template,signal.windows.gaussian(7,1),mode='same');template=(template-template.mean())/(template.std()+1e-8)
  for offset in np.arange(-2,3.001,.02):
   idx=np.arange(len(grid))-round(offset*srgrid); valid=(idx>=0)&(idx<len(template)); val=float(np.mean(env[valid]*template[idx[valid]]))
   candidates.append((val,float(scale),float(offset)))
 best=sorted(candidates,reverse=True)[:5]; val,scale,offset=best[0]
 results.append({'source':filename,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'duration_seconds':len(a)/sr,'method':'Global linear score drum-onset / audio spectral-flux correlation; 50Hz grid; scale .940–1.040, offset -2 to +3sec. No manual auditory validation.','status':'algorithmic_estimate_unverified','score_seconds_scale':scale,'audio_offset_seconds':offset,'correlation':val,'top_candidates':best,'mapping':[dict(measure=m['measure'],occurrence=m['occurrence'],start_seconds=round(offset+m['start_tick']/960*60/s.tempo*scale,3),end_seconds=round(offset+(m['start_tick']+m['duration_ticks'])/960*60/s.tempo*scale,3)) for m in seq]})
print(json.dumps(results,indent=2)); (root/'analysis/synchronization-candidates.json').write_text(json.dumps({'schema_version':'research-sync-1','provenance':'algorithmic_estimate','repeat_interpretation':'Each explicit repeat start and end occurs on one written measure; repeatClose is additional plays. No alternate endings.','score_unfolded_duration_seconds':duration,'limitations':['Global tempo model cannot track drift. Correlation is a fit score, not calibrated confidence.','Source filenames do not establish original recording or arrangement identity.','Percussive matching does not establish pitched-content agreement or section labels.'],'sources':results},indent=2))
