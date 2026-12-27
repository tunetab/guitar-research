import {useEffect, useRef, useState} from 'react';
import type {SharedFragment, LessonNote} from './lesson';
import type {ScoreEvent, ScoreFragment} from './fragmentTypes';
import {soundScoreNotes} from './scoreSound';
import './note-ribbon.css';

/** Score timing is relative to the first selected event, in quarter-note beats. */
export type RibbonFragment = SharedFragment & Partial<Pick<ScoreFragment,'events'|'bpm'|'ticksPerQuarter'>> & {accompanimentEvents?:ScoreEvent[]; durationTicks?:number};
export type RibbonNote = LessonNote & {dead?:boolean; durationTicks?:number; techniques?:string[]};
export interface RibbonEvent {notes:RibbonNote[]; beat:number; duration:number}
export function ribbonTimeline(fragment:RibbonFragment): RibbonEvent[] {
 if(fragment.events?.length && fragment.ticksPerQuarter && fragment.ticksPerQuarter>0) {
  const origin=fragment.events[0].tick, unit=fragment.ticksPerQuarter;
  return fragment.events.map(e=>({notes:e.notes,beat:(e.tick-origin)/unit,duration:e.duration/unit}));
 }
 if(!fragment.notes.length)return [];
 if(fragment.id==='score-m1-a-octave')return [{notes:fragment.notes,beat:0,duration:1}];
 return fragment.notes.map((note,i)=>({notes:[note],beat:i,duration:1}));
}
export function ribbonEvents(fragment:RibbonFragment):LessonNote[][] {
 return ribbonTimeline(fragment).map(e=>e.notes);
}

/** Include the full selected span even when the last event ends before it. */
export function ribbonLength(fragment:RibbonFragment, timeline=ribbonTimeline(fragment)):number {
 const unit=fragment.ticksPerQuarter;
 const span=unit && unit>0 && fragment.durationTicks!==undefined ? fragment.durationTicks/unit : 0;
 return Math.max(span,...timeline.map(e=>e.beat+Math.max(e.duration,.1,...e.notes.map(n=>unit && n.durationTicks ? n.durationTicks/unit : 0))),.25);
}


export function NoteRibbon({fragment,mode='learning'}:{fragment:RibbonFragment;mode?:'learning'|'performance'}) {
 const timeline=ribbonTimeline(fragment);
 const events=timeline.map(e=>e.notes);
 const origin=fragment.events?.[0]?.tick;
 const unit=fragment.ticksPerQuarter;
 const accompaniment=mode==='performance' && origin!==undefined && unit && unit>0
  ? (fragment.accompanimentEvents??[]).map(e=>({notes:e.notes,beat:(e.tick-origin)/unit,duration:e.duration/unit})).filter(e=>e.beat>=0)
  : [];
 const length=ribbonLength(fragment,timeline);
 const scheduleEvents=[
  ...timeline.map((e,i)=>({...e,target:i as number|null})),
  ...accompaniment.filter(e=>e.beat<length).map(e=>({...e,target:null as number|null})),
 ].sort((a,b)=>a.beat-b.beat);

 const [tempo,setTempo]=useState(60),[loop,setLoop]=useState(false);
 const [index,setIndex]=useState(0),[playing,setPlaying]=useState(false),[error,setError]=useState('');
 const context=useRef<AudioContext|null>(null);
 const timers=useRef(new Set<number>());
 const track=useRef<HTMLDivElement>(null);
 const interval=useRef<number|undefined>(undefined);
 const cursor=useRef(0);
 const lastIndex=useRef(0);
 const generation=useRef(0);
 function clean() {
  generation.current++;
  window.clearInterval(interval.current);interval.current=undefined;
  timers.current.forEach(t=>window.clearTimeout(t));timers.current.clear();
  if(context.current){void context.current.close();context.current=null;}
 }
 function later(action:()=>void,delay:number){
  const timer=window.setTimeout(()=>{timers.current.delete(timer);action();},delay);
  timers.current.add(timer);
 }
 function stop(){clean();setPlaying(false);}
 useEffect(()=>{
  setIndex(0);lastIndex.current=0;setPlaying(false);setError('');setTempo(fragment.bpm??60);
  return ()=>clean();
 },[fragment.id]);
 useEffect(()=>{
  if(!playing||!track.current)return;
  const container=track.current, item=container.children[index] as HTMLElement|undefined;
  if(item)container.scrollTo({left:Math.max(0,item.offsetLeft-container.offsetLeft-container.clientWidth/2+item.clientWidth/2),behavior:'smooth'});
 },[index,playing]);
 async function start(step?:number) {
  clean();setError('');
  const token=generation.current;
  try {
   const c=new AudioContext();context.current=c;await c.resume();
   if(generation.current!==token)return;
   const beat=60/tempo;
   cursor.current=step??lastIndex.current;
   const total=events.length;
   if(!total){stop();return;}
   if(step!==undefined) {
    const at=c.currentTime+.04, event=timeline[step];
    if(mode==='learning')soundScoreNotes(c,events[step],at,Math.max(.05,event.duration*beat*.72),unit ? beat/unit : 0);
    for(const a of accompaniment.filter(a=>a.beat>=event.beat && a.beat<event.beat+event.duration)) {
     soundScoreNotes(c,a.notes,at+(a.beat-event.beat)*beat,Math.max(.04,a.duration*beat*.72),unit ? beat/unit : 0);
    }
    setIndex(step);lastIndex.current=step;
    const stepSpan=Math.max(.05,event.duration,...event.notes.map(n=>unit && n.durationTicks ? n.durationTicks/unit : 0));
    later(()=>stop(),(stepSpan*beat+.06)*1000);
    return;
   }
   setPlaying(true);
   const startBeat=timeline[cursor.current].beat;
   const playback=scheduleEvents;
   cursor.current=playback.findIndex(e=>e.target===cursor.current);
   let cycleStart=c.currentTime+.04-startBeat*beat;
   const schedule=()=>{
    while(cycleStart+playback[cursor.current].beat*beat<c.currentTime+.12) {
     const event=playback[cursor.current], at=cycleStart+event.beat*beat;
     if(mode==='learning' || event.target===null)
      soundScoreNotes(c,event.notes,Math.max(at,c.currentTime+.005),Math.max(.04,event.duration*beat*.72),unit ? beat/unit : 0);
     const i=event.target;
     if(i!==null)later(()=>{setIndex(i);lastIndex.current=i;},Math.max(0,(at-c.currentTime)*1000));
     cursor.current++;
     if(cursor.current===playback.length) {
      if(loop){cursor.current=0;cycleStart+=length*beat;}
      else {
       window.clearInterval(interval.current);
       later(()=>{stop();setIndex(0);lastIndex.current=0;},Math.max(0,(cycleStart+length*beat-c.currentTime)*1000));
       break;
      }
     }
    }
   };
   interval.current=window.setInterval(schedule,25);schedule();
  } catch {stop();setError('Звук недоступен в этом браузере.');}
 }
 function stepTo(i:number){stop();setIndex(i);lastIndex.current=i;void start(i);}
 return <section className={'note-ribbon '+mode} aria-label="Учебная нотная лента">
  <div className="ribbon-heading"><div><span className="micro">УЧЕБНАЯ ЛЕНТА</span><h3>{mode==='learning'?'Разбери ноты по шагам':'Играй по ленте'}</h3></div>
   <span className="ribbon-count">{events.length} {events.length===1?'событие':'события'}</span></div>
  <div ref={track} className="ribbon-track" aria-label="Порядок учебных событий">
   {events.map((notes,i)=><button key={i} className={'ribbon-event '+(index===i?'current':'')} aria-current={index===i?'step':undefined} onClick={()=>stepTo(i)}>
    <small>{i+1} · доля {Number((timeline[i].beat+1).toFixed(2))}</small>
    <small>Длительность {Number(timeline[i].duration.toFixed(2))} дол.</small>
    <span className="ribbon-tab" aria-label="Струны с первой по шестую">
     {Array.from({length:6},(_,s)=>{const n=notes.find(n=>n.string===s+1);return <span key={s}><i>{s+1}</i><b>{n?(n.dead?'×':n.fret):'–'}</b></span>;})}
    </span>
    {!notes.length&&<strong>Пауза</strong>}{notes.map((n,j)=><span key={j} className="ribbon-note"><strong>{n.dead ? 'Глухой удар' : n.note}</strong><em>струна {n.string}{!n.dead && ` · лад ${n.fret}`}</em>
      {!!n.techniques?.length&&<small>{n.techniques.join(' · ')}</small>}</span>)}
   </button>)}
  </div>
  <div className="ribbon-controls">
   <button className="small-action" onClick={()=>playing?stop():void start()}>{playing?'■ Стоп':'▶ Играть'}</button>
   <button aria-label="Предыдущее событие" disabled={index===0} onClick={()=>stepTo(index-1)}>←</button>
   <button aria-label="Следующее событие" disabled={index>=events.length-1} onClick={()=>stepTo(index+1)}>→</button>
   <label>Темп {tempo} BPM <input type="range" min="40" max="140" value={tempo} disabled={playing} onChange={e=>setTempo(Number(e.target.value))}/></label>
   <label><input type="checkbox" checked={loop} disabled={playing} onChange={e=>setLoop(e.target.checked)}/> Цикл</label>
  </div>
  <small>{fragment.events?.length?'Пульс по выбранным событиям партитуры. Приёмы и тембр синтезатор не передаёт.':'Ровный учебный пульс. Длительности и выразительные приёмы записи здесь не воспроизводятся.'}</small>
  {mode==='performance'&&<small className="ribbon-accompaniment">{accompaniment.length?'Синтез остальных гитарных и басовой партий GP3. Ударные выключены. Твоя партия звучит на твоём инструменте.':'Звуковысотное сопровождение для этого фрагмента отсутствует.'}</small>}
  {error&&<p role="status">{error}</p>}
 </section>;
}
