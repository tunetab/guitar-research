import {useEffect,useMemo,useState} from 'react';
import {Link,useParams,useNavigate} from 'react-router-dom';
import {Header,StageRail} from './product/Studio';
import {productSections} from './product/lesson';
import {ExploreMap,type Explore} from './product/ExploreMap';
import './product/light-lesson.css';
import {buildFragmentLesson,type RawCatalogFragment} from './product/fragmentLesson';
import {type MapSection,type Part,type Pattern} from './product/CompositionMap';
import {PracticeStudio} from './product/PracticeStudio';
import {EarWorkspace,earDirection,type Loaded} from './product/EarWorkspace';
import {ImprovisationWorkspace,type ImprovisationData,type Tools} from './product/ImprovisationWorkspace';
import {BackingTrackWorkspace} from './product/BackingTrackWorkspace';

type Stage='explore'|'ear'|'practice'|'improvisation';
type Screen=Stage|'ai-jam'|'backing-track';
type Activity={fragment_id:string;explanation:string;action:string;hints:string[]};
type Fragment={id:string;title:string;track_id:string;start_measure:number;role:string};
type Lesson={metadata:{title:string;artist:string};selection:{summary:string;fragments:Fragment[]};
 workshop:Fragment[];coverage:{track_id:string;measure:number;kind:string;fragment_id:string|null}[];
 stages:Record<Stage,{introduction:string;activities:Activity[]}>};
type ScoreMap={duration:number;axis:{measure:number;tick:number}[];parts:Part[];patterns:(Pattern&{fragment_id:string})[];sections:MapSection[]};
type Data={explore_ui:Explore;improv_ui:ImprovisationData;map:ScoreMap;ear_ui?:{fragments:Loaded['lessons']};lesson:Lesson;previews:Record<string,RawCatalogFragment>;musical_analysis:Record<string,Tools>};
const stages:Screen[]=productSections.map(s=>s.id);
const labels:Record<Screen,string>={...Object.fromEntries(productSections.map(s=>[s.id,s.label])) as Record<Exclude<Screen,'backing-track'>,string>,'backing-track':'Backing Track'};

export function GeneratedLesson(){
 const params=useParams();
 const id=params.lessonId??params.id;
 const navigate=useNavigate();
 const requested=params.stage as Screen|undefined;
 const [data,setData]=useState<Data|null>(null),[error,setError]=useState(false);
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
  return {lessons,scores,directions:Object.fromEntries(fragments.map(f=>[f.id,earDirection(data.previews[f.id]?.role)])),titles:Object.fromEntries(fragments.map(f=>[f.id,data.explore_ui.fragments.find(x=>x.id===f.id)?.title??f.title])),
   original:Object.fromEntries(fragments.map(f=>[f.id,!!data.explore_ui.fragments.find(x=>x.id===f.id)?.original_audio]))};
 },[data,scores]);
 if(error)return <main className="studio-width"><p role="alert">Урок недоступен.</p><Link to="/generated">К урокам</Link></main>;
 if(!data)return <p role="status">Загружаем урок…</p>;
 const lesson=data.lesson;
 const section=productSections.find(s=>s.id===stage);
 function changeStage(next:Screen){setStage(next);if(params.lessonId)navigate('/lessons/'+encodeURIComponent(id??'')+'/'+next);if(next!=='improvisation'&&next!=='backing-track'&&next!=='ai-jam'&&!lesson.selection.fragments.some(f=>f.id===fragment))setFragment(lesson.selection.fragments[0]?.id??'');}
 if(stage==='explore')return <div className="studio"><Header/>
  <main className="studio-width learning-layout">
   <StageRail id={stage} progress={{done:[],current:stage,fragment}} available={stages}
    go={next=>{if(stages.includes(next as Screen))changeStage(next as Screen);}}/>
   <article className="stage-content">
    <div className="stage-breadcrumb"><Link to="/">К композициям</Link><span> / </span>{lesson.metadata.title} · Режим 1 из 5</div>
    <div className="stage-intro"><span className="micro">{section?.kicker}</span>
     <h1>{section?.title}</h1>
     <p className="stage-goal">{section?.description}</p></div>
    <div className="light-lesson">
     <ExploreMap key={id} provided={data.explore_ui} providedScores={scores}
      learningIds={lesson.selection.fragments.map(f=>f.id)}
      recordingSrc={'/api/generated/'+encodeURIComponent(id??'')+'/audio'}
      previewEndpoint={'/api/generated/'+encodeURIComponent(id??'')+'/score-preview'}
      openFragment={(fid,mode)=>{setFragment(fid);changeStage(mode==='EAR'?'ear':'practice');}}/>
    </div>
    <div className="ready-line"><button className="start-button" onClick={()=>changeStage('ear')}>Начать подбор на слух →</button></div>
   </article>
  </main></div>;
 return <div className="studio"><Header/><main className="studio-width learning-layout">
  <StageRail id={stage} progress={{done:[],current:stage,fragment}} available={stages}
   go={next=>{if(stages.includes(next as Screen))changeStage(next as Screen);}}/>
  <article className="stage-content">
   <div className="stage-breadcrumb"><Link to="/">К композициям</Link><span> / </span>{lesson.metadata.title}</div>
   <div className="stage-intro"><span className="micro">{String(stages.indexOf(stage)+1).padStart(2,'0')} / {labels[stage]}</span>
    <h1>{section?.title??labels[stage]}</h1><p className="stage-goal">{section?.description??lesson.metadata.title+' · '+lesson.metadata.artist}</p></div>
   <div className={stage==='ear'||stage==='practice'?'light-lesson':''}>
    {stage!=='backing-track'&&stage!=='ai-jam'&&stage!=='improvisation'&&lesson.stages[stage].introduction&&<p>{lesson.stages[stage].introduction}</p>}
   {stage==='ear'&&earData&&<EarWorkspace selected={fragment} select={setFragment} provided={earData}
   onCompletion={()=>{}} onPractice={fid=>{setFragment(fid);changeStage('practice');}}/>}
  {stage==='practice'&&scores[fragment]&&<PracticeStudio fragment={scores[fragment]}
   fragments={lesson.selection.fragments.map(f=>scores[f.id])} select={setFragment}/>}
  {stage==='improvisation'&&<ImprovisationWorkspace key={id} lessonId={id} provided={data.improv_ui} onPractice={fid=>{setFragment(fid);changeStage('practice');}}/>}
  {stage==='ai-jam'&&<section className="work-surface"><p>AI Jam находится в разработке. Музыкальный диалог пока недоступен.</p></section>}
  {stage==='backing-track'&&<BackingTrackWorkspace onNavigate={changeStage}/>}
  {(stage==='practice'||stage==='improvisation')&&<details className="backing-tool"><summary>Backing Track · инструмент сопровождения</summary>
   <BackingTrackWorkspace onNavigate={changeStage}/></details>}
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
