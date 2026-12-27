import {useEffect, useRef, useState} from 'react';
import {useLoad, LoadState} from './components';
import type {LessonBlock} from './types';
import {validListeningRange} from './format';

type Note = {string:number; fret:number; note?:string; midi?:number; measure?:number; beat_index?:number; techniques?:string[]};
type Ref = {trackId?:string; instrumentTrackId?:string; startMeasure?:number; endMeasure?:number; audioStartSeconds?:number|null; audioEndSeconds?:number|null};
type Fragment = {notes:Note[]; truncated:boolean};
export function Fretboard({notes}: {notes:Note[]}) {
  const max = Math.min(24, Math.max(5,...notes.map(n=>n.fret)));
  return <div className="diagram-scroll"><svg className="fretboard" viewBox={`0 0 ${max*40+64} 172`} role="img" aria-label="Guitar fretboard showing selected notes">
    {Array.from({length:max+1},(_,i)=><g key={i}><line x1={42+i*40} y1="20" x2={42+i*40} y2="145" stroke="#71817b" strokeWidth={i===0?4:1}/>{i>0&&<text x={22+i*40} y="163" textAnchor="middle">{i}</text>}</g>)}
    {['E','B','G','D','A','E'].map((s,i)=><g key={i}><text x="12" y={26+i*24}>{s}</text><line x1="25" x2={42+max*40} y1={22+i*24} y2={22+i*24} stroke="#9caaa2" strokeWidth={1+i*.25}/></g>)}
    {notes.filter(n=>n.string>=1&&n.string<=6&&n.fret>=0&&n.fret<=max).map((n,i)=><g key={i}><circle cx={n.fret===0?33:22+n.fret*40} cy={22+(n.string-1)*24} r="9" fill="#b5ed83"/><text x={n.fret===0?33:22+n.fret*40} y={26+(n.string-1)*24} textAnchor="middle" fill="#172019">{n.note?.replace(/\d/g,'') || n.fret}</text></g>)}
  </svg></div>;
}
export function ChordDiagram({frets}: {frets:number[]}) {
 return <div className="diagram-scroll"><svg viewBox="0 0 165 175" width="165" role="img" aria-label="Chord fingering diagram">
   {Array.from({length:6},(_,i)=><line key={i} x1={22+i*24} x2={22+i*24} y1="30" y2="150" stroke="#87948d"/>)}
   {Array.from({length:6},(_,i)=><line key={i} x1="22" x2="142" y1={30+i*24} y2={30+i*24} stroke="#87948d" strokeWidth={i===0?4:1}/>)}
   {frets.slice(0,6).map((f,i)=>f<=0?<text key={i} x={22+i*24} y="20" textAnchor="middle">{f<0?'×':'○'}</text>:<circle key={i} cx={22+i*24} cy={18+f*24} r="8" fill="#b5ed83"/>)}
 </svg></div>;
}
export function SourceFragment({reference, tab}: {reference:Ref; tab?:string}) {
 const {instrumentTrackId:id,startMeasure:start,endMeasure:end}=reference;
 const [enabled,setEnabled]=useState(false);
 const [selected,setSelected]=useState<number|null>(null);
 const state=useLoad(async signal=>{
   if(!enabled || !id || !start || !end) return null;
   const res=await fetch(`/api/research/fragments/${encodeURIComponent(id)}/${start}/${end}`,{signal});
   if(!res.ok) throw new Error('Fragment unavailable');
   return await res.json() as Fragment;
 },[enabled,id,start,end].join(':'));
 return <div>{tab&&<pre className="tab-view">{tab}</pre>}
   {id&&start&&end&&<AudioPlayer reference={reference}/>}
   {id&&start&&end&&<button className="subtle" onClick={()=>setEnabled(!enabled)}>{enabled?'Hide source events':'Inspect source events'}</button>}
   {enabled&&<><LoadState {...state}/>{state.data&&<><Fretboard notes={selected===null?state.data.notes:state.data.notes.filter((_,i)=>i===selected)}/><div className="table-scroll"><table><thead><tr><th>Select</th><th>Measure</th><th>String</th><th>Fret</th><th>Tick</th><th>Technique</th></tr></thead><tbody>{state.data.notes.map((n,i)=><tr key={i}><td><button className="subtle" aria-pressed={selected===i} onClick={()=>setSelected(selected===i?null:i)}>{selected===i?"Selected":"Show"}</button></td><td>{n.measure}</td><td>{n.string}</td><td>{n.fret}</td><td>{(n as Note & {start_tick?:number}).start_tick}</td><td>{n.techniques?.join(', ')}</td></tr>)}</tbody></table></div>{state.data.truncated&&<small>Source selection truncated at 24 events.</small>}</>}</>}
 </div>;
}
export function AudioPlayer({reference}: {reference?:Ref}) {
 const player=useRef<HTMLAudioElement>(null);
 const [start,setStart]=useState(''); const [end,setEnd]=useState('');
 const [error,setError]=useState('');
 const [duration,setDuration]=useState(0);
 const key=reference?.instrumentTrackId && reference.startMeasure && reference.endMeasure
   ? `guitar-lab:manual:${reference.trackId??'local'}:${reference.instrumentTrackId}:${reference.startMeasure}-${reference.endMeasure}` : null;
 useEffect(()=>{
   setStart(reference?.audioStartSeconds?.toString()??'');setEnd(reference?.audioEndSeconds?.toString()??'');
   if(key) {
     try {
       const saved=localStorage.getItem(key);
       if(saved) {
         const parsed=JSON.parse(saved) as {start?:unknown;end?:unknown};
         if(typeof parsed.start==='string' && typeof parsed.end==='string') {
           setStart(parsed.start);setEnd(parsed.end);
         }
       }
     } catch {setError('Saved local range could not be read.');}
   }
 },[key,reference]);
 function saveRange() {
   if(!validListeningRange(start,end,duration)){setError('Enter valid start and end times within the loaded recording.');return;}
   if(!key) return;
   try {localStorage.setItem(key,JSON.stringify({start,end}));setError('');}
   catch {setError('Browser storage is unavailable. The range was not saved.');}
 }
 function playRange(){
  const a=Number(start),b=Number(end),p=player.current;
  if(!p||!validListeningRange(start,end,p.duration)){setError('Enter valid start and end times within the loaded recording.');return;}
  setError('');p.currentTime=a;p.dataset.stop=String(b);void p.play().catch(()=>setError('Playback could not start.'));
 }
 return <div className="audio-player"><audio ref={player} controls preload="metadata" src="/api/research/audio" onLoadedMetadata={()=>setDuration(player.current?.duration??0)} onTimeUpdate={()=>{const p=player.current;if(p?.dataset.stop&&p.currentTime>=Number(p.dataset.stop)){p.pause();delete p.dataset.stop;}}}/>
 <details><summary>Set a manual listening range</summary><div className="range-fields"><label>Start (s)<input type="number" min="0" step=".1" value={start} onChange={e=>setStart(e.target.value)}/></label><label>End (s)<input type="number" min="0" step=".1" value={end} onChange={e=>setEnd(e.target.value)}/></label><button className="button" onClick={playRange}>Play range</button>{key&&<button className="button" onClick={saveRange}>Save local range</button>}</div><small>Manual, unverified listening bounds{key?" for this score fragment":""}.</small>{error&&<p role="alert">{error}</p>}</details></div>;
}
export function Waveform({values,duration}: {values:number[];duration:number}) {
 return <div className="waveform" role="img" aria-label={`Peak envelope over ${duration} seconds`}>{values.map((v,i)=><i key={i} style={{height:`${Math.max(2,Math.min(100,v*130))}%`}}/>)}</div>;
}
export function BlockVisual({block}: {block:LessonBlock}) {
 const ref=block.reference as Ref|undefined;
 if(block.type==='AUDIO_FRAGMENT') return typeof window !== "undefined" && window.location.pathname.endsWith("/research") ? <AudioPlayer reference={ref}/> : <p className="muted">Demo audio is unavailable.</p>;
 if(block.type==='TAB_FRAGMENT') return ref?<SourceFragment reference={ref} tab={block.tab as string|undefined}/>:<pre>{String(block.tab??'')}</pre>;
 if(block.type==='FRETBOARD') return <Fretboard notes={(block.notes??[]) as Note[]}/>;
 if(block.type==='CHORD_DIAGRAM'&&Array.isArray(block.frets)) return <ChordDiagram frets={block.frets as number[]}/>;
 return null;
}
