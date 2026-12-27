import {useEffect,useMemo,useState} from 'react';
import {Link,useParams} from 'react-router-dom';
import {buildFragmentLesson,type RawCatalogFragment} from './product/fragmentLesson';
import {FragmentAudioPlayer} from './product/FragmentAudioPlayer';
import {ScoreTabOverview} from './product/ScrollingTablature';
import {useGuitarTransport} from './product/useGuitarTransport';
import {PlaybackControls} from './product/PlaybackControls';
import {SelectedTools,type Component,type Tools} from './product/ImprovisationWorkspace';

type Stage='explore'|'ear'|'practice'|'improvisation';
type Activity={fragment_id:string;explanation:string;action:string;hints:string[]};
type Fragment={id:string;title:string;track_id:string;start_measure:number;role:string};
type Lesson={metadata:{title:string;artist:string};selection:{summary:string;fragments:Fragment[]};
 workshop:Fragment[];coverage:{track_id:string;measure:number;kind:string;fragment_id:string|null}[];
 stages:Record<Stage,{introduction:string;activities:Activity[]}>};
type Data={lesson:Lesson;previews:Record<string,RawCatalogFragment>;musical_analysis:Record<string,Tools>};
const stages:Stage[]=['explore','ear','practice','improvisation'];
const labels:Record<Stage,string>={explore:'Explore',ear:'Ear',practice:'Practice',improvisation:'Improvisation'};

function PracticePreview({raw,analysis}:{raw:RawCatalogFragment;analysis:Tools}){
 const score=useMemo(()=>buildFragmentLesson(raw),[raw]);
 const transport=useGuitarTransport(score,'learning',undefined,true,true);
 const seconds=60/transport.tempo/score.ticksPerQuarter;
 return <>
  <ScoreTabOverview fragment={score} position={transport.position.tick} seek={transport.seek} bounds={analysis.bars}/>
  <PlaybackControls playing={transport.playing} position={transport.position.tick*seconds}
   duration={transport.timeline.length*seconds} onToggle={()=>transport.playing?transport.pause():transport.play()}
   onSeek={s=>transport.seek(s/seconds)} loop={transport.loop} onLoop={()=>transport.setLoop(!transport.loop)}
   speed={transport.tempo/score.bpm} onSpeed={s=>transport.setTempo(Math.round(score.bpm*s))}/>
 </>;
}

function EarHints({hints}:{hints:string[]}){
 const [count,setCount]=useState(0);
 return <div><button disabled={count>=hints.length} onClick={()=>setCount(count+1)}>Следующая подсказка</button>
  {hints.slice(0,count).map((hint,i)=><p key={i}>{i+1}. {hint}</p>)}</div>;
}

export function GeneratedLesson(){
 const {id}=useParams();
 const [data,setData]=useState<Data|null>(null),[error,setError]=useState(false);
 const [stage,setStage]=useState<Stage>('explore'),[fragment,setFragment]=useState('');
 useEffect(()=>{
  const c=new AbortController();
  fetch('/api/generated/'+encodeURIComponent(id??''),{signal:c.signal})
   .then(r=>{if(!r.ok)throw Error();return r.json() as Promise<Data>;})
   .then(d=>{setData(d);setFragment(d.lesson.selection.fragments[0]?.id??'');setError(false);})
   .catch(()=>{if(!c.signal.aborted)setError(true);});
  return ()=>c.abort();
 },[id]);
 if(error)return <main className="studio-width"><p role="alert">Урок недоступен.</p><Link to="/generated">К урокам</Link></main>;
 if(!data)return <p role="status">Загружаем урок…</p>;
 const lesson=data.lesson, raw=data.previews[fragment], activity=lesson.stages[stage].activities.find(a=>a.fragment_id===fragment);
 const material=stage==='improvisation'?[...lesson.selection.fragments,...lesson.workshop]:lesson.selection.fragments;
 function changeStage(next:Stage){setStage(next);if(next!=='improvisation'&&!lesson.selection.fragments.some(f=>f.id===fragment))setFragment(lesson.selection.fragments[0]?.id??'');}
 return <main className="studio-width generated-lesson">
  <Link to="/generated">← Все уроки</Link>
  <h1>{lesson.metadata.title}</h1><p>{lesson.metadata.artist}</p><p>{lesson.selection.summary}</p>
  <nav className="help-actions">{stages.map(s=><button key={s} aria-pressed={stage===s} onClick={()=>changeStage(s)}>{labels[s]}</button>)}</nav>
  <h2>{labels[stage]}</h2><p>{lesson.stages[stage].introduction}</p>
  <div className="help-actions">{material.map(f=><button key={f.id} aria-pressed={fragment===f.id}
   onClick={()=>setFragment(f.id)}>{f.title}</button>)}</div>
  {(stage==='explore'||stage==='improvisation')&&<details><summary>Карта материала по тактам</summary>
   {[...new Set(lesson.coverage.map(c=>c.track_id))].map(t=><div key={t}><strong>Дорожка {t}</strong>
    <div className="help-actions">{lesson.coverage.filter(c=>c.track_id===t).map(c=><button key={c.measure}
     disabled={!c.fragment_id} onClick={()=>{if(c.fragment_id){setFragment(c.fragment_id);if(lesson.workshop.some(f=>f.id===c.fragment_id))setStage('improvisation');}}}>
     {c.measure} · {c.kind==='rest'?'пауза':c.kind==='repeat'?'повтор':c.kind==='new'?'новый':'разбор'}</button>)}</div></div>)}
  </details>}
  {activity&&<section className="work-surface"><p>{activity.explanation}</p><p>{activity.action}</p>
   {raw&&stage==='practice'&&<PracticePreview key={raw.id} raw={raw} analysis={data.musical_analysis[fragment]}/>}
   {raw&&stage!=='practice'&&<FragmentAudioPlayer key={raw.id} fragment={buildFragmentLesson(raw)} originalAvailable={false} showSpeed/>}
   {stage==='ear'&&<EarHints key={fragment} hints={activity.hints}/>}
   {raw&&stage==='improvisation'&&<SelectedTools a={data.musical_analysis[fragment]}
    tpq={raw.ticks_per_quarter} tempo={raw.tempo_bpm}
    components={(['positions','chords','rhythm','technique','theory'] as Component[])
     .filter(c=>c!=='chords'||raw.role!=='melody')}/>}
  </section>}
  <p>Синтез по партитуре. Синхронизация с оригиналом не подтверждена.</p>
  <audio controls preload="none" src={'/api/generated/'+encodeURIComponent(id??'')+'/audio'}/>
 </main>;
}

export function GeneratedIndex(){
 const [items,setItems]=useState<{id:string;metadata:{title:string;artist:string}}[]>([]);
 const [error,setError]=useState(false);
 useEffect(()=>{const c=new AbortController();fetch('/api/generated',{signal:c.signal})
  .then(r=>{if(!r.ok)throw Error();return r.json();}).then(setItems)
  .catch(()=>{if(!c.signal.aborted)setError(true);});return ()=>c.abort();},[]);
 return <main className="studio-width"><h1>Сгенерированные уроки</h1>
  {error&&<p role="alert">Список недоступен.</p>}
  {items.map(i=><p key={i.id}><Link to={'/generated/'+encodeURIComponent(i.id)}>{i.metadata.artist} · {i.metadata.title}</Link></p>)}
  <Link to="/">← Guitar Lab</Link></main>;
}
