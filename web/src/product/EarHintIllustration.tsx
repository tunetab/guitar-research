import {useState} from 'react';
import {EarFretboard,earNoteName,localFretboardRange,type EarLabelMode} from './EarFretboard';
import {HandRhythm} from './EarRightHand';
import type {EarHint} from './earTypes';
import type {useEarExample} from './EarExamples';

type Props={
 hint:EarHint;tuning:number[];ticksPerQuarter:number;bpm:number;
 examples:ReturnType<typeof useEarExample>;
};

/** A single hint's teaching view, using only the positions supplied by the lesson. */
export function EarHintIllustration({hint,tuning,ticksPerQuarter,bpm,examples}:Props){
 const [labels,setLabels]=useState<EarLabelMode>('none');
 const [attackIndex,setAttackIndex]=useState(0);
 const [shapeIndex,setShapeIndex]=useState(0);
 const hand=hint.type==='RIGHT_HAND'?hint.right_hand:undefined;
 if(hint.type==='THEORY')return null;
 if(hand){
  const attack=hand.attacks[Math.min(attackIndex,hand.attacks.length-1)];
  if(!attack)return null;
  return <section className="ear-hand-motion" aria-label="Правая рука">
   <h4>Струны выбранного удара</h4>
   <div className="ear-hand-strings">{tuning.map((m,i)=>{
    const s=attack.strings.find(x=>x.string===i+1);
    return <div key={i} className={'ear-hand-string '+(s?.state??'unused')}>
     <b>{i+1} · {earNoteName(m)}</b><i>{s?'●':'×'}</i>
     <span>{s?.palm_mute?'Palm mute':s?({sounding:'Звучит',open:'Открытая',muted:'Приглушена',ghost:'Тихая'}[s.state]):'Не задевать'}</span>
    </div>;
   })}</div>
   <HandRhythm pattern={hand} selected={attackIndex} onSelect={setAttackIndex}
    onPlay={()=>examples.playRhythm({...hint,rhythm:{
    duration_ticks:hand.duration_ticks,attacks:hand.attacks.map(a=>({tick:a.tick,duration_ticks:a.duration_ticks}))
   }},hand.ticks_per_quarter,bpm)} onStop={examples.stop} active={examples.active===-1}/>
  </section>;
 }
 if(hint.rhythm){
  const rhythm=hint.rhythm;
  return <section className="ear-rhythm"><strong>Ритм</strong>
   <div className="ear-rhythm-track" aria-label="Атаки и паузы">
    {Array.from({length:Math.ceil(rhythm.duration_ticks/ticksPerQuarter)},(_,i)=><span className="ear-beat" key={i}
     style={{left:`${i*ticksPerQuarter/rhythm.duration_ticks*100}%`}}>{i+1}</span>)}
    {rhythm.attacks.map((a,i)=><i key={i} title="Атака" style={{left:`${a.tick/rhythm.duration_ticks*100}%`,
     width:`${Math.min(a.duration_ticks,rhythm.duration_ticks-a.tick)/rhythm.duration_ticks*100}%`}}/>)}
   </div>
   <small>Полоска — звук, промежуток — пауза.</small>
   <div className="ear-actions"><button onClick={()=>examples.playRhythm(hint,ticksPerQuarter,bpm)}>▶ Прослушать ритм</button>
    <button onClick={()=>examples.playRhythm(hint,ticksPerQuarter,bpm,true)}>▶ Метроном</button>
    <button onClick={examples.stop}>■ Стоп</button></div>
  </section>;
 }
 const shape=hint.type==='CHORD_SHAPE'?hint.right_hand?.shapes[shapeIndex]:undefined;
 const positions=shape?.positions??hint.scale?.positions??hint.snapshot?.view?.positions??hint.snapshot?.positions??[];
 if(!positions.length)return null;
 const layer={id:hint.id,label:hint.title,positions};
 const range=localFretboardRange(layer,3);
 if(!range)return null;
 const root=shape?.root_midi??hint.scale?.root_midi??hint.snapshot?.root_midi;
 const notes=[...new Set(positions.map(p=>p.midi))].sort((a,b)=>a-b);
 return <section className="ear-board-toolbar-wrap">
  {hint.type==='CHORD_SHAPE'&&!!hint.right_hand&&hint.right_hand.shapes.length>1&&<div className="ear-parts">
   {hint.right_hand.shapes.map((s,i)=><button key={s.id} aria-pressed={i===shapeIndex}
    onClick={()=>setShapeIndex(i)}>Форма {i+1}</button>)}
  </div>}
  <div className="ear-board-toolbar"><strong>{hint.type==='CHORD_SHAPE'?'Аппликатура':'Ноты на грифе'}</strong>
   <div className="ear-label-switch">{([['none','Без подписей'],['note','Ноты'],['degree','Ступени']] as const).map(([v,label])=>
    (v!=='degree'||root!=null)&&<button key={v} aria-pressed={labels===v} onClick={()=>setLabels(v)}>{label}</button>)}</div>
  </div>
  <EarFretboard tuning={tuning} layers={[layer]} rootMidi={root??undefined} fretRange={range.frets}
   stringRange={range.strings} includeOpen={range.open} labelMode={labels} onPick={m=>examples.playNotes([m])}/>
  <div className="ear-actions"><button onClick={()=>examples.playNotes(notes,hint.type==='CHORD_SHAPE')}>
   ▶ {hint.type==='CHORD_SHAPE'?'Прослушать созвучие':'Прослушать ноты'}</button>
   <button onClick={examples.stop}>■ Стоп</button></div>
 </section>;
}
