import {useEffect, useState} from 'react';
import {Link} from 'react-router-dom';
import {GuitarPracticePlayer} from './GuitarPracticePlayer';
import {ScorePractice} from './ScorePractice';
import {buildFragmentLesson, type RawCatalogFragment} from './fragmentLesson';
import type {ScoreFragment} from './fragmentTypes';
import {requestFullTrack} from './playback';

type Section = 'ear'|'practice'|'improvisation'|'ai-jam';
export const fragmentIds = ['riff','rhythm','solo-a','solo-b'];
export function FullTrackPlayer(){
  return <section className="work-surface track-listen">
    <span className="micro">ПРЕДОСТАВЛЕННЫЙ MP3</span><h3>Living Loving Maid · Led Zeppelin</h3>
    <p>Прослушай предоставленный файл целиком. Гитарные партии для занятий доступны в карточках ниже.</p>
    <button className="small-action" onClick={requestFullTrack}>▶ Слушать полную запись</button>
  </section>;
}
function Picker({fragments, selected, select, blind=false}:{fragments:ScoreFragment[];selected:string;select:(id:string)=>void;blind?:boolean}) {
  return <div className="fragment-picker"><span className="micro">ОБЩИЙ МАТЕРИАЛ УРОКА</span>
    <div className="segmented">{fragments.map((f,i)=><button key={f.id} className={selected===f.id?'selected':''}
      onClick={()=>select(f.id)}> {blind?'Фрагмент '+(i+1):f.title}</button>)}</div></div>;
}
function EarWork({fragment}:{fragment:ScoreFragment}) {
  const [step,setStep]=useState(0);
  const [attempt,setAttempt]=useState(false);
  const [solution,setSolution]=useState(false);
  return <>
    <ScorePractice fragment={fragment}/>
    <section className="work-surface">
      <span className="micro">СНАЧАЛА ПОПЫТКА</span><h3>Подбери на слух</h3>
      <p>Послушай фразу, останови пример и пропой первую высоту. Найди её на одной струне. Затем сравни движение следующего звука и хлопни атаки.</p>
      <label className="self-check"><input type="checkbox" checked={attempt} onChange={e=>setAttempt(e.target.checked)}/>Я сделал попытку</label>
      <div className="help-actions"><button disabled={step>=fragment.hints.length} onClick={()=>setStep(s=>s+1)}>Следующая подсказка</button>
        <button onClick={()=>{setStep(0);setSolution(false);setAttempt(false);}}>Начать заново</button></div>
      {fragment.hints.slice(0,step).map(h=><p key={h.label}><b>{h.label}.</b> {h.text}</p>)}
      {step>0&&<button className="small-action" onClick={()=>setSolution(!solution)}>{solution?'Скрыть решение':'Показать решение'}</button>}
      {solution&&<details><summary>Позиции по событиям</summary><p className="event-guide">{fragment.solution}</p></details>}
      <p><Link className="small-action" to="/learn/practice">Перейти к разбору этой фразы →</Link></p>
    </section>
  </>;
}
function PracticeWork({fragment}:{fragment:ScoreFragment}) {
  const [mode,setMode]=useState<'wait'|'learning'|'performance'>('wait');
  return <>
    <p className="source-audio-note">Гитарная модель извлекается из GP3. Предоставленный MP3 совпадает с барабанной подложкой, поэтому оригинальная гитарная запись фрагмента недоступна.</p>
    <div className="segmented" aria-label="Режим тренировки">{(['wait','learning','performance'] as const).map(m=><button key={m} className={mode===m?'selected':''} onClick={()=>setMode(m)}>{m==='wait'?'Wait Mode':m==='learning'?'Learning Mode':'Performance Mode'}</button>)}</div>
    <GuitarPracticePlayer key={fragment.id} fragment={fragment} mode={mode}/>
    <section className="work-surface">
    <span className="micro">РЕКОМЕНДАЦИИ · GP3</span><h3>Исполнительские детали</h3>
    <p>{fragment.source}</p>
    <p><b>Учебная рекомендация.</b> {fragment.fingering}</p>
    <ol>{fragment.practice.steps.map(s=><li key={s}>{s}</li>)}</ol>
    {fragment.techniques.map(t=><p key={t.name}><b>{t.name}.</b> {t.sourceFact} {t.practice}</p>)}
    <details><summary>Проверить позиции по событиям</summary><p className="event-guide">{fragment.solution}</p></details>
  </section></>;
}
function ImprovWork({fragment,fragments}:{fragment:ScoreFragment;fragments:ScoreFragment[]}) {
  const others=fragments.filter(f=>f.id!==fragment.id);
  const sameTrack=others.filter(f=>f.trackId===fragment.trackId);
  const choices=sameTrack.length?sameTrack:others;
  const preferred=choices.find(f=>f.trackId===fragment.trackId)??choices[0];
  const [secondId,setSecondId]=useState(preferred?.id??'');
  const second=choices.find(f=>f.id===secondId)??preferred;
  return <><label className="second-phrase">Вторая знакомая фраза
    <select value={second?.id??''} onChange={e=>setSecondId(e.target.value)}>
      {choices.map(f=><option key={f.id} value={f.id}>{f.title}</option>)}
    </select>
    </label>
    <GuitarPracticePlayer key={fragment.id+'-'+(second?.id??'')} fragment={fragment} secondFragment={second} mode="improv"/>
    <section className="work-surface"><span className="micro">ЗАДАЧА</span><h3>Измени окончание</h3>
      <p><b>Первая фраза.</b> {fragment.improvisation.constraint}</p>
      {second&&<p><b>Вторая фраза.</b> {second.improvisation.constraint}</p>}
      <p>В каждом свободном участке используй высоты предшествующей фразы. Измени ритм или окончание и оставь паузу. Следи за курсором, музыка продолжается.</p>
      {([fragment,second].filter((f):f is ScoreFragment=>!!f)).some(f=>!(f.accompanimentEvents??[]).some(e=>e.notes.length))&&
        <p>Для участка без сопровождения используется учебный цикл другой выбранной фразы. Совпадение гармонии с записью не подтверждено.</p>}
      <p><b>Проверка.</b> {fragment.improvisation.success}</p>
    </section></>;
}
export function FragmentWorkspace({section,selected,select}:{section:Section;selected:string;select:(id:string)=>void}) {
  const [fragments,setFragments]=useState<ScoreFragment[]|null>(null);
  const [error,setError]=useState(false);
  const [retry,setRetry]=useState(0);
  useEffect(()=>{
    const controller=new AbortController();
    fetch('/api/learning/catalog',{signal:controller.signal})
      .then(r=>{if(!r.ok)throw Error('catalog');return r.json() as Promise<{fragments:RawCatalogFragment[]}>;})
      .then(c=>{const f=c.fragments.map(buildFragmentLesson);if(!f.length)throw Error('empty');setFragments(f);setError(false);})
      .catch(()=>{if(!controller.signal.aborted)setError(true);});
    return ()=>controller.abort();
  },[retry]);
  if(section==='ai-jam')return <section className="work-surface"><span className="micro">AI JAM</span><h3>В разработке</h3><p>Музыкальный диалог пока отложен. Продолжи работу с фразой в Improvisation.</p></section>;
  if(error)return <section className="work-surface" role="status"><p>Каталог фрагментов недоступен. Проверь локальный backend и подготовленный workspace.</p><button onClick={()=>{setError(false);setRetry(n=>n+1);}}>Повторить</button></section>;
  if(!fragments)return <p role="status">Загружаем музыкальные фрагменты…</p>;
  const fragment=fragments.find(f=>f.id===selected)??fragments[0];
  return <><Picker fragments={fragments} selected={fragment.id} select={select} blind={section==='ear'}/>
    <div key={fragment.id+'-'+section}>
      {section==='ear'&&<EarWork fragment={fragment}/>}
      {section==='practice'&&<PracticeWork fragment={fragment}/>}
      {section==='improvisation'&&<ImprovWork fragment={fragment} fragments={fragments}/>}
    </div></>;
}
