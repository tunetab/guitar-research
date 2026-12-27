import {useEffect,useMemo,useRef,useState} from 'react';
import {buildFragmentLesson,type RawCatalogFragment} from './fragmentLesson';
import {useGuitarTransport} from './useGuitarTransport';
import {PlaybackControls} from './PlaybackControls';
import {RhythmCoach,type RhythmEvent} from './RhythmCoach';
import {ScoreTabOverview} from './ScrollingTablature';
import {soundScoreNotes} from './scoreSound';
import './improvisation-workspace.css';

type Kind='riff'|'chords'|'melody'|'transition'|'phrase'|'rest';
type Position={string:number;fret:number;midi:number;name:string;degree:string;role:string;source:boolean};
type Scale={name:string;notes:string[];degrees:string[];coverage?:number;reason:string};
type Board={scale:string;range:number[];positions:Position[]};
type Harmony={start:number;end:number;chord:string|null;bass:string|null;notes:string[]};
type Analysis={tuning:number[];bars:{measure:number;start:number;end:number;meter:number[]}[];bass_motion:{tick:number;notes:string[]}[];duration_ticks:number;center:string|null;scales:Scale[];boards:Board[];
 harmony:Harmony[];shapes:{tick:number;strings:{string:number;fret:number}[];positions:{string:number;fret:number;midi:number}[];notes:string[]}[];
 rhythm:RhythmEvent[];
 preview:RawCatalogFragment;guidance:string;theory:string;techniques:string[];own:string};
export type Tools=Omit<Analysis,'preview'>;
type Teaching={explanation:string;action:string};
export type Component='positions'|'position'|'chords'|'rhythm'|'technique'|'theory'|'listening'|'creation';
type Instruction={type:'practice';practice_id:string}|{type:'rest'}|
 {type:'new';components:Component[]}|{type:'variation';components:Component[];tools:Tools & {base_rhythm:RhythmEvent[]}};
type Material={instruction:Instruction;teaching?:Teaching;id:string;family_id:string;base_id:string|null;kind:Kind;covered:boolean;
 practice_id:string|null;measures:number[];name:string;first_measure:number;occurrences:number;
 audio:RawCatalogFragment|null;tab:RawCatalogFragment|null;focus?:{string:number;fret:number;midi:number}[];changes:{kind:string;tick:number;text:string}[]};
type Family={teaching?:Teaching;id:string;name:string;base_id:string;members:string[];track_id:string;kind:Kind;tools:Tools|null};
type Visit={material_id:string;family_id:string;measures:number[];start_tick:number;end_tick:number;
 repeat:boolean;appearance:number;context_note?:string;audio_context_id?:string|null};
export type ImprovisationData={schema_version:string;tempo:number;ticks_per_quarter:number;alignment:string;duration_ticks:number;
 lanes:{track_id:string;name:string;items:Visit[]}[];materials:Record<string,Material>;
 families:Record<string,Family>;audio_contexts:Record<string,RawCatalogFragment>;performance_bars:{measure:number;start:number;end:number;occurrence:number}[];counts:{families:number;bases:number;variations:number;repeated_visits:number}};
const roles:Record<string,string>={anchor:'Опорный звук',chord:'Звук созвучия',source:'Звук исходной партии',additional:'Дополнительный звук'};
const strings=['e','B','G','D','A','E'];
function measures(ms:number[]){return ms.length===1?'Такт '+ms[0]: 'Такты '+ms[0]+'–'+ms[ms.length-1];}

function Player({preview,tab}:{preview:RawCatalogFragment;tab?:RawCatalogFragment|null}) {
 const score=useMemo(()=>buildFragmentLesson(preview),[preview]);
 const t=useGuitarTransport(score,'learning',undefined,true,true);
 const [mix,setMix]=useState<'guitar'|'full'|'backing'>('guitar');
 const seconds=60/t.tempo/score.ticksPerQuarter;
 function change(m:typeof mix){setMix(m);t.setGuitarOn(m!=='backing');t.setBackingOn(m!=='guitar');}
 return <div className="iw-player">
  <div className="iw-segments" aria-label="Источник синтеза">
   {([['guitar','Гитара'],['full','Вместе с партиями'],['backing','Другие партии']] as const).map(([m,l])=>
    <button key={m} disabled={m!=='guitar'&&!t.hasBacking} aria-pressed={mix===m} onClick={()=>change(m)}>{l}</button>)}
  </div>
  {tab&&<ScoreTabOverview fragment={score} position={t.position.tick} seek={t.seek}
   bounds={tab.measure_bounds??[]}/>}
  <PlaybackControls playing={t.playing} position={t.position.tick*seconds} duration={t.timeline.length*seconds}
   onToggle={()=>t.playing?t.pause():t.play()} onSeek={s=>t.seek(s/seconds)}
   loop={t.loop} onLoop={()=>t.setLoop(!t.loop)} speed={t.tempo/score.bpm}
   onSpeed={s=>t.setTempo(Math.round(score.bpm*s))} speeds={[.5,.75,1,1.25,1.5]}/>
  <small>Синтез по партитуре GP3, без ударных. {t.error}</small>
 </div>;
}

function BoardView({a}:{a:Tools}) {
 const [scale,setScale]=useState(0),[region,setRegion]=useState(0);
 const [label,setLabel]=useState<'positions'|'notes'|'degrees'>('positions');
 const [selected,setSelected]=useState<Position|null>(null);
 const audio=useRef<AudioContext|null>(null);
 useEffect(()=>()=>{if(audio.current)void audio.current.close();},[]);
 const regions=a.boards.filter(b=>b.scale===a.scales[scale]?.name);
 const board=regions[region]??regions[0];
 async function play(p:Position){
  setSelected(p);
  try{
   const c=audio.current??new AudioContext();audio.current=c;await c.resume();
   soundScoreNotes(c,[p],c.currentTime+.02,.65);
  }catch{/* Audio unavailable */}
 }
 if(!board)return <p>Для этого участка нет подтверждённых высот.</p>;
 const [lo,hi]=board.range;
 const frets=Array.from({length:hi-lo+1},(_,i)=>lo+i);
 if(lo>0&&board.positions.some(p=>p.fret===0))frets.unshift(0);
 return <div className="iw-tool">
  <p>Нажми на кружок и сравни звук с партией. Начни с зелёной опоры, затем попробуй соседние позиции.</p>
  <div className="iw-fields"><label>Звукоряд <select value={scale} onChange={e=>{setScale(+e.target.value);setRegion(0);setSelected(null);}}>
   {a.scales.map((s,i)=><option key={s.name} value={i}>{s.name}</option>)}</select></label>
   {regions.length>1&&<label>Область <select value={region} onChange={e=>{setRegion(+e.target.value);setSelected(null);}}>
    {regions.map((b,i)=><option key={i} value={i}>{b.range[0]}–{b.range[1]} лад</option>)}</select></label>}
   <div className="iw-segments">{(['positions','notes','degrees'] as const).map(v=><button key={v} aria-pressed={label===v} onClick={()=>setLabel(v)}>{v==='positions'?'Лады':v==='notes'?'Ноты':'Ступени'}</button>)}</div>
  </div>
  <div className="iw-scroll"><div className="iw-fretboard" style={{gridTemplateColumns:`42px repeat(${frets.length}, minmax(36px, 1fr))`}}>
   <span/>{frets.map(f=><span className="iw-fret-num" key={f}>{f===0?'Откр.':f}</span>)}
   {a.tuning.map((_,i)=><div className="iw-string-row" key={i}><span>{i+1} {["C","C♯","D","E♭","E","F","F♯","G","A♭","A","B♭","B"][a.tuning[i]%12]}</span>{frets.map(f=>{
    const p=board.positions.find(n=>n.string===i+1&&n.fret===f);
    return <button key={f} disabled={!p} className={'iw-fret-cell '+(p?.role??'')+(selected===p&&p?' active':'')}
     aria-label={`Струна ${i+1}, лад ${f}${p?', '+roles[p.role]:''}`} onClick={()=>p&&void play(p)}>
     {p?<i>{label==='notes'?p.name.replace(/-?\d+$/,''):label==='degrees'?p.degree:'•'}</i>:null}</button>;
   })}</div>)}
  </div></div>
  <div className="iw-legend">{Object.entries(roles).map(([k,v])=><span key={k} className={k}>{v}</span>)}</div>
  <p role="status">{selected?`Струна ${selected.string}, ${selected.fret===0?'открытая':`лад ${selected.fret}`}. ${roles[selected.role]} — сравни с басом.`:'Выбери позицию, чтобы услышать её.'}</p>
  <details><summary>О звукоряде</summary><p>{a.scales[scale].reason}</p></details>
 </div>;
}

function ChordDiagram({a}:{a:Tools}) {
 const [index,setIndex]=useState(0);
 const audio=useRef<AudioContext|null>(null);
 useEffect(()=>()=>{if(audio.current)void audio.current.close();},[]);
 const shape=a.shapes[index];
 async function play(){
  if(!shape)return;
  try{const c=audio.current??new AudioContext();audio.current=c;await c.resume();
   soundScoreNotes(c,shape.positions,c.currentTime+.02,.85);
  }catch{/* Audio unavailable */}
 }
 if(!shape)return null;
 const fretted=shape.strings.map(n=>n.fret).filter(f=>f>0);
 const first=fretted.length?Math.min(...fretted):1;
 const last=Math.max(first+3,...fretted);
 const rows=last-first+1;
 return <div className="iw-tool"><div className="iw-fields"><label>Форма из партии <select value={index} onChange={e=>setIndex(+e.target.value)}>
  {a.shapes.map((_,i)=><option key={i} value={i}>{i+1}</option>)}</select></label>
  <button className="iw-link" onClick={()=>void play()}>▶ Послушать созвучие</button></div>
  <svg className="iw-chord-diagram" viewBox={`0 0 170 ${58+rows*25}`} role="img" aria-label="Диаграмма формы аккорда">
   {Array.from({length:6},(_,i)=><line key={i} x1={30+i*22} x2={30+i*22} y1="30" y2={30+rows*25} stroke="currentColor"/>)}
   {Array.from({length:rows+1},(_,i)=><line key={i} x1="30" x2="140" y1={30+i*25} y2={30+i*25} stroke="currentColor" strokeWidth={i===0&&first===1?4:1}/>)}
   {Array.from({length:rows},(_,i)=><text key={i} x="2" y={46+i*25} fontSize="11" fill="currentColor">{first+i}</text>)}
   {Array.from({length:6},(_,i)=>{
    const string=6-i,n=shape.strings.find(p=>p.string===string),x=30+i*22;
    return <g key={i}>{!n||n.fret===0?<text x={x} y="21" textAnchor="middle" fill="currentColor">{n?'○':'×'}</text>:
     <circle cx={x} cy={30+(n.fret-first+.5)*25} r="8" fill="#28744d"/>}
     <text x={x} y={46+rows*25} textAnchor="middle" fontSize="11" fill="currentColor">{strings[string-1]}</text></g>;
   })}
  </svg>
  <small>○ открытая струна · × не задействована. Пальцы выбирай по удобству; форма взята из GP3.</small>
 </div>;
}

export function SelectedTools({a,components,tpq,tempo}:{a:Tools;components:Component[];tpq:number;tempo:number}) {
 return <div className="iw-hints">
  {components.includes('positions')&&!!a.boards.length&&<details><summary>Отправная точка и гриф</summary><BoardView a={a}/></details>}
  {components.includes('chords')&&!!a.shapes.length&&<details><summary>Формы созвучий</summary><ChordDiagram a={a}/></details>}
  {components.includes('rhythm')&&!!a.bars.length&&<details><summary>Ритм и бой</summary><RhythmCoach a={a} tpq={tpq} tempo={tempo}/></details>}
  {components.includes('technique')&&!!a.techniques.length&&<details><summary>Приёмы исполнения</summary>
   <p>Пометки GP3: {a.techniques.join(', ')}.</p></details>}
  {components.includes('theory')&&<details><summary>Немного теории</summary><p>{a.theory}</p></details>}
 </div>;
}

function MaterialCard({data,visit,onPractice,open,goVisit}:{data:ImprovisationData;visit:Visit;onPractice:(id:string)=>void;open:(id:string)=>void;goVisit:(lane:number,index:number)=>void}) {
 const m=data.materials[visit.material_id], family=data.families[m.family_id];
 const base=data.materials[family.base_id], instruction=m.instruction;
 const [source,setSource]=useState<'base'|'variation'>('base');
 const [path,setPath]=useState<'ear'|'create'>('ear');
 const variation=instruction.type==='variation';
 const audio=variation&&source==='base'?(base.tab??base.audio):
  (visit.audio_context_id?data.audio_contexts[visit.audio_context_id]:null)??(m.covered?m.tab:m.audio);
 const tab=instruction.type==='practice'?m.tab:variation&&source==='base'?base.tab:null;
 return <section className="iw-task" data-kind={m.kind}>
  <span className="micro">{instruction.type==='rest'?'ПАУЗА':instruction.type==='practice'?'МАТЕРИАЛ PRACTICE':
   variation?'ВАРИАЦИЯ':'НОВЫЙ МАТЕРИАЛ'}</span>
  <h2>{m.name}</h2><p>{measures(visit.measures)}</p>
  {visit.repeat&&<p>Здесь снова звучит {m.name}, впервые в такте {m.first_measure}.</p>}
  {instruction.type==='rest'?<p>Здесь гитара молчит. Сохрани счёт до следующего входа.</p>:<>
   {instruction.type==='practice'&&<div className="iw-preview-heading"><h3>Шпаргалка Practice</h3>
    <button className="iw-link" onClick={()=>onPractice(instruction.practice_id)}>Повторить в Practice →</button></div>}
   {variation&&<div className="iw-coach"><h3>Что изменилось</h3><p>Основа — {base.name}.</p>
    <p>{m.teaching?.explanation??m.changes.map(c=>c.text).join(' ')}</p>
    <button className="iw-link" onClick={()=>base.practice_id?onPractice(base.practice_id):open(base.id)}>
     {base.practice_id?'Открыть основу в Practice →':'Разобрать основу в Improvisation →'}</button>
   </div>}
   {variation&&<div className="iw-segments">
    <button aria-pressed={source==='base'} onClick={()=>setSource('base')}>Основа</button>
    <button aria-pressed={source==='variation'} onClick={()=>setSource('variation')}>Вариация</button></div>}
   {audio&&<Player key={audio.id+':'+source} preview={audio} tab={tab}/>}
   {variation&&instruction.type==='variation'&&<>
    {instruction.components.includes('position')&&<p>Сравни расположение знакомых звуков на грифе.</p>}
    <SelectedTools a={instruction.tools} components={instruction.components.filter(c=>c!=='position')}
     tpq={data.ticks_per_quarter} tempo={data.tempo}/>
    {instruction.components.includes('position')&&!!instruction.tools.boards.length&&
     <details><summary>Новое расположение</summary><BoardView a={instruction.tools}/></details>}
    {instruction.components.includes('rhythm')&&!!instruction.tools.base_rhythm.length&&<details>
     <summary>Ритм основы для сравнения</summary><RhythmCoach a={{...instruction.tools,rhythm:instruction.tools.base_rhythm}}
      tpq={data.ticks_per_quarter} tempo={data.tempo}/></details>}
    {m.teaching?.action&&<p>{m.teaching.action}</p>}
   </>}
   {instruction.type==='new'&&<>
    <div className="iw-coach"><p>{family.teaching?.explanation??family.tools?.guidance}</p>
     {family.teaching&&<p>{family.teaching.action}</p>}</div>
    {family.tools&&<SelectedTools a={family.tools} components={instruction.components} tpq={data.ticks_per_quarter} tempo={data.tempo}/>}
    {(instruction.components.includes('listening')||instruction.components.includes('creation'))&&<>
     <div className="iw-segments">
      {instruction.components.includes('listening')&&<button aria-pressed={path==='ear'} onClick={()=>setPath('ear')}>Подобрать на слух</button>}
      {instruction.components.includes('creation')&&<button aria-pressed={path==='create'} onClick={()=>setPath('create')}>Своя партия</button>}</div>
     <div className="iw-path"><p>{(path==='ear'&&instruction.components.includes('listening'))?
      'Отбей пульс, пропой начало и найди первую ноту сравнением звуков на грифе.':
      'Выбери опорный звук, попробуй свой короткий ответ и сравни его с басом.'}</p></div>
    </>}
   </>}
  </>}
  <div className="iw-hints"><h3>Места появления</h3>
   {data.lanes.flatMap((l,li)=>l.items.map((v,i)=>v.material_id===m.id?
    <button key={l.track_id+':'+i} className="iw-visit-label" onClick={()=>goVisit(li,i)}>{measures(v.measures)}</button>:null))}
  </div>
  {visit.context_note&&<p>{visit.context_note}</p>}
 </section>;
}

function familyCodes(data:ImprovisationData) {
 const codes:Record<string,{code:string;hue:number}>={};
 let i=0;
 for(const f of Object.values(data.families)){
  if(f.kind==='rest')continue;
  const code=String.fromCharCode(65+i%26)+(i>=26?String(Math.floor(i/26)):'');
  codes[f.id]={code,hue:[153,212,278,27,187,344,75,237][i%8]};i++;
 }
 return codes;
}
function Arrangement({data,current,select}:{data:ImprovisationData;current:{lane:number;index:number};select:(l:number,i:number)=>void}) {
 const codes=useMemo(()=>familyCodes(data),[data]);
 function meaning(v:Visit){
  const m=data.materials[v.material_id];
  return m.kind==='rest'?'Гитара молчит':v.repeat?'Повтор':m.base_id?'Вариация':m.covered?'Знакомое · Practice':'Новый материал';
 }
 function kindName(kind:Kind){
  return ({riff:'Рифф',chords:'Аккорды',melody:'Мелодия',transition:'Переход',phrase:'Фраза',rest:'Пауза'})[kind];
 }
 return <section className="iw-map iw-card-map"><span className="micro">ПОРЯДОК ИСПОЛНЕНИЯ</span>
  <h2>Карта композиции</h2><p>Выбери карточку, чтобы изучить участок.</p>
  {data.lanes.map((lane,li)=>{
   const groups:{visit:Visit;index:number;count:number}[]=[];
   lane.items.forEach((v,i)=>{
    const last=groups[groups.length-1];
    if(last&&last.visit.material_id===v.material_id&&lane.items[i-1].end_tick===v.start_tick)last.count++;
    else groups.push({visit:v,index:i,count:1});
   });
   return <div className="iw-lane" key={lane.track_id}><h3>{lane.name}</h3>
   <div>{groups.map(({visit:v,index:i,count})=>{
    const m=data.materials[v.material_id], c=codes[v.family_id];
    const variation=data.families[v.family_id].members.indexOf(m.id);
    return <button key={i} className={'iw-family-block'+(m.kind==='rest'?' is-rest':'')}
     style={{'--family-hue':c?.hue??150} as React.CSSProperties}
     aria-pressed={current.lane===li&&current.index>=i&&current.index<i+count} onClick={()=>select(li,i)}>
     <b>{c&&<span className="iw-card-code">{c.code}{variation>0?variation:''}</span>}{kindName(m.kind)}</b>
     <small>Такт {v.measures[0]}{count>1?' · ×'+count:''}</small><span className="iw-card-meaning">{meaning(v)}</span>
    </button>;
   })}</div></div>;})}
 </section>;
}

export function ImprovisationWorkspace({onPractice,provided,lessonId="legacy"}:{onPractice:(id:string)=>void;provided?:ImprovisationData;lessonId?:string}) {
 const [data,setData]=useState<ImprovisationData|null>(null),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 const [selected,setSelected]=useState<{lane:number;index:number}|null>(()=>{
  try{return JSON.parse(sessionStorage.getItem('guitar-lab:improv-selection:'+lessonId)??'null');}catch{return null;}
 });
 const detail=useRef<HTMLDivElement>(null);
 function select(lane:number,index:number){
  setSelected({lane,index});
  try{sessionStorage.setItem('guitar-lab:improv-selection:'+lessonId,JSON.stringify({lane,index}));}catch{/* optional */}
  requestAnimationFrame(()=>detail.current?.scrollIntoView({
   behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'}));
 }
 function open(id:string){
  const view=provided??data;
  if(!view)return;
  for(let l=0;l<view.lanes.length;l++){
   const i=view.lanes[l].items.findIndex(v=>v.material_id===id);
   if(i>=0){select(l,i);return;}
  }
 }
 useEffect(()=>{
  if(provided)return;
  const c=new AbortController();
  fetch('/api/learning/improvisation',{signal:c.signal}).then(r=>{if(!r.ok)throw Error();return r.json() as Promise<ImprovisationData>;})
   .then(d=>{if(d.schema_version!=='improvisation-families-1')throw Error();setData(d);setError(false);})
   .catch(()=>{if(!c.signal.aborted)setError(true);});
  return ()=>c.abort();
 },[retry,provided]);
 if(!provided&&error)return <section className="work-surface" role="status"><p>Анализ Improvisation недоступен.</p>
  <button onClick={()=>{setError(false);setRetry(n=>n+1);}}>Повторить</button></section>;
 const view=provided??data;
 if(!view)return <p role="status">Загружаем музыкальную карту…</p>;
 const current=selected&&view.lanes[selected.lane]?.items[selected.index]?selected:{lane:0,index:0};
 const visit=view.lanes[current.lane]?.items[current.index];
 return <div className="improv-workspace">
  <Arrangement data={view} current={current} select={select}/>
  <div ref={detail} className="iw-detail-anchor">{visit&&<MaterialCard key={current.lane+':'+current.index}
   data={view} visit={visit} onPractice={onPractice} open={open} goVisit={select}/>}</div>

 </div>;
}
