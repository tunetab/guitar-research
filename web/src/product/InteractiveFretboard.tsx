import {useMemo,useState} from 'react';
import type {ScoreEvent} from './fragmentTypes';
import {frameAtTick,planFingering} from './fingeringPlan';
import './interactive-fretboard.css';
export interface InteractiveFretboardProps {
 events:ScoreEvent[]; eventIndex?:number; tick?:number; event?:ScoreEvent;
 region?:'guided'|'free'; ticksPerQuarter?:number;
 onPick?:(note:ScoreEvent['notes'][number])=>void;
}
const strings=['E','B','G','D','A','E'];
export function InteractiveFretboard({events,eventIndex,tick,region='guided',ticksPerQuarter=960,onPick}:InteractiveFretboardProps){
 const [showHold,setShowHold]=useState(true),[showPick,setShowPick]=useState(true);
 const [manualView,setManualView]=useState<{key:string;start:number}|null>(null);
 const frames=useMemo(()=>planFingering(events),[events]);
 const index=eventIndex??frameAtTick(events,tick??0);
 const frame=frames[index];
 const guided=region==='guided';
 const holds=guided?(frame?.hold??[]):[];
 const inAttackWindow=tick===undefined||!events[index]||Math.abs(tick-events[index].tick)<Math.max(40,ticksPerQuarter*.15);
 const picks=guided&&inAttackWindow?(frame?.pick??[]):[];
 const recommended=events.flatMap(e=>e.notes.filter(n=>!n.percussion&&!n.dead));
 const maxFret=Math.max(12,...events.flatMap(e=>e.notes.filter(n=>!n.percussion).map(n=>n.fret)));
 const focusFrets=(guided?holds.map(h=>h.fret):recommended.map(n=>n.fret)).filter(f=>f>0);
 const focusMax=focusFrets.length?Math.max(...focusFrets):7;
 const maxStart=Math.max(1,Math.min(30,maxFret)-7);
 const autoStart=Math.min(maxStart,Math.max(1,focusMax-7));
 const viewKey=region+':'+index;
 const start=manualView?.key===viewKey?manualView.start:autoStart;
 const visibleFrets=[0,...Array.from({length:Math.min(8,Math.min(30,maxFret)-start+1)},(_,i)=>start+i)];
 const next=events.slice(Math.max(0,index+1)).find(e=>e.notes.some(n=>!n.percussion));
 const action=picks.length?picks.map(n=>n.dead?`струна ${n.string}: приглушённая атака ×`:`струна ${n.string}, ${n.fret===0?'открытая':`лад ${n.fret}`}`).join('; '):guided?'Нет новой атаки: продолжай счёт; Hold относится только к положению руки.':'Свободный ответ: выбери свои ноты и паузы.';
 return <section className="sequence-board" aria-label="Гриф: удерживать и извлекать">
  <div className="sequence-board-toolbar"><div><span className="micro">АППЛИКАТУРА ПО СОБЫТИЯМ</span><h3>{guided?'Что держать и что играть':'Твой свободный ответ'}</h3></div><div className="sequence-board-toggles"><label><input type="checkbox" checked={showHold} onChange={e=>setShowHold(e.target.checked)}/>Hold · держать</label><label><input type="checkbox" checked={showPick} onChange={e=>setShowPick(e.target.checked)}/>Pick · извлечь</label></div></div>
  <p className="sequence-board-advice">Зелёный круг — рекомендуемый палец (1–4), кольцо — струна для атаки. 0 — открытая струна, × — приглушённая атака. Hold показывает положение руки, а не команду продолжать звук. {!guided&&'Пунктир — необязательные позиции из исходного фрагмента; обязательных нот нет.'}</p>
  <div className="sequence-view-controls"><button aria-label="Предыдущие лады" disabled={start<=1} onClick={()=>setManualView({key:viewKey,start:Math.max(1,start-4)})}>←</button>
    <span>Лады {start}–{visibleFrets.at(-1)} · 0 открытая</span>
    <button aria-label="Следующие лады" disabled={start>=maxStart} onClick={()=>setManualView({key:viewKey,start:Math.min(maxStart,start+4)})}>→</button></div>
  <div className="sequence-board-scroll" tabIndex={0} role="group" aria-label="Шесть струн, лады слева направо"><div className="sequence-board-grid" style={{gridTemplateColumns:`1.8rem repeat(${visibleFrets.length}, minmax(1.7rem,1fr))`}}>
   <span aria-hidden="true"/>{visibleFrets.map(f=><span className="sequence-fret-number" key={`f${f}`}>{f}</span>)}
   {strings.map((name,s)=><div className="sequence-string" key={s} style={{display:'contents'}}><span className="sequence-string-name">{s+1} {name}</span>{visibleFrets.map(f=>{
    const hold=showHold?holds.find(h=>h.string===s+1&&h.fret===f):undefined;
    const pick=showPick?picks.find(n=>n.string===s+1&&(n.dead?f===0:n.fret===f)):undefined;
    const suggested=!guided&&recommended.some(n=>n.string===s+1&&n.fret===f);
    const label=`Струна ${s+1}, ${f===0?'открытая':`лад ${f}`}${hold?`, держать пальцем ${hold.finger}${hold.retained?', оставить с прошлого события':''}`:''}${pick?pick.dead?', приглушённая атака':', извлечь сейчас':''}${suggested?', необязательная позиция исходного фрагмента':''}`;
    return <button type="button" className={`sequence-fret ${f===0?'sequence-nut ':''}${hold?'sequence-hold ':''}${pick?'sequence-pick ':''}${hold?.retained?'sequence-retained ':''}${suggested?'sequence-suggested ':''}`} key={f} aria-label={label} disabled={!pick||!onPick} onClick={()=>pick&&onPick?.(pick)}><span className="sequence-marker">{pick?.dead?'×':hold?.finger??(pick&&f===0?'0':suggested?(f===0?'0':'·'):'')}</span>{hold?.retained&&<span className="sequence-retain-label" aria-hidden="true">↔</span>}</button>;
   })}</div>)}
  </div></div>
  <p className="sequence-current" role="status">{guided?`Событие ${index+1}. `:''}{action}</p>
  {guided&&next&&<p className="sequence-next">Далее: {next.notes.filter(n=>!n.percussion).map(n=>n.dead?`× на струне ${n.string}`:`струна ${n.string} / ${n.fret===0?'открытая':n.fret}`).join(' + ')}.</p>}
  {!!frame?.warnings.length&&<p className="sequence-warning">{frame.warnings.join(' ')}</p>}
  <small>Алгоритмическая рекомендация по последовательности нот; пальцы исполнителя не установлены. Оставляй палец только при удобстве и без напряжения.</small>
 </section>;
}
