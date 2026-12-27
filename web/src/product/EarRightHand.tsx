import {useState} from 'react';
import type {RightHandPattern} from './earTypes';
import {EarFretboard,earNoteName,localFretboardRange,type EarLabelMode} from './EarFretboard';

const stateLabels={sounding:'Звучит',open:'Открытая',muted:'Приглушена',ghost:'Тихая нота'};
const arrows={down:'↓',up:'↑'};
const count=(tick:number,unit:number)=>{
 const beat=Math.floor(tick/unit)+1, fraction=(tick%unit)/unit;
 return fraction===0?String(beat):fraction===.5?`${beat} и`:fraction===.25?`${beat} е`:
  fraction===.75?`${beat} а`:`${beat} + ${Math.round(fraction*100)}%`;
};

export function HandRhythm({pattern,selected,onSelect,onPlay,onStop,active}:{
 pattern:RightHandPattern;selected:number;onSelect:(index:number)=>void;
 onPlay:()=>void;onStop:()=>void;active:boolean
}){
 const unit=pattern.ticks_per_quarter;
 const step=pattern.attacks.every(a=>a.tick%(unit/2)===0)?unit/2:unit/4;
 // Unusual subdivisions retain their exact attack positions.
 const regular=pattern.attacks.every(a=>a.tick%step===0)&&pattern.duration_ticks/step<=128;
 const ticks=regular?Array.from({length:Math.ceil(pattern.duration_ticks/step)},(_,i)=>i*step)
  :pattern.attacks.map(a=>a.tick);
 return <section className="ear-hand-rhythm" aria-label="Ритмический рисунок">
  <h4>Ритмический рисунок</h4>
  <div className="ear-hand-scroll"><div className="ear-rhythm-grid" style={{
   gridTemplateColumns:`76px repeat(${ticks.length}, minmax(38px, 1fr))`}}>
   <b>Счёт</b>{ticks.map(t=><span key={t}>{count(t,unit)}</span>)}
   <b>Удары</b>{ticks.map(t=>{
    const i=pattern.attacks.findIndex(a=>a.tick===t),a=pattern.attacks[i];
    if(a)return <button key={t} aria-pressed={i===selected} onClick={()=>onSelect(i)}
     aria-label={`Удар на счёт ${count(t,unit)}`}>{a.suggested_direction?arrows[a.suggested_direction]:'●'}</button>;
    const held=pattern.attacks.some(n=>n.tick<t&&n.tick+n.duration_ticks>t);
    return <span key={t} title={held?'Продолжение звука':'Пауза'}>{held?'—':'·'}</span>;
   })}
   <b>Акцент</b>{ticks.map(t=><span key={t}>{pattern.attacks.find(a=>a.tick===t)?.suggested_accent?'>':''}</span>)}
   <b>Глушение</b>{ticks.map(t=>{
    const a=pattern.attacks.find(n=>n.tick===t);
    return <span key={t}>{a?.strings.some(s=>s.palm_mute)?'PM':
     a?.strings.some(s=>s.state==='muted')?'×':''}</span>;
   })}
  </div></div>
  <small>Стрелки и акцент — учебный вариант. · пауза · — продолжение · PM palm mute · × глухой удар</small>
  <div className="ear-actions"><button onClick={active?onStop:onPlay}>
   {active?'■ Остановить':'▶ Ритм без высоты'}</button></div>
 </section>;
}

/** Source string groups are separate from suggested picking motions. */
export function EarRightHand({pattern,tuning,onPlay,onStop,active,onShape,onPick,onCombined,showShapes=true}:{
 pattern:RightHandPattern;tuning:number[];onPlay:()=>void;onStop:()=>void;active:boolean;
 onShape:(pitches:number[])=>void;onPick:(midi:number)=>void;onCombined:()=>void;showShapes?:boolean
}){
 const [selected,setSelected]=useState(0);
 const [shapeId,setShapeId]=useState(pattern.shapes[0]?.id);
 const [labels,setLabels]=useState<EarLabelMode>('none');
 const attack=pattern.attacks[Math.min(selected,pattern.attacks.length-1)];
 if(!attack)return null;
 const byString=new Map(attack.strings.map(s=>[s.string,s]));
 const shape=pattern.shapes.find(s=>s.id===shapeId);
 const layer=shape?{id:shape.id,label:'Звуки созвучия',positions:shape.positions}:undefined;
 const range=layer?localFretboardRange(layer):undefined;
 const changes=pattern.attacks.reduce<string[]>((list,a)=>{
  const id=a.shape_id??'single';if(list[list.length-1]!==id)list.push(id);return list;
 },[]);
 const shapeName=(id:string)=>{
  if(id==='single')return 'Один звук';
  const s=pattern.shapes.find(x=>x.id===id);
  const index=pattern.shapes.findIndex(x=>x.id===id)+1;
  return s?.root_midi!=null?`${earNoteName(s.root_midi)}5 · форма ${index}`:`Созвучие ${index}`;
 };
 return <section className="ear-hand" aria-label="Рифф и аккомпанемент">
  {showShapes&&layer&&range&&<section className="ear-hand-shape">
   <h4>Аппликатура · {shapeName(layer.id)}</h4>
   <div className="ear-parts">{pattern.shapes.map(s=><button key={s.id} aria-pressed={s.id===shapeId}
    onClick={()=>setShapeId(s.id)}>{shapeName(s.id)}</button>)}</div>
   <div className="ear-label-switch">{([['none','Без подписей'],['note','Ноты'],['degree','Ступени']] as const)
    .map(([v,label])=><button key={v} disabled={v==='degree'&&shape?.root_midi==null}
     aria-pressed={labels===v} onClick={()=>setLabels(v)}>{label}</button>)}</div>
   <EarFretboard tuning={tuning} layers={[layer]} fretRange={range.frets} stringRange={range.strings}
    includeOpen={range.open}
    rootMidi={shape?.root_midi??undefined} labelMode={labels==='degree'&&shape?.root_midi==null?'none':labels} onPick={onPick}/>
   <div className="ear-actions"><button onClick={()=>onShape([...new Set(layer.positions.map(p=>p.midi))])}>
    ▶ Прослушать созвучие</button><button onClick={onStop}>■ Стоп</button></div>
  </section>}
  {showShapes&&changes.length>1&&<div className="ear-hand-changes"><b>Смена созвучий</b>
   <div className="ear-parts">{changes.map((id,i)=><button key={i} disabled={id==='single'}
    aria-pressed={id===shapeId} onClick={()=>setShapeId(id)}>{shapeName(id)}</button>)}</div>
  </div>}
  <section className="ear-hand-motion">
  <h4>Правая рука</h4>
  <p>Выбери удар, чтобы увидеть его струны. Стрелки и акцент — рекомендация преподавателя.</p>
  <div className="ear-hand-scroll"><div className="ear-hand-timeline" aria-label="Последовательность ударов"
   style={{minWidth:Math.max(280,pattern.attacks.length*48)}}>
   {pattern.attacks[0].tick>0&&<span className="ear-hand-rest" style={{flex:pattern.attacks[0].tick}}>пауза</span>}
   {pattern.attacks.map((a,i)=>{
    const span=(pattern.attacks[i+1]?.tick??pattern.duration_ticks)-a.tick;
    const sound=Math.min(span,a.duration_ticks);
    return <div key={a.tick} className="ear-hand-slot" style={{flex:span}}>
     <button aria-pressed={i===selected} style={{flex:sound}}
      onClick={()=>{setSelected(i);if(a.shape_id)setShapeId(a.shape_id);}}
      title={`Удар ${i+1}, четвертной счёт ${count(a.tick,pattern.ticks_per_quarter)}`}>
      <b>{a.suggested_direction?arrows[a.suggested_direction]:'·'}{a.suggested_accent?' !':''}</b>
      <small>{count(a.tick,pattern.ticks_per_quarter)}</small>
     </button>
     {span>sound&&<span className="ear-hand-rest" style={{flex:span-sound}} title="Пауза">–</span>}
    </div>;
   })}
  </div></div>
  <small>↓ вниз · ↑ вверх · ! учебный акцент · – пауза · счёт по четвертям</small>
  <div className="ear-hand-strings" aria-label="Струны выбранного удара">
   {[1,2,3,4,5,6].map(s=>{
    const note=byString.get(s),state=note?.state??'unused';
    const label=note?.palm_mute?'Palm mute':note?stateLabels[note.state]+
     (note.open&&note.state!=='open'?' · открытая':''):'Не задевать';
    return <div key={s} className={'ear-hand-string '+state}>
     <b>{s} · {earNoteName(tuning[s-1])}</b><i aria-hidden="true">{note?'●':'×'}</i><span>{label}</span>
    </div>;
   })}
  </div>
  <p>{attack.strings.length===1
   ?'Одиночная нота · направь медиатор к одной струне.'
   :`Созвучие · проведи медиатором по струнам ${attack.strings.map(s=>s.string).join(', ')}.`}</p>
  <small>Звучащие струны выделены, остальные оставь тихими. Открытая струна звучит без прижатия.</small>
  </section>
  <HandRhythm pattern={pattern} selected={selected} onPlay={onPlay} onStop={onStop} active={active} onSelect={i=>{
   setSelected(i);const id=pattern.attacks[i].shape_id;if(id)setShapeId(id);
  }}/>
  <div className="ear-actions"><button onClick={onCombined}>▶ Соединить с гитарным примером</button>
   <button onClick={onStop}>■ Стоп</button></div>
 </section>;
}
