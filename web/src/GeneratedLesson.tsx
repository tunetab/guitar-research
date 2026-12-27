import {useEffect,useMemo,useState} from 'react';
import {Link,useParams,useNavigate} from 'react-router-dom';
import {Header,StageRail} from './product/Studio';
import './product/light-lesson.css';
import {buildFragmentLesson,type RawCatalogFragment} from './product/fragmentLesson';
import {FragmentAudioPlayer} from './product/FragmentAudioPlayer';
import {CompositionMap,type MapSelection,type MapSection,type Part,type Pattern} from './product/CompositionMap';
import {PracticeStudio} from './product/PracticeStudio';
import {EarWorkspace,type Loaded} from './product/EarWorkspace';
import {ImprovisationWorkspace,type ImprovisationData,type Tools} from './product/ImprovisationWorkspace';
import {BackingTrackWorkspace} from './product/BackingTrackWorkspace';

type Stage='explore'|'ear'|'practice'|'improvisation';
type Screen=Stage|'backing-track';
type Activity={fragment_id:string;explanation:string;action:string;hints:string[]};
type Fragment={id:string;title:string;track_id:string;start_measure:number;role:string};
type Lesson={metadata:{title:string;artist:string};selection:{summary:string;fragments:Fragment[]};
 workshop:Fragment[];coverage:{track_id:string;measure:number;kind:string;fragment_id:string|null}[];
 stages:Record<Stage,{introduction:string;activities:Activity[]}>};
type ScoreMap={duration:number;axis:{measure:number;tick:number}[];parts:Part[];patterns:(Pattern&{fragment_id:string})[];sections:MapSection[]};
type Data={improv_ui:ImprovisationData;map:ScoreMap;ear_ui?:{fragments:Loaded['lessons']};lesson:Lesson;previews:Record<string,RawCatalogFragment>;musical_analysis:Record<string,Tools>};
const stages:Screen[]=['explore','ear','practice','improvisation','backing-track'];
const labels:Record<Screen,string>={'backing-track':'Backing Track',explore:'Explore',ear:'Ear',practice:'Practice',improvisation:'Improvisation'};

export function GeneratedLesson(){
 const params=useParams();
 const id=params.lessonId??params.id;
 const navigate=useNavigate();
 const requested=params.stage as Screen|undefined;
 const [data,setData]=useState<Data|null>(null),[error,setError]=useState(false);
 const [mapSelection,setMapSelection]=useState<MapSelection|null>({kind:'section',id:'score'});
 const [stage,setStage]=useState<Screen>(requested&&stages.includes(requested)?requested:'explore'),[fragment,setFragment]=useState('');
 useEffect(()=>{
  const c=new AbortController();
  setData(null);setError(false);
  fetch('/api/generated/'+encodeURIComponent(id??''),{signal:c.signal})
   .then(r=>{if(!r.ok)throw Error();return r.json() as Promise<Data>;})
   .then(d=>{setData(d);setFragment(d.lesson.selection.fragments[0]?.id??'');setError(false);})
   .catch(()=>{if(!c.signal.aborted)setError(true);});
  return ()=>c.abort();
 },[id]);
 useEffect(()=>{setStage(requested&&stages.includes(requested)?requested:'explore');},[requested]);
 const scores=useMemo(()=>Object.fromEntries(Object.entries(data?.previews??{}).map(([key,raw])=>[key,buildFragmentLesson(raw)])),[data]);
 const earData=useMemo<Loaded|undefined>(()=>{
  if(!data)return;
  const fragments=data.lesson.selection.fragments;
  const lessons=data.ear_ui?.fragments??fragments.map(f=>{
   const raw=data.previews[f.id], activity=data.lesson.stages.ear.activities.find(a=>a.fragment_id===f.id)!;
   return {id:f.id,objective:activity.explanation,instruction:activity.action,
    self_assessment:['Я сравнил свою попытку с примером и нашёл опорные звуки.'],
    tuning_midi:data.musical_analysis[f.id].tuning,duration_ticks:raw.duration_ticks??0,
    ticks_per_quarter:raw.ticks_per_quarter,parts:[{id:'whole',title:f.title,start_tick:0,
     end_tick:raw.duration_ticks??0,instruction:activity.action,hints:activity.hints.map((text,i)=>({
      id:String(i),type:'LISTENING_FOCUS',title:'Подсказка '+(i+1),explanation:text,action:'Сравни с примером.'
     }))}]};
  });
  return {lessons,scores,titles:Object.fromEntries(fragments.map(f=>[f.id,f.title])),
   original:Object.fromEntries(fragments.map(f=>[f.id,false]))};
 },[data,scores]);
 if(error)return <main className="studio-width"><p role="alert">Урок недоступен.</p><Link to="/generated">К урокам</Link></main>;
 if(!data)return <p role="status">Загружаем урок…</p>;
 const lesson=data.lesson, raw=data.previews[fragment], activity=stage==='backing-track'?undefined:lesson.stages[stage].activities.find(a=>a.fragment_id===fragment);
 const material=stage==='improvisation'?[...lesson.selection.fragments,...lesson.workshop]:lesson.selection.fragments;
 function changeStage(next:Screen){setStage(next);if(params.lessonId)navigate('/lessons/'+encodeURIComponent(id??'')+'/'+next);if(next!=='improvisation'&&next!=='backing-track'&&!lesson.selection.fragments.some(f=>f.id===fragment))setFragment(lesson.selection.fragments[0]?.id??'');}
 return <div className="studio"><Header/><main className="studio-width learning-layout">
  <StageRail id={stage} progress={{done:[],current:stage,fragment}} available={stages}
   go={next=>{if(stages.includes(next as Screen))changeStage(next as Screen);}}/>
  <article className="stage-content">
   <div className="stage-breadcrumb"><Link to="/">К композициям</Link><span> / </span>{lesson.metadata.title}</div>
   <div className="stage-intro"><span className="micro">{String(stages.indexOf(stage)+1).padStart(2,'0')} / {labels[stage]}</span>
    <h1>{labels[stage]}</h1><p className="stage-goal">{lesson.metadata.title} · {lesson.metadata.artist}</p></div>
   <div className={stage==='explore'||stage==='ear'||stage==='practice'?'light-lesson':''}>
    {stage!=='backing-track'&&<p>{lesson.stages[stage].introduction}</p>}
   {stage==='explore'&&<section className="track-listen">
    <h2>Оригинальная запись</h2>
    <audio controls preload="metadata" src={'/api/generated/'+encodeURIComponent(id??'')+'/audio'}/>
   </section>}
  {stage==='ear'&&earData&&<EarWorkspace selected={fragment} select={setFragment} provided={earData}
   onCompletion={()=>{}} onPractice={fid=>{setFragment(fid);changeStage('practice');}}/>}
  {stage==='practice'&&scores[fragment]&&<PracticeStudio fragment={scores[fragment]}
   fragments={lesson.selection.fragments.map(f=>scores[f.id])} select={setFragment}/>}
  {stage==='improvisation'&&<ImprovisationWorkspace key={id} lessonId={id} provided={data.improv_ui} onPractice={fid=>{setFragment(fid);changeStage('practice');}}/>}
  {stage==='backing-track'&&<BackingTrackWorkspace onNavigate={changeStage}/>}
  {stage==='explore'&&<>
   <h2>Карта композиции</h2>
   <CompositionMap {...data.map} selection={mapSelection} select={value=>{
    setMapSelection(value);
    if(value.kind==='fragment')setFragment(value.id);
    if(value.kind==='pattern'){
     const pattern=data.map.patterns.find(p=>p.id===value.id);
     if(pattern)setFragment(pattern.fragment_id);
    }
   }} recordingAvailable={false} showRecording={false}
    fragments={lesson.selection.fragments.map(f=>({id:f.id,title:f.title,map_label:f.title,
     learning_role:'EXACT_REPRODUCTION',guitar_part_ids:[f.track_id],
     occurrences:(data.map.parts.find(p=>p.id===f.track_id)?.occurrences??[])
      .filter(o=>data.map.patterns.some(p=>p.id===o.pattern_id&&p.fragment_id===f.id))}))}/>
   <div className="explore-curriculum">{lesson.selection.fragments.map(f=><article className="curriculum-card" key={f.id}>
    <h3>{f.title}</h3>
    <p>{lesson.stages[stage].activities.find(a=>a.fragment_id===f.id)?.explanation}</p>
    <p>{lesson.stages[stage].activities.find(a=>a.fragment_id===f.id)?.action}</p><button onClick={()=>{setFragment(f.id);setMapSelection({kind:'fragment',id:f.id,occurrence:0});}}>Выбрать</button>
    <button onClick={()=>{setFragment(f.id);changeStage('practice');}}>К практике →</button>
   </article>)}</div>
   {activity&&<section className="work-surface"><h3>{material.find(f=>f.id===fragment)?.title}</h3>
    <p>{activity.explanation}</p><p>{activity.action}</p>
    {raw&&<FragmentAudioPlayer key={raw.id} fragment={scores[raw.id]} originalAvailable={false} showSpeed/>}
   </section>}
  </>}

   </div>
   <div className="stage-nav">{stages.map(s=><button key={s} onClick={()=>changeStage(s)} disabled={stage===s}>{labels[s]} →</button>)}</div>
  </article>
 </main></div>;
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
