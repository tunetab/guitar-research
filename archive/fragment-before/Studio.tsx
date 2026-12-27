import {useState, useEffect} from 'react';
import {Link, useNavigate, useLocation, Navigate} from 'react-router-dom';
import {productLesson as lesson, productSections, lessonFragments, type SharedFragment} from './lesson';
import {Artwork} from './Artwork';
import {Player} from './Player';
import {Board, Pulse, NotePlayer, SourceTab, ExamplePlayer, GuidedJam, ChordComparison} from './MusicalWork';
import {pedagogyLesson, audibleExamples, exercises} from './pedagogy';
const orderedExercises=[...exercises.filter(e=>e.id.startsWith('gesture-')),...exercises.filter(e=>!e.id.startsWith('gesture-'))];

type Progress={done:string[];current:string;fragment:string;exercise?:string};
const storageKey='guitar-lab:learning:v2';
function read():Progress {
 try {const p=JSON.parse(localStorage.getItem(storageKey)||'{}') as Partial<Progress>;return {
  done:Array.isArray(p.done)?p.done.filter(x=>productSections.some(s=>s.id===x)):[],
  current:productSections.some(s=>s.id===p.current)?p.current!:'explore',
  fragment:lessonFragments.some(f=>f.id===p.fragment)?p.fragment!:lessonFragments[0].id,
  exercise:exercises.some(e=>e.id===p.exercise)?p.exercise:orderedExercises[0].id,
 };} catch{return {done:[],current:'explore',fragment:lessonFragments[0].id};}
}
function Header(){return <header className="studio-header"><Link to="/" className="studio-brand"><span className="brand-symbol">≋</span><span>Guitar Lab</span></Link><div className="header-right"><Link to="/learn/ai-jam">AI Jam</Link>{import.meta.env.VITE_PUBLIC_DEMO!=='true'&&<Link to="/research" className="research-link">Research Lab ↗</Link>}</div></header>;}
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
type TrackPreview={id:string;title:string;artist:string;duration_seconds:number|null;waveform:number[];tempo_candidates:{bpm:number;relative_periodicity:number}[]};
function Explore({fragment,select}:{fragment:SharedFragment;select:(id:string)=>void}){
 const [track,setTrack]=useState<TrackPreview|null>(null);
 const [unavailable,setUnavailable]=useState(false);
 const [conceptIndex,setConceptIndex]=useState(0);
 const [revealed,setRevealed]=useState(false);
 const concept=pedagogyLesson.concepts[conceptIndex];
 const example=audibleExamples.find(e=>e.id===concept.exampleId)!;
 const comparison=concept.id==='thirds'?audibleExamples.find(e=>e.id==='major-third'):undefined;
 const pitches=[...new Set([...example.notes,...(comparison?.notes??[])].map(n=>(n.midi-69+120)%12))];
 useEffect(()=>{
  const controller=new AbortController();
  fetch('/api/learning/backing-context',{signal:controller.signal}).then(r=>{if(!r.ok)throw Error();return r.json();})
   .then((t:TrackPreview)=>{if(t.id==='living-loving-maid'&&t.artist===lesson.artist){setTrack(t);setUnavailable(false);}else setUnavailable(true);})
   .catch(()=>{if(!controller.signal.aborted)setUnavailable(true);});
  return()=>controller.abort();
 },[]);
 return <><section className="work-surface"><span className="micro">ПАСПОРТ КОМПОЗИЦИИ</span>
  <h3>{track?.title??lesson.title} · {track?.artist??lesson.artist}</h3>
  <p>{pedagogyLesson.promise}</p>
  <details className="passport-details"><summary>Для кого и как заниматься</summary><p>{pedagogyLesson.audience}</p>{pedagogyLesson.prerequisites.map(p=><p key={p}>{p}</p>)}<h4>Цели</h4>{pedagogyLesson.objectives.map(p=><p key={p}>{p}</p>)}</details>
  {track?.waveform?.length?<div className="listening-wave" role="img" aria-label="Огибающая барабанной подложки">{track.waveform.map((v,i)=><i key={i} style={{height:Math.max(3,Math.min(100,v*100))+'%'}}/>)}</div>:null}
  <p>В нижнем плеере барабанная подложка. Отмечай пульс хлопками, выбери короткий участок и повторяй его. Гитарные высоты берём из GP3.</p>
  {unavailable&&<p role="status">Барабанная подложка недоступна. Учебные примеры остаются доступны.</p>}
  <details className="passport-details"><summary>Что известно о музыке</summary><h4>По партитуре</h4>{pedagogyLesson.provenance.facts.map(s=><p key={s}>{s}</p>)}<h4>Оценки</h4>{pedagogyLesson.provenance.estimates.map(s=><p key={s}>{s}</p>)}<h4>Учебная интерпретация</h4>{pedagogyLesson.provenance.interpretations.map(s=><p key={s}>{s}</p>)}{pedagogyLesson.provenance.limitations.map(s=><p key={s}>{s}</p>)}</details>
 </section><section className="work-surface"><span className="micro">РИТМ · ПОДЛОЖКА</span>
  <h3>Услышь пульс и акценты</h3>
  <ol><li>Включи нижний плеер. Отмечай ногой ровные шаги, даже когда удары барабанов между ними.</li>
  <li>Выбери короткий цикл через ⚙. Хлопни заметные атаки отдельно от шагов и сравни их расположение.</li>
  <li>Сыграй одну гитарную ноту на шаги. Затем сдвинь одну атаку между шагами, сохранив движение ноги.</li></ol>
  {track?.tempo_candidates?.length?<p><b>Подсказка к счёту.</b> Анализ подложки предлагает {track.tempo_candidates.slice(0,2).map(t=>t.bpm.toFixed(1)).join(' или ')} уд/мин. Это кандидаты периодичности, проверь удобный пульс на слух.</p>:null}
  <p>Высоты и приёмы ниже изучаем по GP3. В подложке нет гитарной мелодии для определения нот или тональности.</p>
 </section><section className="work-surface"><span className="micro">УЧЕБНЫЕ ЗВУКИ · СИНТЕЗАТОР</span><h3>Исследуй на грифе</h3>
  <div className="segmented">{pedagogyLesson.concepts.map((c,i)=><button key={c.id} className={i===conceptIndex?'selected':''} onClick={()=>{setConceptIndex(i);setRevealed(false);}}>{revealed||i===conceptIndex&&revealed?c.title:'Сравнение '+(i+1)}</button>)}</div>
  <h3>{revealed?concept.title:'Что ты слышишь?'}</h3>
  <p>Эти отдельные тоны синтезируются для сравнения высот. Это учебные примеры высоты. Нижний плеер воспроизводит только барабанную подложку.</p>
  <ExamplePlayer key={example.id} example={example} blind={!revealed} label="▶ Учебный тон · вариант 1"/>{comparison&&<ExamplePlayer key={comparison.id} example={comparison} blind={!revealed} label="▶ Учебный тон · вариант 2"/>}
  {!revealed?<div className="help-actions"><button onClick={()=>setRevealed(true)}>Показать объяснение и ноты</button></div>:<>
   <p>{concept.plainLanguage}</p><p><b>Слушай.</b> {concept.hear}</p><p><b>Попробуй.</b> {concept.try}</p><p><b>Проверь.</b> {concept.check}</p>{concept.id==='thirds'&&<ChordComparison/>}
  </>}
 </section><Board key={concept.id+'-'+revealed} pitches={revealed?pitches:[]} compact={!revealed} title={revealed?concept.title:'Сравни выбранный лад'}/><Pulse/>
 <section className="work-surface"><span className="micro">ДЕТАЛИ ДЛЯ ПРАКТИКИ</span><h3>Выбери фрагмент</h3>
  <FragmentPicker fragment={fragment} select={select}/><p>{fragment.description}</p>
  <Link className="small-action" to="/learn/practice">Разобрать в Practice →</Link>
 </section></>;
}
function FragmentPicker({fragment,select,blind=false}:{fragment:SharedFragment;select:(id:string)=>void;blind?:boolean}){
 return <div className="fragment-picker"><span className="micro">УЧЕБНЫЙ ФРАГМЕНТ</span><div className="segmented">{lessonFragments.map((f,i)=><button key={f.id} className={fragment.id===f.id?'selected':''} onClick={()=>select(f.id)}>Фрагмент {i+1}{!blind&&' · '+f.title}</button>)}</div></div>;
}
function Ear({fragment}:{fragment:SharedFragment}){
 const [step,setStep]=useState(0);
 const [attempt,setAttempt]=useState(false);
 const prompts=['Первая нота','Направление','Область грифа','Мотив','Ритм'];
 const advice=[
  'Послушай учебный гитарный пример отдельно от барабанов. Пропой первую ноту и найди её на одной струне.',
  'В учебном примере сравни следующую ноту с первой. Она выше, ниже или повторяется? Проверь на звучащем грифе.',
  'Ограничь поиск двумя соседними струнами и несколькими ладами. Сравни один звук за другим.',
  'Пропой маленькую группу целиком. Проверь порядок нот, затем повтори её на гитаре.',
  'Хлопни ритм барабанов отдельно от высоты. Сыграй свой ритм под цикл и сравни моменты ударов.',
 ];
 return <><section className="work-surface ear-work"><span className="micro">ПОДБОР НА СЛУХ · ПО ШАГАМ</span><h3>Сначала попробуй сам</h3>
  <p>Выбери короткий барабанный цикл в нижнем плеере. Хлопай пульс и атаки, затем сыграй свою ритмическую догадку. Для поиска высоты используй отдельный гитарный пример.</p>
  <ol>{prompts.map((p,i)=><li key={p}><b>{p}.</b> {advice[i]}</li>)}</ol>
  <h4>Отдельное упражнение с учебными нотами</h4>
  <p>Подсказки ниже относятся к учебной высоте. В барабанной подложке нет гитарной мелодии для подбора. Послушай цель, останови пример и попробуй найти звуки на гитаре.</p>
  <NotePlayer notes={fragment.notes}/>
  <label className="self-check"><input type="checkbox" checked={attempt} onChange={e=>setAttempt(e.target.checked)}/>Я попробовал сыграть на слух</label>
  <div className="help-actions"><button onClick={()=>setStep(s=>s+1)} disabled={step>fragment.hints.length}>{step===0?'Получить подсказку':step===fragment.hints.length?'Посмотреть решение':'Следующая подсказка'}</button>
   {step>0&&<button onClick={()=>{setStep(0);setAttempt(false);}}>Попробовать ещё раз</button>}</div>
  {fragment.hints.slice(0,step).map((h,i)=><p key={i}><b>{h.label}.</b> {h.text}</p>)}
  {step>fragment.hints.length&&<p className="solution"><b>Решение.</b> {fragment.solution}</p>}
  {attempt&&<p>Нажми выбранный лад на грифе и сравни высоту с учебной целью.</p>}
 </section><Board key={step>fragment.hints.length?'revealed':'search'} compact pitches={step>fragment.hints.length?[...new Set(fragment.notes.map(n=>(n.midi-69+120)%12))]:[]} title="Сравни звуки на грифе"/></>;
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
 const [focus,setFocus]=useState(0);
 const [level,setLevel]=useState(0);
 const ladder=pedagogyLesson.practiceLadder[level];
 const [alternate,setAlternate]=useState(false);
 const tuning=[64,59,55,50,45,40];
 const alternatives=fragment.notes.map(n=>tuning.map((m,i)=>({string:i+1,fret:n.midi-m})).filter(p=>p.fret>=0&&p.fret<=20&&p.string!==n.string));
 const hand=suggestedHands[fragment.id]??{fingers:[],position:'подбери удобно'};
 return <section className="work-surface phrase-work"><span className="micro">ПРАКТИКА</span><h3>{fragment.title}</h3>
  <p>{fragment.description}</p><p><b>Источник.</b> {fragment.source}</p><SourceTab notes={fragment.notes} {...hand}/>
  <p><b>Учебная аппликатура.</b> {fragment.fingering}</p>
  <div className="segmented">{[50,60,70].map(bpm=><button key={bpm} className={tempo===bpm?'selected':''} onClick={()=>setTempo(bpm)}>{bpm} BPM</button>)}</div>
  <NotePlayer key={tempo} notes={fragment.notes} tempo={tempo}/>
  <div className="practice-focus"><span className="micro">ВЫРАЗИТЕЛЬНОСТЬ</span><h3>Поработай над одной деталью</h3>
   <div className="segmented">{['Акцент','Артикуляция','Позиция'].map((f,i)=><button key={f} className={focus===i?'selected':''} onClick={()=>setFocus(i)}>{f}</button>)}</div>
   {focus===0&&<p>Сыграй выбранные высоты ровно. Затем выдели первую атаку чуть сильнее, сохраняя счёт. В следующем проходе выдели последнюю ноту. Сравни, куда направляется внимание.</p>}
   {focus===1&&<p>Сыграй базовые высоты отдельно и дай каждой затихнуть. Затем попробуй короткие атаки с ясными паузами. Если в примере есть пометка приёма, добавь её только после чистого повторения. Это учебная артикуляция.</p>}
   {focus===2&&<><p>Сравни исходные места с другой аппликатурой тех же высот. Выбери удобный переход без лишнего растяжения. Звуковая окраска струн может измениться.</p>
    <div className="help-actions"><button onClick={()=>setAlternate(!alternate)}>{alternate?'Скрыть варианты':'Показать другие места'}</button></div>
    {alternate&&<ul>{fragment.notes.map((n,i)=><li key={i}>{n.note} · исходно {n.string}/{n.fret} · {alternatives[i].length?alternatives[i].map(p=>p.string+'/'+p.fret).join(', '):'другого места в пределах грифа нет'}</li>)}</ul>}</>}
   <p><b>Проверка.</b> Повтори выбранный вариант дважды без напряжения и объясни, что изменилось на слух.</p>
  </div>
  <h3>{fragment.practice.goal}</h3><ol>{fragment.practice.steps.map(s=><li key={s}>{s}</li>)}</ol>
  {fragment.techniques.map(t=><p key={t.name}><b>{t.name}.</b> {t.sourceFact} {t.practice}</p>)}
  <div className="practice-focus"><span className="micro">ПРОДВИНУТАЯ ПРАКТИКА · УЧЕБНЫЕ МОДЕЛИ</span><h3>Лестница выразительности</h3>
   <div className="segmented">{pedagogyLesson.practiceLadder.map((l,i)=><button key={l.id} className={level===i?'selected':''} onClick={()=>setLevel(i)}>{i+1} · {['Ритм','Струны','Bend'][i]}</button>)}</div>
   <h3>{ladder.title}</h3><p><b>Модель.</b> {ladder.model}</p>
   {ladder.exampleIds.map(id=>{const e=audibleExamples.find(x=>x.id===id)!;return <ExamplePlayer key={id} example={e}/>;})}
   <p><b>Вариант.</b> {ladder.variation}</p><p><b>Перенос.</b> {ladder.transfer}</p><p><b>Проверка.</b> {ladder.success}</p>
  </div>
 </section>;
}
function ExercisePicker({selected,select}:{selected:string;select:(id:string)=>void}){
 return <div className="segmented">{orderedExercises.map(e=><button key={e.id} className={e.id===selected?'selected':''} onClick={()=>select(e.id)}>{e.title}</button>)}</div>;
}
function Improvisation({fragment,selected,select}:{fragment:SharedFragment;selected:string;select:(id:string)=>void}){
 const exercise=exercises.find(e=>e.id===selected)??exercises[0];
 const example=audibleExamples.find(e=>e.id===exercise.exampleId)!;
 const paired=exercise.id.startsWith('gesture-')?'gesture-model':exercise.id==='rhythm-variation'?'pulse':exercise.id==='compare-color'?'major-third':undefined;
 return <><section className="work-surface"><span className="micro">СВОЯ ВАРИАЦИЯ</span><h3>Измени одну деталь</h3>
  <ExercisePicker selected={exercise.id} select={select}/>
  <h3>{exercise.title}</h3><p><b>Цель.</b> {exercise.goal}</p>
  {paired&&<ExamplePlayer key={paired} example={audibleExamples.find(e=>e.id===paired)!} counts/>}
  <ExamplePlayer key={example.id} example={example} variations={!exercise.id.startsWith('gesture-')} counts/>
  <p>{exercise.instruction}</p><p><b>Проверь себя.</b> {exercise.success}</p><p><b>Перенеси в игру.</b> {exercise.transfer}</p>
 </section><section className="work-surface"><span className="micro">СВЯЗЬ С ФРАГМЕНТОМ</span><h3>{fragment.title}</h3><p>{fragment.improvisation.constraint}</p><p>{fragment.improvisation.prompt}</p></section>
 <Board pitches={[...new Set(example.notes.map(n=>(n.midi-69+120)%12))]} title="Звуки для вариации"/></>;
}
function AIJam({selected,select}:{selected:string;select:(id:string)=>void}){
 const exercise=exercises.find(e=>e.id===selected)??exercises[0];
 const example=audibleExamples.find(e=>e.id===exercise.exampleId)!;
 return <section className="work-surface"><span className="micro">ПОДГОТОВЛЕННЫЙ ПАРТНЁР</span><h3>Слушай и отвечай</h3>
  <p>Три раунда с одним учебным мотивом выбранного упражнения. Включи барабанную подложку в нижнем плеере, если хочешь играть под неё. Партнёр играет вопрос и оставляет время для ответа. Микрофон не используется.</p>
  <ExercisePicker selected={exercise.id} select={select}/><p>{example.description}</p><GuidedJam key={example.id+'-'+exercise.id} example={example} variation={exercise.id==='gesture-ending'?'Измени только последнюю ноту.':exercise.id==='gesture-rhythm'?'Сохрани высоты, смести одну атаку.':undefined}/>
 </section>;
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
 function selectExercise(id:string){setProgress({...progress,exercise:id});}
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
    {id==='improvisation'&&<Improvisation fragment={fragment} selected={progress.exercise??orderedExercises[0].id} select={selectExercise}/>}
    {id==='ai-jam'&&<AIJam selected={progress.exercise??orderedExercises[0].id} select={selectExercise}/>}
   </div>
  </>}
  <div className="ready-line"><div><span className="micro">КОГДА ГОТОВ</span><p>{id==='practice'?fragment.practice.completeWhen:id==='improvisation'?(exercises.find(e=>e.id===progress.exercise)??orderedExercises[0]).success:id==='ai-jam'?'Ты можешь повторить вопрос, изменить одну деталь и сыграть свой ответ с паузой.':id==='ear'?'Ты сравнил свою попытку с примером и можешь назвать, что ещё нужно проверить.':'Ты можешь показать на грифе услышанное различие. Вернись к сравнению при сомнении.'}</p></div><button className="start-button" onClick={complete}>Отметить и дальше →</button></div>
  <div className="stage-nav"><button disabled={index===0} onClick={()=>go(productSections[index-1].id)}>← Назад</button>{index<productSections.length-1&&<button onClick={()=>go(productSections[index+1].id)}>Следующий режим →</button>}</div>
 </article></main><Player/></>;
}
function Finish({progress,reset}:{progress:Progress;reset:()=>void}){
 return <main className="studio-width finish-view"><span className="micro">ИТОГИ ЗАНЯТИЯ</span><h1>{progress.done.length===productSections.length?'Урок завершён':'Твой прогресс'}</h1><p>Отмечено {progress.done.length} из {productSections.length} режимов. Вернись к практике или продолжи импровизацию.</p><div className="skill-list">{pedagogyLesson.transferSkills.map(s=><div key={s}>✦ &nbsp;{s}</div>)}</div><div className="help-actions"><Link to="/learn/explore">Повторить занятие</Link><Link to="/learn/ai-jam">Открыть AI Jam</Link><button onClick={reset}>Сбросить прогресс</button></div></main>;
}
export function LearningStudio(){
 const [progress,setP]=useState<Progress>(read);
 function setProgress(p:Progress){setP(p);try{localStorage.setItem(storageKey,JSON.stringify(p));}catch{/* optional */}}
 const loc=useLocation();
 if(loc.pathname.startsWith('/runs/')||loc.pathname.startsWith('/lessons/'))return <Navigate to={'/research'+loc.pathname} replace/>;
 return <div className="studio"><Header/>{loc.pathname==='/'?<Landing progress={progress}/>:loc.pathname==='/learn/finish'?<Finish progress={progress} reset={()=>setProgress({done:[],current:'explore',fragment:lessonFragments[0].id})}/>:loc.pathname==='/jam'?<Navigate to="/learn/ai-jam" replace/>:<Studio progress={progress} setProgress={setProgress}/>}</div>;
}
