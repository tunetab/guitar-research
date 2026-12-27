import {useEffect, useRef, useState} from 'react';
import type {ScoreFragment} from './fragmentTypes';
import {soundScoreNotes} from './scoreSound';
import {clearPlayback,setPlayback} from './playback';

/** Playback of selected score events only. No recording alignment is assumed. */
export function ScorePractice({fragment, improv = false, compact = false}:{fragment:ScoreFragment; improv?:boolean; compact?:boolean}) {
  const [playing,setPlaying]=useState(false);
  const [tempo,setTempo]=useState(fragment.bpm);
  const [phase,setPhase]=useState<'model'|'variation'|'answer'>('model');
  const [remaining,setRemaining]=useState(0);
  const context=useRef<AudioContext|null>(null);
  const timer=useRef<number|undefined>(undefined);
  const generation=useRef(0);
  const identity=useRef({});
  function clean(){
    generation.current++;
    clearPlayback(identity.current);
    window.clearInterval(timer.current);
    if(context.current){void context.current.close();context.current=null;}
  }
  function stop(){clean();setPlaying(false);setPhase('model');setRemaining(0);}
  useEffect(()=>{
    const onOtherPlay=(event:Event)=>{if((event as CustomEvent).detail!==identity.current)stop();};
    window.addEventListener('guitar-lab:play',onOtherPlay);
    return ()=>{window.removeEventListener('guitar-lab:play',onOtherPlay);clean();};
  },[]);
  async function start(){
    window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:identity.current}));
    clean();
    const token=generation.current;
    try {
      const c=new AudioContext();context.current=c;await c.resume();
      if(token!==generation.current)return;
      const unit=60/tempo;
      const ticks=fragment.durationTicks??Math.max(...fragment.events.map(e=>e.tick+e.duration),1);
      const length=ticks/fragment.ticksPerQuarter*unit;
      const phases=improv?['model','variation','answer'] as const:['model'] as const;
      const origin=c.currentTime+.06;
      let scheduled=0;
      const scheduleCycle=(start:number)=>{
        phases.forEach((part,i)=>{
          const base=start+i*length;
          if(improv) for(const e of fragment.accompanimentEvents??[])
            soundScoreNotes(c,e.notes,base+e.tick/fragment.ticksPerQuarter*unit,e.duration/fragment.ticksPerQuarter*unit,unit/fragment.ticksPerQuarter);
          if(part==='answer')return;
          const sounding=fragment.events.filter(e=>e.notes.length);
          const first=sounding[0],last=sounding[sounding.length-1];
          for(const e of sounding){
            // The variation replaces the final sounding event with the opening one.
            const event=part==='variation'&&e===last&&first!==last?{...e,notes:first.notes}:e;
            soundScoreNotes(c,event.notes,base+e.tick/fragment.ticksPerQuarter*unit,e.duration/fragment.ticksPerQuarter*unit,unit/fragment.ticksPerQuarter);
          }
        });
      };
      scheduleCycle(origin);scheduled=1;setPlaying(true);
      const cycle=length*phases.length;
      if(!compact)setPlayback({owner:identity.current,title:fragment.title,kind:'Гитарная фраза · синтез GP3',
        read:()=>({playing:c.state==='running',position:Math.max(0,c.currentTime-origin)%cycle,duration:cycle}),
        toggle:()=>{if(c.state==='running'){void c.suspend();setPlaying(false);}else {
          window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:identity.current}));
          void c.resume();setPlaying(true);
        }}});
      timer.current=window.setInterval(()=>{
        const elapsed=Math.max(0,c.currentTime-origin);
        if(!improv&&elapsed>=cycle){stop();return;}
        if(improv&&origin+scheduled*cycle-c.currentTime<.15){
          scheduleCycle(origin+scheduled*cycle);scheduled++;
        }
        const part=Math.floor(elapsed/length)%phases.length;
        setPhase(phases[part]);setRemaining(Math.max(0,length-elapsed%length));
      },50);
    }catch{stop();}
  }
  if(compact)return <div className="compact-score-player"><button className="small-action" onClick={()=>playing?stop():void start()}>
    {playing?'■ Стоп':'▶ Слушать гитару'}
  </button>{playing&&<progress aria-label="Прогресс фразы" max={Math.max(1,fragment.durationTicks??1)/fragment.ticksPerQuarter*60/tempo}
    value={Math.max(0,Math.max(1,fragment.durationTicks??1)/fragment.ticksPerQuarter*60/tempo-remaining)}/>}</div>;
  return <section className="work-surface score-practice">
    <span className="micro">{improv?'ВАРИАЦИЯ · ПОД АККОМПАНЕМЕНТ':'ПРОСЛУШИВАНИЕ · GP3'}</span>
    <h3>{improv?'Модель, изменение, твой ответ':'Послушай выбранный фрагмент'}</h3>
    <p>{improv?'Сначала звучит модель, затем её окончание заменяется началом. В третьем участке играй свой ответ под синтезированные дорожки сопровождения. Тембры и приёмы приближённые. Цикл повторяется до остановки.':'Звуки синтезированы по событиям партитуры. Тембры и приёмы приближённые. Привязка к записи не подтверждена.'}</p>
    <div className="help-actions"><button onClick={()=>playing?stop():void start()}>{playing?'■ Остановить':'▶ '+(improv?'Начать цикл':'Слушать фрагмент')}</button>
      <label>Темп {tempo} <input type="range" min="40" max="140" value={tempo} disabled={playing} onChange={e=>setTempo(Number(e.target.value))}/></label>
    </div>
    {improv&&playing&&<div className="jam-phase" role="status"><strong>{phase==='model'?'Играй модель':phase==='variation'?'Слушай новое окончание':'Твой ответ'}</strong>
      <span>{remaining.toFixed(1)} с до смены</span></div>}
    {improv&&<p><b>Задача.</b> В свободном участке сохрани пульс и измени одну атаку или окончание. Используй высоты выбранного фрагмента.</p>}
  </section>;
}
