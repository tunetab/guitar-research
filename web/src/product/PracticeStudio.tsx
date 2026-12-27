import {useEffect, useMemo, useRef, useState} from 'react';
import {ScrollingTablature} from './ScrollingTablature';
import {planFingering} from './fingeringPlan';
import {useGuitarTransport} from './useGuitarTransport';
import type {ScoreFragment} from './fragmentTypes';
import './practice-studio.css';

export function PracticeStudio({fragment,fragments,select,onComplete}:{
 fragment:ScoreFragment; fragments:ScoreFragment[]; select:(id:string)=>void; onComplete?:()=>void;
}) {
 const t=useGuitarTransport(fragment,'learning',undefined,true);
 const root=useRef<HTMLElement>(null);
 const [hints,setHints]=useState(true);
 const frames=useMemo(()=>planFingering(fragment.events),[fragment.events]);
 const frame=frames[t.position.eventIndex];
 const holds=frame?.hold??[];
 const picks=frame?.pick??[];
 const attacking=!t.playing||!!t.position.event&&t.position.localTick-t.position.event.tick<fragment.ticksPerQuarter*.18;
 const windows=useMemo(()=>{
  let start=0;
  return frames.map(f=>{
   const fretted=f.hold.map(h=>h.fret).filter(n=>n>0);
   if(fretted.length){
    const low=Math.min(...fretted),high=Math.max(...fretted);
    if(!start)start=low;
    else if(low<start)start=low;
    else if(high>start+4)start=Math.max(1,Math.min(low,high-4));
   }
   const width=Math.max(5,fretted.length?Math.max(...fretted)-start+1:5);
   return {start:start||1,width};
  });
 },[frames]);
 const {start:first,width:span}=windows[t.position.eventIndex]??{start:1,width:5};
 const frets=Array.from({length:span},(_,i)=>first+i);
 const beat=fragment.ticksPerQuarter;
 const toggle=()=>t.playing?t.pause():t.play();
 useEffect(()=>{
  const key=(e:KeyboardEvent)=>{
   if(e.altKey||e.ctrlKey||e.metaKey||e.target instanceof HTMLElement&&['INPUT','SELECT','TEXTAREA','BUTTON'].includes(e.target.tagName)||e.target instanceof HTMLElement&&e.target.isContentEditable)return;
   if(e.code==='Space'){e.preventDefault();if(t.playing)t.pause();else t.play();}
   if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();t.step(e.key==='ArrowLeft'?-1:1);}
  };
  window.addEventListener('keydown',key);
  return ()=>window.removeEventListener('keydown',key);
 },[t,beat]);
 const elapsed=t.position.tick/beat*60/t.tempo;
 const duration=t.timeline.length/beat*60/t.tempo;
 const stamp=(s:number)=>`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
 return <section ref={root} className="practice-studio" aria-label="Студия практики">
  <header className="ps-head"><div><span className="micro">PRACTICE</span><h1>Разучивание</h1></div>
   <nav className="ps-fragments" aria-label="Учебные фрагменты">{fragments.map(f=><button key={f.id} aria-pressed={f.id===fragment.id} onClick={()=>select(f.id)}>{f.title}</button>)}</nav>
  </header>
  <div className="ps-tab"><div className="ps-caption"><strong>Табулатура <span className="ps-source">· Учебная гитарная дорожка</span></strong>
    <details className="ps-source-info"><summary aria-label="Источник и аппликатура">ⓘ</summary><div>Звук синтезирован по нотам. Аппликатура рекомендована алгоритмом. Привязка к записи не подтверждена.</div></details><span>Такт {fragment.measureStart} · Доля {Math.floor(t.position.tick/beat)+1} · {Math.round(100*t.position.tick/t.timeline.length)}%</span></div>
   <ScrollingTablature compact fragment={fragment} timeline={t.timeline} position={t.position} seek={t.seek}/>
  </div>
  <div className="ps-hands" aria-label="Подсказки рук">
   <section className="ps-left"><div className="ps-caption"><strong>Левая рука</strong><span>Рекомендация · {first}–{first+span-1}</span></div>
    <svg viewBox="0 0 540 150" role="img" aria-label="Рекомендуемые позиции пальцев на грифе">
     {frets.map((f,i)=><g key={f}><text x={95+i*(430/span)+215/span} y="14" textAnchor="middle" fill="#b3aaa0" fontSize="12">{f}</text><line x1={95+(i+1)*430/span} x2={95+(i+1)*430/span} y1="22" y2="144" stroke="#67594b" strokeWidth={f===0?3:1}/></g>)}
     {['E','B','G','D','A','E'].map((s,i)=><g key={i}><text x="12" y={38+i*20} fontSize="12" fill="#b3aaa0">{i+1} {s}</text><line x1="38" x2="537" y1={34+i*20} y2={34+i*20} stroke="#8c7c69" strokeWidth={1+i*.15}/></g>)}
     {hints&&holds.map(h=>{const i=frets.indexOf(h.fret);return i<0?null:<g key={h.string}><circle cx={95+i*(430/span)+215/span} cy={34+(h.string-1)*20} r="9" fill={h.retained?"#637e70":"#a9dcc5"}/><text x={95+i*(430/span)+215/span} y={38+(h.string-1)*20} textAnchor="middle" fontSize="12" fontWeight="bold" fill="#17261e">{h.finger}</text></g>})}
    </svg>
    <small>{hints&&holds.length?'Новые пальцы выделены светлым, сохранённые — тёмным.':''} {hints&&picks.filter(n=>!n.dead&&n.fret===0).length?<b className="ps-open">Открытые струны: {picks.filter(n=>!n.dead&&n.fret===0).map(n=>n.string).join(', ')}</b>:null}</small>
   </section>
   <section className="ps-right"><div className="ps-caption"><strong>Правая рука</strong><span>Текущая атака</span></div>
    <div className="ps-strings" aria-label="Струны для атаки">{[1,2,3,4,5,6].map(n=><span key={n} className={hints&&attacking&&picks.some(p=>p.string===n)?'active':''}>{n}</span>)}</div>
    <p>{hints&&attacking&&picks.length?(picks.length>1?'Одновременно · ':'')+picks.map(n=>`струна ${n.string}`).join(', '):'Пауза или удержание звука'}</p>
    <small>{hints?[...new Set(picks.flatMap(n=>n.techniques))].map(n=>({bend:'Бенд',slides:'Слайд',hammer:'Hammer-on / pull-off',vibrato:'Вибрато',palmMute:'Приглушение',ghostNote:'Приглушённая нота'}[n]??'')).filter(Boolean).join(' · ')||'Штрих выбирай по удобству.':'Подсказки скрыты'}</small>
   </section>
  </div>
  <footer className="ps-foot"><span>{hints?(()=>{
    if(picks.some(n=>n.techniques.includes('bend')))return 'Подними высоту плавно, сохраняя опору пальцев.';
    if(picks.some(n=>n.techniques.includes('slides')))return 'Проведи палец к следующей позиции без лишнего удара.';
    if(picks.some(n=>n.techniques.includes('hammer')))return 'Проверь связность атаки при переходе между нотами.';
    const next=windows[t.position.eventIndex+1];
    if(next&&next.start!==first)return `Подготовь переход к позиции ${next.start}.`;
    if(holds.some(h=>h.retained))return 'Сохрани удобные пальцы на отмеченных струнах.';
    if(t.position.event?.notes.length===0)return 'Выдержи паузу и сохрани пульс.';
    const nextEvent=fragment.events[t.position.eventIndex+1];
    const current=t.position.event;
    if(nextEvent&&!nextEvent.notes.length)return 'После атаки оставь место для паузы, сохраняя счёт.';
    if(picks.length>1&&nextEvent?.notes.length===1)return 'После созвучия сузь удар до одной струны.';
    if(picks.length===1&&(nextEvent?.notes.length??0)>1)return 'Подготовь переход от одиночной ноты к созвучию.';
    if(current&&nextEvent&&picks.length===1&&nextEvent.notes.length===1){
     const delta=nextEvent.notes[0].midi-picks[0].midi;
     if(delta>0)return 'Следующий звук выше: подготовь движение к нему заранее.';
     if(delta<0)return 'Следующий звук ниже: сохрани ровную атаку при переходе.';
     return 'Повтори звук ровно, не усиливая каждый удар.';
    }
    return picks.length>1?'Сохрани ровную атаку созвучия при смене позиции.':'Сохрани пульс при переходе к следующему звуку.';
   })():'Подсказки выключены.'}</span>
   <details><summary>Подробнее ⓘ</summary><div><b>Учебная гитарная дорожка</b><p>Звук синтезирован по нотам. Аппликатура рекомендована алгоритмом. Привязка к записи не подтверждена.</p><p>{fragment.fingering}</p><p>{fragment.practice.steps.join(' ')}</p></div></details>
   {onComplete&&<button onClick={onComplete}>Завершить практику →</button>}</footer>
  <div className="ps-transport">
   <div className="ps-progress"><span>{stamp(elapsed)}</span><input aria-label="Позиция" type="range" min="0" max={Math.max(1,t.timeline.length-1)} value={Math.floor(t.position.tick)} onChange={e=>t.seek(Number(e.target.value))}/><span>{stamp(duration)}</span></div>
   <div className="ps-controls"><button className="ps-play" onClick={toggle}>{t.playing?'Ⅱ Пауза':'▶ Играть'}</button><button onClick={t.stop}>|◀</button><button aria-label="Предыдущая нота" onClick={()=>t.step(-1)}>◀</button><button aria-label="Следующая нота" onClick={()=>t.step(1)}>▶|</button>
    <label>Темп {t.tempo} <input aria-label="Темп" type="range" min="40" max="180" value={t.tempo} onChange={e=>t.setTempo(Number(e.target.value))}/></label>
    <label><input type="checkbox" checked={t.loop} onChange={e=>t.setLoop(e.target.checked)}/> Цикл</label>
    <label><input type="checkbox" checked={t.metronome} onChange={e=>t.setMetronome(e.target.checked)}/> Метроном</label>
    <label><input type="checkbox" checked={t.countIn} onChange={e=>t.setCountIn(e.target.checked)}/> Отсчёт</label>
   </div>
   <div className="ps-mix"><label><input type="checkbox" checked={t.guitarOn} onChange={e=>t.setGuitarOn(e.target.checked)}/> Гитара</label>
    <label><input type="checkbox" checked={t.backingOn} disabled={!t.hasBacking} onChange={e=>t.setBackingOn(e.target.checked)}/> Сопровождение</label>
    <label><input type="checkbox" checked={hints} onChange={e=>setHints(e.target.checked)}/> Подсказки</label>
    {!t.hasBacking&&<span>Нет нотного сопровождения</span>}
    {t.countRemaining>0&&<strong role="status">Отсчёт · {t.countRemaining}</strong>}
   </div>
  </div>
  {t.error&&<p role="status">{t.error}</p>}
 </section>;
}
