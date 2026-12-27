import {useEffect,useRef,useState} from 'react';
import {Link, useNavigate, useLocation, Navigate} from 'react-router-dom';
import {productLesson as lesson, productSections} from './lesson';
import {Artwork} from './Artwork';
import {pedagogyLesson, exercises} from './pedagogy';
import {FragmentWorkspace, fragmentIds} from './FragmentWorkspace';
import {BottomPlayer} from './BottomPlayer';
import {ExploreMap} from './ExploreMap';
import {EarWorkspace} from './EarWorkspace';
import {PracticeLoader} from './PracticeLoader';
import {ImprovisationWorkspace} from './ImprovisationWorkspace';
import {BackingTrackWorkspace} from './BackingTrackWorkspace';
import {earStorageKey,isEarComplete,readEarProgress} from './earTypes';
import './light-lesson.css';
const orderedExercises=[...exercises.filter(e=>e.id.startsWith('gesture-')),...exercises.filter(e=>!e.id.startsWith('gesture-'))];

type Progress={done:string[];current:string;fragment:string;exercise?:string};
const storageKey='guitar-lab:learning:v2';
function migrateSection(id:string){return id==='ai-jam'?'backing-track':id;}
function read():Progress {
 try {const p=JSON.parse(localStorage.getItem(storageKey)||'{}') as Partial<Progress>;return {
  done:Array.isArray(p.done)?p.done.map(migrateSection).filter(x=>productSections.some(s=>s.id===x)&&(x!=='ear'||isEarComplete(readEarProgress(),fragmentIds))):[],
  current:productSections.some(s=>s.id===migrateSection(p.current??''))?migrateSection(p.current!):'explore',
  fragment:fragmentIds.includes(p.fragment??'')?p.fragment!:'riff',
  exercise:exercises.some(e=>e.id===p.exercise)?p.exercise:orderedExercises[0].id,
 };} catch{return {done:[],current:'explore',fragment:'riff'};}
}
function Header(){return <header className="studio-header"><Link to="/" className="studio-brand"><span className="brand-symbol">≋</span><span>Guitar Lab</span></Link><div className="header-right"><Link to="/learn/backing-track">Backing Track</Link>{import.meta.env.VITE_PUBLIC_DEMO!=='true'&&<Link to="/research" className="research-link">Research Lab ↗</Link>}</div></header>;}
function Landing({progress}:{progress:Progress}){
 return <main className="landing studio-width">
  <div className="landing-top"><span className="micro"><i/> ГИТАРНАЯ МАСТЕРСКАЯ</span><span className="edition">УРОК 01 / 01</span></div>
  <section className="album-hero"><div className="album-copy">
   <div className="hero-artist">LED ZEPPELIN <span> / </span> ПРАКТИЧЕСКИЙ УРОК</div>
   <h1>Living Loving<br/>Maid<span className="title-dot">.</span></h1>
   <p>{lesson.description}</p>
   <div className="lesson-meta"><span>◷ &nbsp;{lesson.duration}</span><span>▥ &nbsp;{lesson.level}</span><span>♮ &nbsp;Стандартный строй</span></div>
   <Link className="start-button" to={'/learn/'+progress.current}>{progress.done.length?'Продолжить урок':'Начать урок'} <b>↗</b></Link>
  </div><Artwork/></section>
  <section className="landing-skills"><div><span className="micro">ПЛАН ЗАНЯТИЯ</span><h2>Что будем тренировать</h2></div><div className="skill-list">{lesson.skills.map((s,i)=><div key={s}><span>0{i+1}</span>{s}</div>)}</div></section>
  <div className="landing-bottom"><span>Один урок · Пять режимов · Практика с гитарой</span><Link to="/learn/backing-track">Открыть Backing Track →</Link>
   {import.meta.env.VITE_PUBLIC_DEMO!=='true'&&<Link to="/generated">Сгенерированные уроки →</Link>}</div>
 </main>;
}
function StageRail({id,progress,go,close}:{id:string;progress:Progress;go:(id:string)=>void;close?:()=>void}){
 return <aside className="stage-rail">
  {close&&<div className="practice-drawer-head"><span className="micro" id="practice-menu-title">Режимы урока</span>
   <button type="button" onClick={close} aria-label="Закрыть меню">×</button></div>}
  <Link className="back-song" to="/" onClick={close}>← К композиции</Link>
  <><span className="micro">ПРОГРЕСС УРОКА</span>
   <div className="progress-track"><i style={{width:progress.done.length/productSections.length*100+'%'}}/></div>
   <small>{progress.done.length} из {productSections.length} режимов</small></>
  <nav aria-label="Режимы урока">{productSections.map((s,i)=><button key={s.id}
   aria-current={id===s.id?'page':undefined} className={id===s.id?'current':''}
   onClick={()=>go(s.id)}><span>{progress.done.includes(s.id)?'✓':String(i+1).padStart(2,'0')}</span>{s.label}</button>)}</nav>
 </aside>;
}
function PracticeNavigation({progress,go}:{progress:Progress;go:(id:string)=>void}){
 const dialog=useRef<HTMLDialogElement>(null);
 const trigger=useRef<HTMLButtonElement>(null);
 const timer=useRef<number|undefined>(undefined);
 const [closing,setClosing]=useState(false);
 useEffect(()=>()=>window.clearTimeout(timer.current),[]);
 function close(after?:()=>void){
  if(closing)return;
  const finish=()=>{dialog.current?.close();after?.();};
  if(window.matchMedia('(prefers-reduced-motion: reduce)').matches){finish();return;}
  setClosing(true);
  timer.current=window.setTimeout(finish,180);
 }
 return <div className="practice-menu-bar">
  <button ref={trigger} type="button" className="practice-menu-trigger" aria-haspopup="dialog"
   onClick={()=>{setClosing(false);dialog.current?.showModal();}}>
   <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
   Режимы урока
  </button>
  <dialog ref={dialog} className={'practice-menu-drawer'+(closing?' is-closing':'')} aria-labelledby="practice-menu-title"
   onCancel={e=>{e.preventDefault();close();}}
   onClose={()=>{window.clearTimeout(timer.current);setClosing(false);trigger.current?.focus();}}
   onClick={e=>{if(e.target===e.currentTarget)close();}}>
   <StageRail id="practice" progress={progress} go={next=>close(()=>go(next))} close={()=>close()}/>
  </dialog>
 </div>;
}
function Studio({progress,setProgress}:{progress:Progress;setProgress:(p:Progress)=>void}){
 const location=useLocation(),nav=useNavigate();
 const id=location.pathname.split('/')[2]||progress.current;
 const index=productSections.findIndex(s=>s.id===id);
 if(id==='ai-jam')return <Navigate to="/learn/backing-track" replace/>;
 if(index<0)return <Navigate to="/learn/explore" replace/>;
 const section=productSections[index];
 function go(next:string){setProgress({...progress,current:next});nav('/learn/'+next);window.scrollTo(0,0);}
 function complete(){
  const done=[...new Set([...progress.done,id])];
  const next=productSections[Math.min(index+1,productSections.length-1)].id;
  setProgress({...progress,done,current:next});nav(index===productSections.length-1?'/learn/finish':'/learn/'+next);window.scrollTo(0,0);
 }
 function select(id:string){setProgress({...progress,fragment:id});}
 function openFragment(fragment:string,mode:string){
  const current=mode==='EAR'?'ear':mode==='PRACTICE'?'practice':'improvisation';
  setProgress({...progress,fragment,current});window.scrollTo(0,0);
 }
 if(id==='practice')return <main className="practice-shell">
  <PracticeNavigation progress={progress} go={go}/>
  <div className="stage-breadcrumb"><Link to="/">Living Loving Maid</Link><span> / </span>Режим {index+1} из {productSections.length}</div>
  <div className="stage-intro practice-stage-intro"><span className="micro">{section.kicker}</span>
   <h1>{section.title}</h1><p className="stage-goal">{section.description}</p></div>
  <div className="light-lesson practice-lesson-surface">
   <PracticeLoader selected={progress.fragment} select={select} onComplete={complete}/>
  </div>
 </main>;
 return <><main className="studio-width learning-layout">
  <StageRail id={id} progress={progress} go={go}/>
  <article className="stage-content">
  <div className="stage-breadcrumb"><Link to="/">Living Loving Maid</Link><span> / </span>Режим {index+1} из {productSections.length}</div>
  <div className={'stage-intro'+(id==='ear'?' ear-stage-intro':id==='improvisation'?' improv-stage-intro':'')}><span className="micro">{id==='ear'?'02 / EAR':section.kicker}</span>
   <h1>{id==='ear'?'Научись слышать музыку':id==='improvisation'?'Сыграй композицию самостоятельно':section.title}</h1>
   {id!=='ear'&&<p className="stage-goal">{id==='improvisation'?'Ты уже знаком с основными музыкальными фрагментами. Теперь попробуй подобрать оставшиеся партии на слух или придумать собственные, используя подсказки.':section.description}</p>}</div>
  <div className={id==='explore'||id==='ear'?'light-lesson':''}>
  {id==='explore'?<ExploreMap openFragment={openFragment}/>:id==='ear'?
   <EarWorkspace selected={progress.fragment} select={select}
    onCompletion={all=>setProgress({...progress,done:all?[...new Set([...progress.done,'ear'])]:progress.done.filter(x=>x!=='ear')})}
    onPractice={fragment=>{setProgress({...progress,fragment,current:'practice'});nav('/learn/practice');window.scrollTo(0,0);}}/>:
   id==='backing-track'?<BackingTrackWorkspace/>:id==='improvisation'?<ImprovisationWorkspace onPractice={fragment=>{
    setProgress({...progress,fragment,current:'practice'});nav('/learn/practice');window.scrollTo(0,0);
   }}/>:<FragmentWorkspace section="practice" selected={progress.fragment} select={select}/>}
  </div>
  {id==='explore'&&<div className="ready-line"><button className="start-button" onClick={complete}>Начать подбор на слух →</button></div>}
  {id!=='backing-track'&&id!=='explore'&&id!=='ear'&&<div className="ready-line"><div><span className="micro">КОГДА ГОТОВ</span><p>{id==='practice'?'Ты сыграл фразу дважды в удобном темпе, сохраняя атаки и паузы.':id==='improvisation'?'Ты связал знакомые блоки с новыми и можешь объяснить свои решения в гармонии и ритме.':'Ты сравнил свою попытку с примером и можешь назвать, что ещё нужно проверить.'}</p></div><button className="start-button" onClick={complete}>Отметить и дальше →</button></div>}
  {id!=='explore'&&id!=='ear'&&<div className="stage-nav"><button disabled={index===0} onClick={()=>go(productSections[index-1].id)}>← Назад</button>{index<productSections.length-1?<button onClick={()=>go(productSections[index+1].id)}>Следующий режим →</button>:<button onClick={()=>nav('/learn/finish')}>Итоги урока →</button>}</div>}
 </article></main></>;
}
function Finish({progress,reset}:{progress:Progress;reset:()=>void}){
 return <main className="studio-width finish-view"><span className="micro">ИТОГИ ЗАНЯТИЯ</span><h1>{progress.done.length===productSections.length?'Урок завершён':'Твой прогресс'}</h1><p>Отмечено {progress.done.length} из {productSections.length} режимов. Вернись к практике или продолжи импровизацию.</p><div className="skill-list">{pedagogyLesson.transferSkills.map(s=><div key={s}>✦ &nbsp;{s}</div>)}</div><div className="help-actions"><Link to="/learn/explore">Повторить занятие</Link><Link to="/learn/backing-track">Открыть Backing Track</Link><button onClick={reset}>Сбросить прогресс</button></div></main>;
}
export function LearningStudio(){
 const [progress,setP]=useState<Progress>(read);
 function setProgress(p:Progress){setP(p);try{localStorage.setItem(storageKey,JSON.stringify(p));}catch{/* optional */}}
 function resetProgress(){try{localStorage.removeItem(earStorageKey);}catch{/* optional */}setProgress({done:[],current:'explore',fragment:'riff'});}
 const loc=useLocation();
 if(loc.pathname.startsWith('/runs/')||loc.pathname.startsWith('/lessons/'))return <Navigate to={'/research'+loc.pathname} replace/>;
 return <div className={'studio'+(loc.pathname==='/learn/practice'?' practice-page':'')}><Header/>{loc.pathname==='/'?<Landing progress={progress}/>:loc.pathname==='/learn/finish'?<Finish progress={progress} reset={resetProgress}/>:loc.pathname==='/jam'?<Navigate to="/learn/backing-track" replace/>:<Studio progress={progress} setProgress={setProgress}/>} {!['/learn/ear','/learn/practice','/learn/backing-track','/learn/ai-jam'].includes(loc.pathname)&&<BottomPlayer/>}</div>;
}
