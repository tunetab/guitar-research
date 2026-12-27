import {useEffect,useRef,useState} from 'react';
import {soundScoreNotes} from './scoreSound';
import type {EarHint} from './earTypes';
import type {ScoreFragment} from './fragmentTypes';

/** Short teaching examples share the application's playback exclusion bus. */
export function useEarExample() {
 const context=useRef<AudioContext|null>(null);
 const owner=useRef({});
 const timer=useRef<number|undefined>(undefined);
 const [active,setActive]=useState<number|null>(null);
 const stop=()=>{
  window.clearTimeout(timer.current);
  if(context.current){void context.current.close();context.current=null;}
  setActive(null);
 };
 useEffect(()=>{
  const other=(e:Event)=>{if((e as CustomEvent).detail!==owner.current)stop();};
  window.addEventListener('guitar-lab:play',other);
  return ()=>{window.removeEventListener('guitar-lab:play',other);window.clearTimeout(timer.current);
   if(context.current)void context.current.close();};
 },[]);
 function playNotes(notes:number[],together=false) {
  stop();
  if(!notes.length)return;
  window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:owner.current}));
  try {
   const c=new AudioContext();context.current=c;void c.resume();
   const start=c.currentTime+.04;
   const spacing=.48;
   notes.forEach((m,i)=>{
    const at=start+(together?0:i*spacing);
    soundScoreNotes(c,[{midi:m,voice:'lead'}],at,.42);
    if(!together)window.setTimeout(()=>{if(context.current===c)setActive(m);},Math.max(0,i*spacing*1000));
   });
   if(together)setActive(notes[0]);
   timer.current=window.setTimeout(stop,(together?.5:notes.length*spacing+.15)*1000);
  }catch{stop();}
 }
 function playRhythm(hint:EarHint,ticksPerQuarter:number,bpm:number,metronome=false) {
  stop();
  const rhythm=hint.rhythm;if(!rhythm)return;
  window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:owner.current}));
  try{
   const c=new AudioContext();context.current=c;void c.resume();
   const unit=60/bpm/ticksPerQuarter,start=c.currentTime+.04;
   const attacks=metronome?Array.from({length:Math.ceil(rhythm.duration_ticks/ticksPerQuarter)},
     (_,i)=>({tick:i*ticksPerQuarter,duration_ticks:Math.min(ticksPerQuarter,rhythm.duration_ticks-i*ticksPerQuarter)})):rhythm.attacks;
   for(const a of attacks){
    const at=start+a.tick*unit,seconds=metronome?.045:Math.min(.11,a.duration_ticks*unit);
    if(metronome){
     const osc=c.createOscillator(),gain=c.createGain();osc.frequency.value=1000;
     gain.gain.setValueAtTime(.15,at);gain.gain.exponentialRampToValueAtTime(.0001,at+seconds);
     osc.connect(gain);gain.connect(c.destination);osc.start(at);osc.stop(at+seconds);
    }else{
     const buffer=c.createBuffer(1,Math.max(1,Math.ceil(c.sampleRate*seconds)),c.sampleRate);
     const data=buffer.getChannelData(0);let seed=17;
     for(let i=0;i<data.length;i++){seed=(seed*1664525+1013904223)>>>0;data[i]=(seed/2147483648-1)*Math.exp(-i/(c.sampleRate*.025))*.22;}
     const source=c.createBufferSource();source.buffer=buffer;source.connect(c.destination);source.start(at);
    }
   }
   setActive(-1);timer.current=window.setTimeout(stop,rhythm.duration_ticks*unit*1000+120);
  }catch{stop();}
 }
 function playScoreRange(score:ScoreFragment,startTick:number,endTick:number) {
  stop();
  window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:owner.current}));
  try{
   const c=new AudioContext();context.current=c;void c.resume();
   const unit=60/score.bpm/score.ticksPerQuarter,start=c.currentTime+.04;
   for(const e of score.events){
    if(e.tick<startTick||e.tick>=endTick)continue;
    const remaining=endTick-e.tick;
    const notes=e.notes.map(n=>({...n,durationTicks:Math.min(n.durationTicks??e.duration,remaining)}));
    soundScoreNotes(c,notes,start+(e.tick-startTick)*unit,Math.min(e.duration,remaining)*unit,unit);
   }
   setActive(-2);timer.current=window.setTimeout(stop,(endTick-startTick)*unit*1000+120);
  }catch{stop();}
 }
 return {active,playNotes,playRhythm,playScoreRange,stop};
}

export function RhythmExercise({hint,ticksPerQuarter,onPlay,onStop,active}:{
 hint:EarHint;ticksPerQuarter:number;onPlay:(metro:boolean)=>void;onStop:()=>void;active:boolean
}) {
 if(!hint.rhythm)return null;
 const r=hint.rhythm;
 return <div className="ear-rhythm">
  <strong>Услышь ритм</strong>
  <div className="ear-rhythm-track" aria-label="Атаки и паузы">
   {Array.from({length:Math.ceil(r.duration_ticks/ticksPerQuarter)},(_,i)=><span className="ear-beat" key={i}
    style={{left:`${i*ticksPerQuarter/r.duration_ticks*100}%`}}>{i+1}</span>)}
   {r.attacks.map(a=><i key={a.tick} title="Атака" style={{left:`${a.tick/r.duration_ticks*100}%`,
    width:`min(${a.duration_ticks/r.duration_ticks*100}%, ${100-a.tick/r.duration_ticks*100}%)`}}/>)}
  </div>
  <small className="ear-rhythm-legend">Точка — начало ноты, полоска — её длительность, промежуток — пауза.</small>
  <div className="ear-actions"><button onClick={()=>active?onStop():onPlay(false)}>{active?'■ Остановить':'▶ Прослушать ритм'}</button>
   <button onClick={()=>onPlay(true)}>▶ Метроном</button></div>
 </div>;
}
