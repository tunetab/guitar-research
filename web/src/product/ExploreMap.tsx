import {useEffect, useState} from 'react';
import {Link} from 'react-router-dom';
import {buildFragmentLesson, type RawCatalogFragment} from './fragmentLesson';
import {FragmentAudioPlayer} from './FragmentAudioPlayer';
import type {ScoreFragment} from './fragmentTypes';
import {CompositionMap, type MapSelection, type Part, type Pattern} from './CompositionMap';
import './explore-polish.css';

type Section = {id:string;title:string;start_tick:number;end_tick:number;description:string;display_on_map?:boolean};
type Occurrence = {start_tick:number;end_tick:number;audio_range:null};
type Fragment = {id:string;title:string;map_label:string;role:string;learning_role:string;section_ids:string[];guitar_part_ids:string[];occurrences:Occurrence[];objectives:string[];selection_reason:string;explanation:string;listening_guidance:string;audio_asset:{status:string;source_track_id:string};original_audio?:{start_seconds:number;end_seconds:number}|null};
type Explore = {
  schema_version:string;song:{title:string;artist:string};alignment:{status:string;reason:string};
  recording:{available:boolean;matches_backing:boolean;mix_verified:boolean};
  score_duration_ticks:number;score_axis:{measure:number;tick:number}[];sections:Section[];guitar_parts:Part[];musical_patterns?:Pattern[];
  fragments:Fragment[];explore:{introduction:string;learning_goals:string[];summary:string};
  curriculum:{exercises:{id:string;fragment_id:string;mode:string;required:boolean;order:number}[]};
};

function ScorePreview({start,end,track}:{start:number;end:number;track:string}) {
 const selected=track;
 const [score,setScore]=useState<ScoreFragment|null>(null);
 const [error,setError]=useState(false);
 const [loading,setLoading]=useState(true);
 const [retry,setRetry]=useState(0);
 useEffect(()=>{
  const controller=new AbortController();
  setLoading(true);
  fetch('/api/learning/explore-preview?'+new URLSearchParams({
   track_id:selected,start_tick:String(start),end_tick:String(end)
  }),{signal:controller.signal})
   .then(r=>{if(!r.ok)throw Error('preview');return r.json() as Promise<RawCatalogFragment>;})
   .then(raw=>{if(!controller.signal.aborted){setScore(raw.events.length?buildFragmentLesson(raw):null);setError(false);setLoading(false);}})
   .catch(()=>{if(!controller.signal.aborted){setError(true);setLoading(false);}});
  return ()=>controller.abort();
 },[selected,start,end,retry]);
 return <div className="explore-score-preview">
  {loading?<p role="status">Готовим синтез партии…</p>:error?<p role="status">Синтез недоступен. <button className="small-action" onClick={()=>{setError(false);setRetry(n=>n+1);}}>Повторить</button></p>:
   score?<FragmentAudioPlayer key={score.id} fragment={score} originalAvailable={false} showSpeed/>:
   <p role="status">Если в выбранной партии нет нот, синтезировать нечего. Попробуй другую гитару.</p>}
 </div>;
}

export function roleLabel(role:string) {
  if (/improv|импров/i.test(role)) return 'Импровизация';
  if (/exact|точн/i.test(role)) return 'Точное исполнение';
  if (/signature|character|характер/i.test(role)) return 'Характерная фраза';
  return role;
}
export function roleClass(role:string) {
  if (/improv|импров/i.test(role)) return 'improv';
  if (/exact|точн/i.test(role)) return 'exact';
  return 'signature';
}
export function modeLink(mode:string) {
  return /improv/i.test(mode)?'/learn/improvisation':/ear/i.test(mode)?'/learn/ear':'/learn/practice';
}
export function ExploreMap({openFragment}:{openFragment:(id:string,mode:string)=>void}) {
  const [data,setData]=useState<Explore|null>(null);
  const [scores,setScores]=useState<Record<string,ScoreFragment>>({});
  const [error,setError]=useState(false);
  const [retry,setRetry]=useState(0);
  const [selection,setSelection]=useState<MapSelection|null>(null);
  useEffect(()=>{
    const controller=new AbortController();
    async function load(){
      const a=await fetch('/api/learning/explore',{signal:controller.signal});
      if(!a.ok)throw Error('unavailable');
      const map=await a.json() as Explore;
      if(map.schema_version!=='explore-1'||!Array.isArray(map.sections)||!Array.isArray(map.fragments)||!(map.score_duration_ticks>0))throw Error('invalid');
      if(!controller.signal.aborted){
        setData(map);setError(false);
        setSelection(map.sections[0]?{kind:'section',id:map.sections[0].id}:null);
      }
      try {
        const response=await fetch('/api/learning/catalog',{signal:controller.signal});
        if(!response.ok)return;
        const catalog=await response.json() as {fragments:RawCatalogFragment[]};
        const lessons:Record<string,ScoreFragment>={};
        for(const f of catalog.fragments){try{lessons[f.id]=buildFragmentLesson(f);}catch{/* unavailable preview */}}
        if(!controller.signal.aborted)setScores(lessons);
      } catch {/* The map remains available without synthesis. */}
    }
    void load().catch(()=>{if(!controller.signal.aborted)setError(true);});
    return ()=>controller.abort();
  },[retry]);
  if(error)return <section className="work-surface" role="status"><p>Карта композиции сейчас недоступна.</p><button className="small-action" onClick={()=>{setError(false);setRetry(n=>n+1);}}>Повторить</button></section>;
  if(!data)return <p role="status">Загружаем карту композиции…</p>;
  const section=selection?.kind==='section'?data.sections.find(s=>s.id===selection.id):undefined;
  const fragment=selection?.kind==='fragment'?data.fragments.find(f=>f.id===selection.id):undefined;
  const occurrence=selection?.kind==='fragment'?fragment?.occurrences[selection.occurrence]:undefined;
  const pattern=selection?.kind==='pattern'?data.musical_patterns?.find(p=>p.id===selection.id):undefined;
  const part=selection&&(selection.kind==='pattern'||selection.kind==='state')?data.guitar_parts.find(p=>p.id===selection.part):undefined;
  const block=selection&&(selection.kind==='pattern'||selection.kind==='state')?part?.occurrences?.[selection.occurrence]:undefined;
  const related=block?data.fragments.filter(f=>f.guitar_part_ids.includes(part?.id??'')&&
    f.occurrences.some(o=>o.start_tick<block.end_tick&&block.start_tick<o.end_tick)):[];
  const exercises=[...data.curriculum.exercises].sort((a,b)=>a.order-b.order);
  return <>
    <section className="explore-intro">
      <h3>{data.song.title} · {data.song.artist}</h3><p>{data.explore.introduction}</p>

    </section>
    <section className="explore-map">
      <h3>Карта композиции</h3>
      <div className="map-legend"><span className="neutral">Ознакомление</span><span className="exact">Точное исполнение</span><span className="signature">Характерная фраза</span><span className="improv">Импровизация</span></div>
      <CompositionMap sections={data.sections} parts={data.guitar_parts} patterns={data.musical_patterns??[]} fragments={data.fragments}
        axis={data.score_axis??[]} duration={data.score_duration_ticks} selection={selection} select={setSelection}
        recordingAvailable={data.recording?.available??false}/>
      <p className="map-notice">Шкала записи и такты независимы до проверки синхронизации.</p>
      <div className="map-detail explore-detail" aria-live="polite">
        {section&&<><span className="micro">РАЗДЕЛ</span><h3>{section.title}</h3><p>{section.description}</p>
          <ScorePreview key={section.id} start={section.start_tick} end={section.end_tick} track="2"/></>}
        {block&&part&&<><span className="micro">{part.title}</span>
          <h3>{pattern?.label??(block.state==='rest'?'Пауза':'Нет данных')}</h3>
          <p>{block.state==='rest'?'В этом участке партитуры у партии нет нотных атак.':
            block.state==='unknown'?'Данных о звучании партии на этом участке нет.':
            pattern?.variation_of?'Сравни этот рисунок с близким повторяющимся рисунком. Связь вариации оценена по сходству нот и ритма.':
            'Сравни атаки и паузы этого рисунка с другими вхождениями под тем же названием.'}</p>
          <ScorePreview key={part.id+':'+block.start_tick} start={block.start_tick} end={block.end_tick} track={part.track_id??'2'}/>
          {related.length>0?<><p>Учебные фрагменты на этом участке</p>{related.map(f=>
            <a key={f.id} className="small-action" href={'#curriculum-'+f.id}>{f.title} ↓</a>)}</>:
          block.state==='pattern'&&<p>Отдельное упражнение для этого участка не выбрано.</p>}
        </>}
        {fragment&&<>
          <span className={`detail-role ${roleClass(fragment.learning_role)}`}>{roleLabel(fragment.learning_role)}</span>
          <h3>{fragment.title}</h3>
          <div className="detail-meta">{fragment.role}{occurrence&&selection?.kind==='fragment'&&
            <> · Вхождение {selection.occurrence+1} из {fragment.occurrences.length}</>}</div>
          <p>{fragment.listening_guidance}</p>
          {scores[fragment.id]&&fragment.audio_asset.status==='score_synthesis'&&
            <FragmentAudioPlayer key={fragment.id} fragment={scores[fragment.id]} originalAvailable={!!fragment.original_audio}/>}
          <a className="detail-link" href={'#curriculum-'+fragment.id}>К учебной карточке ↓</a>
        </>}
      </div>
    </section>
    <section className="explore-program"><h3>Что мы будем изучать</h3>
      <div className="explore-curriculum">
      {[...new Set(exercises.filter(e=>e.required).map(e=>e.fragment_id))].flatMap(id=>{
        const f=data.fragments.find(x=>x.id===id);return f?[f]:[];
      }).map((f,i)=>{
        const steps=exercises.filter(e=>e.required&&e.fragment_id===f.id);
        return <article className="curriculum-card" id={'curriculum-'+f.id} key={f.id}><span className="micro">ФРАГМЕНТ {String(i+1).padStart(2,'0')}</span>
          <h3>{f.title}</h3><p>{f.role} · {roleLabel(f.learning_role)}</p>
          <p>{f.explanation}</p><p><b>Почему изучаем.</b> {f.selection_reason}</p>
          <ul>{f.objectives.map(o=><li key={o}>{o}</li>)}</ul>
          {f.audio_asset.status==='score_synthesis'&&scores[f.id]&&<FragmentAudioPlayer key={f.id} fragment={scores[f.id]} originalAvailable={!!f.original_audio}/>}
          <div className="curriculum-links">{steps.map(e=><Link className="small-action" key={e.id} to={modeLink(e.mode)} onClick={()=>openFragment(f.id,e.mode)}>{/ear/i.test(e.mode)?'На слух':/improv/i.test(e.mode)?'Импровизация':'Практика'} →</Link>)}</div>
        </article>;
      })}</div>
    </section>

    <details className="explore-diagnostics"><summary>Диагностика карты</summary>
      <p>Координаты относятся к письменной партитуре. Повторы исполнения не развёрнуты. Рисунки сравниваются по записанным событиям внутри такта.</p>
      <p>{data.alignment.reason}</p>
      <p>{!data.recording?.available?'MP3 недоступен.':data.recording.matches_backing?'MP3 совпадает с файлом подложки. ':''}Полный микс не подтверждён.</p>
    </details>
  </>;
}
