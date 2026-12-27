import {useEffect,useState} from 'react';
import {FragmentAudioPlayer} from './FragmentAudioPlayer';
import {EarNotation,earNoteName} from './EarFretboard';
import {useEarExample} from './EarExamples';
import {EarHintIllustration} from './EarHintIllustration';
import {buildFragmentLesson,type RawCatalogFragment} from './fragmentLesson';
import type {ScoreFragment} from './fragmentTypes';
import {emptyEarProgress,guidedHints,readEarProgress,writeEarProgress,type EarFragment,type EarHint,type EarPart,
 type EarProgress,type EarProgressMap} from './earTypes';
import {ScoreTabOverview} from './ScrollingTablature';
import './ear-workspace.css';

export type Loaded={lessons:EarFragment[];scores:Record<string,ScoreFragment>;titles:Record<string,string>;
 original:Record<string,boolean>;directions?:Record<string,'riff'|'rhythm'|'solo'>};
const solfege=['до','до-диез','ре','ми-бемоль','ми','фа','фа-диез','соль','ля-бемоль','ля','си-бемоль','си'];
function hintPitches(h:EarHint):number[] {
 if(h.scale)return h.scale.pitch_classes.map(pc=>h.scale!.root_midi+((pc-h.scale!.root_midi%12+12)%12)).sort((a,b)=>a-b);
 return [...new Set((h.snapshot?.view?.positions??h.snapshot?.positions??[]).map(p=>p.midi))].sort((a,b)=>a-b);
}

export function earDirection(role?:string):'riff'|'rhythm'|'solo' {
 if(role==='solo'||role==='melody')return 'solo';
 if(role==='rhythm'||role==='chords')return 'rhythm';
 return 'riff';
}

export function EarWorkspace({selected,select,onCompletion,onPractice,provided}:{
 selected:string;select:(id:string)=>void;onCompletion:(all:boolean)=>void;onPractice:(id:string)=>void;provided?:Loaded
}) {
 const [data,setData]=useState<Loaded|null>(null);
 const [error,setError]=useState(false),[retry,setRetry]=useState(0);
 const [progress,setProgress]=useState<EarProgressMap>(readEarProgress);
 const [assessing,setAssessing]=useState(false);
 const [tabFor,setTabFor]=useState<string|null>(null);
 const examples=useEarExample();
 useEffect(()=>{
  if(provided){setData(provided);return;}
  const controller=new AbortController();
  const get=async<T,>(url:string):Promise<T>=>{
   const r=await fetch(url,{signal:controller.signal});
   if(!r.ok)throw Error(url);return await r.json() as T;
  };
  void Promise.all([
   get<{schema_version:string;fragments:EarFragment[]}>('/api/learning/ear'),
   get<{fragments:RawCatalogFragment[]}>('/api/learning/catalog'),
   get<{fragments:{id:string;title:string;original_audio?:unknown}[]}>('/api/learning/explore')
  ]).then(([ear,catalog,explore])=>{
   if(ear.schema_version!=='ear-1'||!ear.fragments.length)throw Error('ear');
   const scores:Record<string,ScoreFragment>={};
   const titles:Record<string,string>={},original:Record<string,boolean>={};
   for(const f of explore.fragments){titles[f.id]=f.title;original[f.id]=!!f.original_audio;}
   for(const f of catalog.fragments){const score=buildFragmentLesson(f);scores[f.id]={...score,title:titles[f.id]??score.title};}
   if(ear.fragments.some(f=>!scores[f.id]||!f.parts.length))throw Error('catalog');
   setData({lessons:ear.fragments,scores,titles,original,directions:Object.fromEntries(catalog.fragments.map(f=>[f.id,earDirection(f.role)]))});setError(false);
  }).catch(()=>{if(!controller.signal.aborted)setError(true);});
  return ()=>controller.abort();
 },[retry,provided]);
 const lesson=data?.lessons.find(f=>f.id===selected)??data?.lessons[0];
 const current=lesson?(progress[lesson.id]??emptyEarProgress()):emptyEarProgress();
 function save(next:EarProgress) {
  if(!lesson)return;
  const updated={...progress,[lesson.id]:{...next,started:true}};
  setProgress(updated);writeEarProgress(updated);
 }
 function choose(id:string) {
  examples.stop();setAssessing(false);select(id);
  window.scrollTo({top:0,behavior:'smooth'});
 }
 function reveal(key:string) {
  save({...current,guided:[...new Set([...guidedHints(current),key])]});
  requestAnimationFrame(()=>document.getElementById('ear-hint-'+key)?.scrollIntoView({behavior:'smooth',block:'start'}));
 }
 function finish() {
  if(!lesson||!data)return;
  const updated={...progress,[lesson.id]:{...current,started:true,done:true}};
  setProgress(updated);writeEarProgress(updated);setAssessing(false);
  onCompletion(data.lessons.every(f=>updated[f.id]?.done));
 }
 if(error)return <p role="status">Урок недоступен. <button onClick={()=>{setError(false);setRetry(n=>n+1);}}>Повторить</button></p>;
 if(!data||!lesson)return <p role="status">Загружаем урок…</p>;
 const groups=([{id:'riff',label:'Рифф'},{id:'rhythm',label:'Ритм-гитара'},{id:'solo',label:'Соло'}] as const)
  .map(g=>({...g,items:data.lessons.filter(f=>(f.direction??data.directions?.[f.id]??'riff')===g.id)}))
  .filter(g=>g.items.length);
 const group=groups.find(g=>g.items.some(f=>f.id===lesson.id))??groups[0];
 const steps=lesson.parts.flatMap(p=>p.hints.filter(h=>h.type!=='LISTENING_FOCUS')
  .map(h=>({key:p.id+':'+h.id,hint:h,part:p})));
 const shown=new Set(guidedHints(current));
 const next=steps.find(s=>!shown.has(s.key));
 const visible=steps.filter(s=>shown.has(s.key));
 const score=data.scores[lesson.id];
 const groupIndex=group?.items.findIndex(f=>f.id===lesson.id)??0;
 return <div className="ear-lesson">
  <nav className="ear-directions" aria-label="Направления Ear">
   {groups.map(g=><button key={g.id} aria-current={g.id===group?.id?'page':undefined}
    onClick={()=>{if(g.id!==group?.id)choose(g.items[0].id);}}>{g.label}</button>)}
  </nav>
  {group&&group.items.length>1&&<nav className="ear-lesson-fragments" aria-label="Фрагменты">
   {group.items.map(f=><button key={f.id} aria-current={f.id===lesson.id?'step':undefined}
    onClick={()=>choose(f.id)}>{data.titles[f.id]??f.id}</button>)}
  </nav>}
  <header className="ear-lesson-heading"><h2>{data.titles[lesson.id]??lesson.id}</h2>
   <span>{data.lessons.findIndex(f=>f.id===lesson.id)+1} / {data.lessons.length}</span></header>
  <div className="ear-lesson-player" onClickCapture={()=>{if(!current.started)save(current);}}>
   <FragmentAudioPlayer fragment={score} originalAvailable={data.original[lesson.id]} showSpeed/>
  </div>
  <section className="ear-lesson-task">
   <p>{lesson.instruction}</p>
   {!visible.length&&next&&<button className="ear-next-hint" onClick={()=>reveal(next.key)}>Нужна подсказка →</button>}
  </section>
  <div className="ear-guidance" aria-live="polite">
   {visible.map(({key,hint,part},i)=><HintBlock key={key} blockId={'ear-hint-'+key} number={i+1} hint={hint}
    part={part} showPart={part.id!==lesson.parts[0].id} score={score}
    tuning={lesson.tuning_midi} ticks={lesson.ticks_per_quarter} bpm={score.bpm} examples={examples}/>)}
  </div>
  {visible.length>0&&next&&<button className="ear-next-hint" onClick={()=>reveal(next.key)}>Нужна ещё подсказка →</button>}
  <section className="ear-tab-reveal">
   {tabFor===lesson.id?<><h3>Табулатура для проверки</h3>
    <ScoreTabOverview fragment={score} position={0} seek={()=>{}} bounds={[]} active={false}/></>:
    <button className="ear-next-hint" onClick={()=>setTabFor(lesson.id)}>Я попробовал — показать табулатуру</button>}
  </section>
  <section className="ear-lesson-finish">
   {current.done?<p className="ear-done" role="status">✓ Фрагмент завершён</p>:
    assessing?<><h3>Сравни свою попытку</h3><p>Отметь то, что уже получается.</p>
     {lesson.self_assessment.map((a,i)=><label key={a}><input type="checkbox" checked={current.assessment.includes(i)}
      onChange={e=>save({...current,assessment:e.target.checked?[...current.assessment,i]:current.assessment.filter(x=>x!==i)})}/>{a}</label>)}
     <button className="start-button" disabled={!current.assessment.length} onClick={finish}>Завершить фрагмент</button>
    </>:<button className="start-button" onClick={()=>setAssessing(true)}>У меня получилось</button>}
   <button onClick={()=>{examples.stop();onPractice(lesson.id);}}>К практике →</button>
   {current.done&&group&&groupIndex<group.items.length-1&&
    <button onClick={()=>choose(group.items[groupIndex+1].id)}>Следующий фрагмент →</button>}
  </section>
 </div>;
}

function HintBlock({number,hint,blockId,part,showPart,score,tuning,ticks,bpm,examples}:{
 number:number;hint:EarHint;blockId:string;part:EarPart;showPart:boolean;score:ScoreFragment;
 tuning:number[];ticks:number;bpm:number;examples:ReturnType<typeof useEarExample>
}) {
 const pitches=hintPitches(hint);
 const theory=hint.theory??(hint.type==='ANCHOR_NOTE'&&pitches.length?{
  title:'Название звука',explanation:'Этот звук называется '+solfege[pitches[0]%12]+' ('+earNoteName(pitches[0])+'). На грифе одну высоту можно найти в разных местах.'
 }:undefined);
 return <section className="ear-guidance-block" id={blockId}>
  <span className="micro">{String(number).padStart(2,'0')} / ПОДСКАЗКА</span>
  <h3>{hint.title}</h3>
  {showPart&&<div className="ear-part-context"><span>Часть · {part.title}</span>
   <button onClick={()=>examples.playScoreRange(score,part.start_tick,part.end_tick)}>▶ Послушать часть · синтез</button></div>}
  <p>{hint.explanation.replace('направление в GP3 не указано','направление в партитуре не отмечено')}</p>
  {hint.type!=='LISTENING_FOCUS'&&<EarHintIllustration key={hint.id} hint={hint} tuning={tuning}
   ticksPerQuarter={ticks} bpm={bpm} examples={examples}/>}
  <p className="ear-hint-action">{hint.action}</p>
  {theory&&<details className="ear-theory"><summary>Немного сольфеджио · {theory.title}</summary>
   <p>{theory.explanation}</p>
   {!!pitches.length&&<details><summary>Посмотреть в нотах</summary><EarNotation notes={pitches.slice(0,8)}/></details>}
  </details>}
 </section>;
}
