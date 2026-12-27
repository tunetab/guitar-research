import {useEffect, useMemo, useRef, useState} from 'react';
import type {ScoreEvent, ScoreFragment} from './fragmentTypes';
import {prepareScoreNotes,soundScoreNotes} from './scoreSound';
import {clearPlayback,setPlayback} from './playback';
import {buildGuitarTimeline, guitarAudioEvents, hasGuitarBacking, locateGuitarPosition, practiceAudioEvents, type GuitarMode} from './guitarTimeline';

function click(context:AudioContext,at:number,accent:boolean) {
 const osc=context.createOscillator(), gain=context.createGain();
 osc.frequency.value=accent?1300:900;
 gain.gain.setValueAtTime(.055,at);
 gain.gain.exponentialRampToValueAtTime(.0001,at+.035);
 osc.connect(gain);gain.connect(context.destination);
 osc.onended=()=>{osc.disconnect();gain.disconnect();};
 osc.start(at);osc.stop(at+.04);
}
interface Anchor {clock:number; tick:number; rate:number}
export function useGuitarTransport(fragment:ScoreFragment,mode:GuitarMode,second?:ScoreFragment,practiceMix=false,skipCountIn=false) {
 const timeline=useMemo(()=>buildGuitarTimeline(fragment,mode,second),[fragment,mode,second]);
 const sounds=useMemo(()=>guitarAudioEvents(fragment,mode,timeline,second),[fragment,mode,timeline,second]);
 const [tick,setTick]=useState(0),[playing,setPlaying]=useState(false);
 const [tempo,setTempoState]=useState(fragment.bpm);
 const [loop,setLoop]=useState(mode==='improv'),[metronome,setMetronome]=useState(false);
 const [countIn,setCountIn]=useState(!skipCountIn),[error,setError]=useState(''),[countRemaining,setCountRemaining]=useState(0);
 const [guitarOn,setGuitarState]=useState(true),[backingOn,setBackingState]=useState(false);
 const mix=useRef({guitar:true,backing:false});
 const hasBacking=hasGuitarBacking(fragment);
 const audio=useRef<AudioContext|null>(null), anchor=useRef<Anchor|null>(null);
 const tickRef=useRef(0), frame=useRef(0), timer=useRef<number|undefined>(undefined), generation=useRef(0);
 const actions=useRef<{toggle:()=>void;seek:(seconds:number)=>void}>({toggle:()=>{},seek:()=>{}});
 const options=useRef({loop,metronome,countIn});
 options.current={loop,metronome,countIn};
 function clean() {
  generation.current++;
  window.cancelAnimationFrame(frame.current);
  window.clearInterval(timer.current);
  anchor.current=null;
  setCountRemaining(0);
  if(audio.current){void audio.current.close();audio.current=null;}
 }
 function put(value:number) {tickRef.current=value;setTick(value);}
 function current() {
  const a=anchor.current, c=audio.current;
  return a&&c ? a.tick+Math.max(0,c.currentTime-a.clock)*a.rate : tickRef.current;
 }
 function displayed(absolute:number) {
  if(absolute<0)return 0;
  return Math.max(0,options.current.loop || mode==='improv' ? ((absolute%timeline.length)+timeline.length)%timeline.length : Math.min(timeline.length-1,absolute));
 }
 function pause() {
  const t=current();clean();setPlaying(false);put(displayed(t));
 }
 function stop() {clean();clearPlayback(audio);setPlaying(false);put(0);}
 async function launch(at:number,bpm:number,withCount:boolean) {
  clean();setError('');
  const token=generation.current;
  try {
   const c=new AudioContext();audio.current=c;await c.resume();
   if(generation.current!==token)return;
   const scheduledSounds=practiceMix&&mode==='learning'
    ? practiceAudioEvents(fragment,timeline,mix.current.guitar,mix.current.backing) : sounds;
   prepareScoreNotes(c,scheduledSounds.flatMap(e=>e.event.notes));
   const rate=fragment.ticksPerQuarter*bpm/60;
   setPlayback({owner:audio,title:second&&mode==='improv'?`${fragment.title} / ${second.title}`:fragment.title,
    kind:mode==='improv'?'Импровизация · синтез GP3':'Гитарная фраза · синтез GP3',
    read:()=>({playing:!!anchor.current,position:displayed(current())/rate,duration:timeline.length/rate}),
    toggle:()=>actions.current.toggle(),seek:seconds=>actions.current.seek(seconds)});
   const initial=withCount ? at-4*fragment.ticksPerQuarter : at;
   const start=c.currentTime+.05;
   anchor.current={clock:start,tick:initial,rate};
   let scheduled=initial-.0001;
   // Re-enter sustained notes when resuming or seeking into a sounding event.
   if(at>0)for(const e of scheduledSounds) {
    if(e.tick>=at)continue;
    const sourceElapsed=(at-e.tick)*e.ticksPerQuarter/fragment.ticksPerQuarter;
    const notes=e.event.notes.filter(n=>!n.dead&&!n.percussion&&(n.durationTicks??e.event.duration)>sourceElapsed)
     .map(n=>({...n,durationTicks:(n.durationTicks??e.event.duration)-sourceElapsed}));
    if(notes.length)soundScoreNotes(c,notes,start,0,60/bpm/e.ticksPerQuarter);
   }
   setPlaying(true);
   const schedule=()=>{
    const now=initial+Math.max(0,c.currentTime-start)*rate;
    const until=initial+Math.max(0,c.currentTime+.15-start)*rate;
    const lo=scheduled;
    const looping=options.current.loop||mode==='improv';
    const firstCycle=Math.max(0,Math.floor(Math.max(0,lo)/timeline.length));
    const lastCycle=looping?Math.max(0,Math.floor(until/timeline.length)):0;
    const time=(t:number)=>Math.max(c.currentTime+.002,start+(t-initial)/rate);
    for(let cycle=firstCycle;cycle<=lastCycle;cycle++) {
     const base=cycle*timeline.length;
     for(const e of scheduledSounds) {
      const t=base+e.tick;
      if(t>lo&&t<=until) soundScoreNotes(c,e.event.notes,time(t),e.event.duration/e.ticksPerQuarter*60/bpm,60/bpm/e.ticksPerQuarter);
     }
    }
    if(options.current.metronome || withCount && lo<at) {
     const beat=fragment.ticksPerQuarter;
     for(let t=Math.ceil((lo+.00001)/beat)*beat;t<=until;t+=beat) {
      if((withCount&&t<at)||options.current.metronome)click(c,time(t),t<0 ? Math.round(t/beat)%4===0 : (()=> {
       const local=((t%timeline.length)+timeline.length)%timeline.length;
       const region=timeline.regions.find(r=>local>=r.startTick&&local<r.endTick);
       return !!region && Math.abs((local-region.startTick)%region.span)<.001;
      })());
     }
    }
    scheduled=until;
    if(!looping&&now>=timeline.length) {clean();setPlaying(false);put(timeline.length-1);}
   };
   const animate=()=>{
    if(!anchor.current)return;
    const now=current();
    setCountRemaining(now<0?Math.ceil(-now/fragment.ticksPerQuarter):0);
    put(displayed(now));
    frame.current=window.requestAnimationFrame(animate);
   };
   timer.current=window.setInterval(schedule,25);schedule();
   frame.current=window.requestAnimationFrame(animate);
  } catch {clean();setPlaying(false);setError('Аудиовыход недоступен в этом браузере.');}
 }
 function play() {
  if(mode==='wait')return;
  const at=tickRef.current>=timeline.length-1?0:tickRef.current;
  void launch(at,tempo,options.current.countIn&&at===0);
 }
 function seek(t:number) {
  const at=Math.max(0,Math.min(timeline.length-1,t));
  if(playing)void launch(at,tempo,false);
  else {clean();put(at);}
 }
 actions.current={toggle:()=>{if(anchor.current)pause();else {window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:audio}));play();}},seek:seconds=>seek(seconds*fragment.ticksPerQuarter*tempo/60)};
 function setTempo(value:number) {
  const at=displayed(current());setTempoState(value);
  if(playing)void launch(at,value,false);
 }
 function changeMix(channel:'guitar'|'backing',value:boolean) {
  const at=displayed(current());
  mix.current={...mix.current,[channel]:value};
  if(channel==='guitar')setGuitarState(value);else setBackingState(value);
  if(playing)void launch(at,tempo,false);
 }
 function step(direction:number) {
  if(practiceMix) {
   const attacks=fragment.events.filter(e=>e.notes.some(n=>!n.percussion));
   const at=tickRef.current;
   const target=direction>0?attacks.find(e=>e.tick>at+.001):[...attacks].reverse().find(e=>e.tick<at-.001);
   if(target)seek(target.tick);else if(direction<0)seek(0);
   return;
  }
  const pos=locateGuitarPosition(fragment,timeline,tickRef.current,second);
  const target=Math.max(0,Math.min(fragment.events.length-1,pos.eventIndex+direction));
  if(fragment.events[target])seek(fragment.events[target].tick);
 }
 async function auditionNote(note:ScoreEvent['notes'][number]) {
  window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:audio}));
  clean();setPlaying(false);
  const token=generation.current;
  try {
   const c=new AudioContext();audio.current=c;await c.resume();if(token!==generation.current)return;
   soundScoreNotes(c,[note],c.currentTime+.03,60/tempo,60/tempo/fragment.ticksPerQuarter);
  } catch {clean();setError('Аудиовыход недоступен в этом браузере.');}
 }
 async function audition() {
  window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:audio}));
  clean();setPlaying(false);setError('');
  const token=generation.current;
  const pos=locateGuitarPosition(fragment,timeline,tickRef.current,second);
  const source=pos.sourceIndex===1&&second?second:fragment;
  const event=pos.event;
  if(!event?.notes.length)return;
  try {
   const c=new AudioContext();audio.current=c;await c.resume();if(token!==generation.current)return;
   const seconds=event.duration/source.ticksPerQuarter*60/tempo;
   soundScoreNotes(c,event.notes,c.currentTime+.03,seconds,60/tempo/source.ticksPerQuarter);
  } catch {clean();setError('Аудиовыход недоступен в этом браузере.');}
 }
 useEffect(()=>{
  clean();put(0);setPlaying(false);
  if(!practiceMix){setTempoState(fragment.bpm);setLoop(mode==='improv');}
  setError('');
  return ()=>{clean();clearPlayback(audio);};
 // Reset transport when changing the score or mode.
 },[fragment.id,second?.id,mode]);
 useEffect(()=>{
  const other=(e:Event)=>{if((e as CustomEvent).detail!==audio){pause();clearPlayback(audio);}};
  window.addEventListener('guitar-lab:play',other);
  return ()=>window.removeEventListener('guitar-lab:play',other);
 },[timeline,mode]);
 const position=locateGuitarPosition(fragment,timeline,tick,second);
 return {timeline,position,timelineEventCount:fragment.events.length,tick,playing,tempo,loop,metronome,countIn,error,countRemaining,
  play:()=>{window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:audio}));play();},
  pause,stop,seek,step,audition,auditionNote,setTempo,setLoop,setMetronome,setCountIn,
  guitarOn,backingOn:backingOn&&hasBacking,hasBacking,
  setGuitarOn:(v:boolean)=>changeMix('guitar',v),setBackingOn:(v:boolean)=>changeMix('backing',v)};
}
