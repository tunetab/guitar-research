import {useState, type FormEvent} from 'react';
import type {Track} from './types';

export function TrackForm() {
  const [title,setTitle]=useState('');
  const [artist,setArtist]=useState('');
  const [audio,setAudio]=useState<File|null>(null);
  const [score,setScore]=useState<File|null>(null);
  const [model,setModel]=useState('offline');
  const [limit,setLimit]=useState(3);
  const [track,setTrack]=useState<Track|null>(null);
  const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState('');
  async function submit(event:FormEvent) {
    event.preventDefault();
    setBusy(true);setMessage('');
    try {
      let current=track;
      if(!current) {
        const response=await fetch('/api/tracks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title,artist})});
        if(!response.ok) throw new Error('Could not create track.');
        current=await response.json() as Track;setTrack(current);
      }
      for(const [type,file] of [['AUDIO',audio],['GUITAR_PRO',score]] as const) {
        if(!file || current.sources.some(s=>s.type===type)) continue;
        const body=new FormData();body.append('type',type);body.append('file',file);
        const response=await fetch(`/api/tracks/${current.id}/sources`,{method:'POST',body});
        if(!response.ok) throw new Error(`Could not upload ${file.name}. Retry to continue this track.`);
        current=await response.json() as Track;setTrack(current);
      }
      setMessage('Track and selected sources saved locally.');
    } catch(error) {setMessage(error instanceof Error?error.message:'Upload failed.');}
    finally {setBusy(false);}
  }
  return <section className="panel setup-form"><div className="eyebrow">LOCAL SOURCES</div><h2>Set up a track</h2>
    <form onSubmit={submit}>
      <div className="form-grid">
        <label>Title<input required maxLength={200} disabled={!!track} value={title} onChange={e=>setTitle(e.target.value)}/></label>
        <label>Artist<input required maxLength={200} disabled={!!track} value={artist} onChange={e=>setArtist(e.target.value)}/></label>
        <label>Audio file<input type="file" accept="audio/*,.mp3,.wav" disabled={!!track} onChange={e=>setAudio(e.target.files?.[0]??null)}/></label>
        <label>Guitar Pro file<input type="file" accept=".gp3,.gp4,.gp5,.gpx" disabled={!!track} onChange={e=>setScore(e.target.files?.[0]??null)}/></label>
        <label>Agent model<select value={model} onChange={e=>setModel(e.target.value)}><option value="offline">Offline local</option></select></label>
        <label>Phrase limit<input type="number" min="1" max="3" value={limit} onChange={e=>setLimit(Number(e.target.value))}/></label>
      </div>
      <div className="actions"><button className="button primary" disabled={busy || !!(track && message.includes('saved locally'))}>{busy?'Saving…':'Save local track'}</button>
      <button className="button" type="button" disabled>Analyze Track</button>
      {track&&<button type="button" className="subtle" onClick={()=>{setTrack(null);setTitle('');setArtist('');setAudio(null);setScore(null);setMessage('');}}>New track</button>}</div>
      <p className="muted">Analysis execution is unavailable for new uploads. Model and phrase settings are previews until an analysis endpoint is available.</p>
      {message&&<p role="status">{message}</p>}
      {track&&<div className="source-list">{track.sources.map(s=><span className="tag" key={s.id}>{s.filename}</span>)}</div>}
    </form>
  </section>;
}
