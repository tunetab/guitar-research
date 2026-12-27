import {useState, useEffect} from 'react';
import {Link, useNavigate, useLocation, Navigate} from 'react-router-dom';
import {productLesson as lesson, productSections, lessonFragments, jamPrompts, musicalPassport, type SharedFragment} from './lesson';
import {Artwork} from './Artwork';
import {Player} from './Player';
import {Board, Chords, Pulse, NotePlayer, JamPlayer, SourceTab} from './MusicalWork';

type Progress={done:string[];current:string;fragment:string};
const storageKey='guitar-lab:learning:v2';
function read():Progress {
 try {const p=JSON.parse(localStorage.getItem(storageKey)||'{}') as Partial<Progress>;return {
  done:Array.isArray(p.done)?p.done.filter(x=>productSections.some(s=>s.id===x)):[],
  current:productSections.some(s=>s.id===p.current)?p.current!:'explore',
  fragment:lessonFragments.some(f=>f.id===p.fragment)?p.fragment!:lessonFragments[0].id,
 };} catch{return {done:[],current:'explore',fragment:lessonFragments[0].id};}
}
function Header(){return <header className="studio-header"><Link to="/" className="studio-brand"><span className="brand-symbol">≋</span><span>Guitar Lab</span></Link><div className="header-right"><Link to="/learn/ai-jam">AI Jam</Link><Link to="/research" className="research-link">Research Lab ↗</Link></div></header>;}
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
  <div className="landing-bottom"><span>Один урок · Пять режимов · Практика с гитарой</span><Link to="/learn/ai-jam">Открыть AI Jam →</Link></div>
 </main>;
}
type TrackPreview={id:string;title:string;artist:string;duration_seconds:number|null;waveform:number[]};
function Explore({fragment,select}:{fragment:SharedFragment;select:(id:string)=>void}){
 const [track,setTrack]=useState<TrackPreview|null>(null);
 const [unavailable,setUnavailable]=useState(false);
 useEffect(()=>{
  const controller=new AbortController();
  fetch('/api/learning/track',{signal:controller.signal}).then(r=>{if(!r.ok)throw Error();return r.json();})
   .then((t:TrackPreview)=>{if(t.id==='living-loving-maid'&&t.artist===lesson.artist){setTrack(t);setUnavailable(false);}else setUnavailable(true);})
   .catch(()=>{if(!controller.signal.aborted)setUnavailable(true);});
  return()=>controller.abort();
 },[]);
 return <><section className="work-surface"><span className="micro">ПАСПОРТ КОМПОЗИЦИИ</span>
  <h3>{track?.title??lesson.title} · {track?.artist??lesson.artist}</h3>
  <p>Стандартный строй · A как опорная нота для исследования. В материале встречаются обе терции — C и C♯.</p>
  {track?.waveform?.length?<div className="listening-wave" role="img" aria-label="Огибающая громкости записи">{track.waveform.map((v,i)=><i key={i} style={{height:Math.max(3,Math.min(100,v*100))+'%'}}/>)}</div>:null}
  <p>Включи запись в нижнем плеере. Слушай низкие ноты и отмечай пульс хлопками. Выбери короткий участок для повтора через ⚙.</p>
  {unavailable&&<p role="status">Локальные данные записи сейчас недоступны. Учебные примеры остаются доступны.</p>}
  <details className="passport-details"><summary>Что известно о музыке</summary><h4>По партитуре</h4>{musicalPassport.sourceFacts.map(s=><p key={s}>{s}</p>)}<h4>Что пока приблизительно</h4>{musicalPassport.estimates.map(s=><p key={s}>{s}</p>)}<h4>Учебная интерпретация</h4>{musicalPassport.interpretations.map(s=><p key={s}>{s}</p>)}</details>
 </section><Pulse/><section className="work-surface"><span className="micro">ДЕТАЛИ ДЛЯ ПРАКТИКИ</span><h3>Выбери фрагмент</h3>
  <FragmentPicker fragment={fragment} select={select}/><p>{fragment.description}</p>
  {fragment.id==='score-m1-a-c-a'&&<p>Этот короткий ход повторяется в записанных тактах партитуры. Попробуй услышать возвращение к опоре как часть риффового материала.</p>}
  <Link className="small-action" to="/learn/practice">Разобрать в Practice →</Link>
 </section></>;
}
function FragmentPicker({fragment,select,blind=false}:{fragment:SharedFragment;select:(id:string)=>void;blind?:boolean}){
 return <div className="fragment-picker"><span className="micro">УЧЕБНЫЙ ФРАГМЕНТ</span><div className="segmented">{lessonFragments.map((f,i)=><button key={f.id} className={fragment.id===f.id?'selected':''} onClick={()=>select(f.id)}>Фрагмент {i+1}{!blind&&' · '+f.title}</button>)}</div></div>;
}
function Ear({fragment}:{fragment:SharedFragment}){
 const [step,setStep]=useState(0);
 const [attempt,setAttempt]=useState(false);
 return <section className="work-surface ear-work"><span className="micro">ПОДБОР НА СЛУХ</span><h3>Сначала попробуй сам</h3>
  <p>Сначала послушай свой участок записи в нижнем плеере. Затем включи учебный пример и попробуй найти похожие звуки на гитаре. Подсказки относятся к примеру; его место в записи не установлено.</p>
  <NotePlayer notes={fragment.notes}/>
  <label className="self-check"><input type="checkbox" checked={attempt} onChange={e=>setAttempt(e.target.checked)}/>Я попробовал сыграть на слух</label>
  <div className="help-actions"><button onClick={()=>setStep(s=>s+1)} disabled={step>fragment.hints.length}>{step===0?'Получить подсказку':step===fragment.hints.length?'Посмотреть решение':'Следующая подсказка'}</button>
   {step>0&&<button onClick={()=>{setStep(0);setAttempt(false);}}>Попробовать ещё раз</button>}</div>
  {fragment.hints.slice(0,step).map((h,i)=><p key={i}><b>{h.label}.</b> {h.text}</p>)}
  {step>fragment.hints.length&&<p className="solution"><b>Решение.</b> {fragment.solution}</p>}
 </section>;
}
// Teacher suggestions for the selected positions. GP3 does not supply these fingerings.
const suggestedHands:Record<string,{fingers:number[];position:string;simultaneous?:boolean}>={
 'score-m1-a-octave':{fingers:[0,1],position:'VII позиция',simultaneous:true},
 'score-m1-a-c-a':{fingers:[3,1,3],position:'III–V позиции'},
 'score-guitar-ii-m2-slide':{fingers:[1],position:'VII позиция'},
 'score-guitar-ii-m10-bend':{fingers:[1,3],position:'XIV–XVII лады'},
};
function Practice({fragment}:{fragment:SharedFragment}){
 const [tempo,setTempo]=useState(50);
 const hand=suggestedHands[fragment.id]??{fingers:[],position:'подбери удобно'};
 return <section className="work-surface phrase-work"><span className="micro">ПРАКТИКА</span><h3>{fragment.title}</h3>
  <p>{fragment.description}</p><p><b>Источник.</b> {fragment.source}</p><SourceTab notes={fragment.notes} {...hand}/>
  <p><b>Учебная аппликатура.</b> {fragment.fingering}</p>
  <div className="segmented">{[50,60,70].map(bpm=><button key={bpm} className={tempo===bpm?'selected':''} onClick={()=>setTempo(bpm)}>{bpm} BPM</button>)}</div>
  <NotePlayer key={tempo} notes={fragment.notes} tempo={tempo}/>
  <h3>{fragment.practice.goal}</h3><ol>{fragment.practice.steps.map(s=><li key={s}>{s}</li>)}</ol>
  {fragment.techniques.map(t=><p key={t.name}><b>{t.name}.</b> {t.sourceFact} {t.practice}</p>)}
 </section>;
}
function Improvisation({fragment}:{fragment:SharedFragment}){
 const [variation,setVariation]=useState(0);
 const choices=['Ритм','Динамика','Пауза'];
 const prompts=[fragment.improvisation.prompt,'Повтори идею тише, затем громче. Сохрани выбранные высоты.','Оставь паузу после короткого ответа. Повтори его с более длинной паузой.'];
 return <><section className="work-surface"><span className="micro">СВОЯ ВАРИАЦИЯ</span><h3>Измени одну деталь</h3>
  <p>{fragment.improvisation.constraint}</p><div className="segmented">{choices.map((c,i)=><button key={c} className={variation===i?'selected':''} onClick={()=>setVariation(i)}>{c}</button>)}</div>
  <p>{prompts[variation]}</p><p><b>Проверь себя.</b> {fragment.improvisation.success}</p>
 </section><Board initial="scale"/><Chords/></>;
}
function AIJam({fragment}:{fragment:SharedFragment}){
 const prompt=jamPrompts.find(p=>p.id===fragment.jamPromptId)??jamPrompts[0];
 return <><section className="work-surface"><span className="micro">ПОДГОТОВЛЕННЫЙ ПАРТНЁР</span><h3>Слушай и отвечай</h3>
  <JamPlayer key={prompt.id} prompts={[prompt,...jamPrompts.filter(p=>p.id!==prompt.id)]}/>
  <p>Слушай фразу партнёра, затем отвечай в отведённой паузе. Партнёр играет заранее подготовленную учебную фразу и не слушает микрофон.</p>
 </section><Pulse/></>;
}
function Studio({progress,setProgress}:{progress:Progress;setProgress:(p:Progress)=>void}){
 const location=useLocation(),nav=useNavigate();
 const id=location.pathname.split('/')[2]||progress.current;
 const index=productSections.findIndex(s=>s.id===id);
 if(index<0)return <Navigate to="/learn/explore" replace/>;
 const section=productSections[index];
 const fragment=lessonFragments.find(f=>f.id===progress.fragment)??lessonFragments[0];
 function go(next:string){setProgress({...progress,current:next});nav('/learn/'+next);window.scrollTo(0,0);}
 function complete(){
  const done=[...new Set([...progress.done,id])];
  const next=productSections[Math.min(index+1,productSections.length-1)].id;
  setProgress({...progress,done,current:next});nav(index===productSections.length-1?'/learn/finish':'/learn/'+next);window.scrollTo(0,0);
 }
 function select(id:string){setProgress({...progress,fragment:id});}
 return <><main className="studio-width learning-layout"><aside className="stage-rail"><Link className="back-song" to="/">← К композиции</Link><span className="micro">ПРОГРЕСС УРОКА</span>
  <div className="progress-track"><i style={{width:progress.done.length/productSections.length*100+'%'}}/></div><small>{progress.done.length} из {productSections.length} режимов</small>
  <nav aria-label="Режимы урока">{productSections.map((s,i)=><button key={s.id} className={id===s.id?'current':''} onClick={()=>go(s.id)}><span>{progress.done.includes(s.id)?'✓':String(i+1).padStart(2,'0')}</span>{s.label}</button>)}</nav>
 </aside><article className="stage-content">
  <div className="stage-breadcrumb"><Link to="/">Living Loving Maid</Link><span> / </span>Режим {index+1} из {productSections.length}</div>
  <div className="stage-intro"><span className="micro">{section.kicker}</span><h1>{section.title}</h1><p className="stage-goal">{section.description}</p></div>
  {id==='explore'?<Explore fragment={fragment} select={select}/>:<>
   <FragmentPicker fragment={fragment} select={select} blind={id==='ear'}/>
   <div key={fragment.id+'-'+id}>
    {id==='ear'&&<Ear fragment={fragment}/>}
    {id==='practice'&&<Practice fragment={fragment}/>}
    {id==='improvisation'&&<Improvisation fragment={fragment}/>}
    {id==='ai-jam'&&<AIJam fragment={fragment}/>}
   </div>
  </>}
  <div className="ready-line"><div><span className="micro">КОГДА ГОТОВ</span><p>{id==='practice'?fragment.practice.completeWhen:id==='improvisation'?fragment.improvisation.success:'Отметь режим, когда закончишь попытку. Можно вернуться в любой момент.'}</p></div><button className="start-button" onClick={complete}>Отметить и дальше →</button></div>
  <div className="stage-nav"><button disabled={index===0} onClick={()=>go(productSections[index-1].id)}>← Назад</button>{index<productSections.length-1&&<button onClick={()=>go(productSections[index+1].id)}>Следующий режим →</button>}</div>
 </article></main><Player/></>;
}
function Finish({progress,reset}:{progress:Progress;reset:()=>void}){
 return <main className="studio-width finish-view"><span className="micro">ИТОГИ ЗАНЯТИЯ</span><h1>{progress.done.length===productSections.length?'Урок завершён':'Твой прогресс'}</h1><p>Отмечено {progress.done.length} из {productSections.length} режимов. Вернись к практике или продолжи импровизацию.</p><div className="skill-list">{lesson.skills.map(s=><div key={s}>✦ &nbsp;{s}</div>)}</div><div className="help-actions"><Link to="/learn/explore">Повторить занятие</Link><Link to="/learn/ai-jam">Открыть AI Jam</Link><button onClick={reset}>Сбросить прогресс</button></div></main>;
}
export function LearningStudio(){
 const [progress,setP]=useState<Progress>(read);
 function setProgress(p:Progress){setP(p);try{localStorage.setItem(storageKey,JSON.stringify(p));}catch{/* optional */}}
 const loc=useLocation();
 if(loc.pathname.startsWith('/runs/')||loc.pathname.startsWith('/lessons/'))return <Navigate to={'/research'+loc.pathname} replace/>;
 return <div className="studio"><Header/>{loc.pathname==='/'?<Landing progress={progress}/>:loc.pathname==='/learn/finish'?<Finish progress={progress} reset={()=>setProgress({done:[],current:'explore',fragment:lessonFragments[0].id})}/>:loc.pathname==='/jam'?<Navigate to="/learn/ai-jam" replace/>:<Studio progress={progress} setProgress={setProgress}/>}</div>;
}
