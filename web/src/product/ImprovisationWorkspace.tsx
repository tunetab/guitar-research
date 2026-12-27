import {useEffect,useMemo,useRef,useState} from 'react';
import {buildFragmentLesson,type RawCatalogFragment} from './fragmentLesson';
import {useGuitarTransport} from './useGuitarTransport';
import {PlaybackControls} from './PlaybackControls';
import {soundScoreNotes} from './scoreSound';
import './improvisation-workspace.css';

type Coverage='selected'|'repeat'|'related'|'unlearned'|'rest';
type Kind='riff'|'chords'|'melody'|'transition'|'phrase'|'rest';
type Position={string:number;fret:number;midi:number;name:string;degree:string;role:string;source:boolean};
type Scale={name:string;notes:string[];degrees:string[];coverage?:number;reason:string};
type Board={scale:string;range:number[];positions:Position[]};
type Harmony={start:number;end:number;chord:string|null;bass:string|null;notes:string[]};
type Analysis={bars:{measure:number;start:number;end:number;meter:number[]}[];bass_motion:{tick:number;notes:string[]}[];duration_ticks:number;center:string|null;scales:Scale[];boards:Board[];
 harmony:Harmony[];shapes:{tick:number;strings:{string:number;fret:number}[];notes:string[]}[];
 rhythm:{tick:number;duration:number;attack:boolean;strings:number[];accent:boolean;muted:boolean;syncopation:boolean}[];
 preview:RawCatalogFragment;guidance:string;theory:string;techniques:string[];own:string};
type Block={id:string;track_id:string;kind:Kind;coverage:Coverage;fragment_id:string|null;
 measures:number[];needs_study:boolean;analysis:Analysis|null};
type Item={block_id:string;measures:number[];coverage:Coverage;repetitions:number;start_tick:number;end_tick:number};
type Data={schema_version:string;tempo:number;ticks_per_quarter:number;alignment:string;
 lanes:{track_id:string;name:string;items:Item[]}[];blocks:Record<string,Block>;coverage_note:string};
const coverageLabels:Record<Coverage,string>={selected:'Выбрано для занятий',repeat:'Повтор',related:'Вариант знакомого',unlearned:'Новый материал',rest:'Пауза'};
const kindLabels:Record<Kind,string>={riff:'Рифф',chords:'Аккорды',melody:'Мелодия',transition:'Переход',phrase:'Фраза',rest:'Пауза'};
const roles:Record<string,string>={anchor:'Опорный звук',chord:'Звук созвучия',source:'Звук исходной партии',additional:'Дополнительный звук'};
const strings=['e','B','G','D','A','E'];
function musicalCount(a:Analysis,tick:number,tpq:number){
 const bar=a.bars.find(b=>tick>=b.start&&tick<b.end);
 if(!bar)return 'конец';
 const part=(tick-bar.start)/(tpq*4/bar.meter[1]);
 const sub=Math.round((part%1)*4)%4;
 return `такт ${bar.measure}, ${Math.floor(part)+1}${sub?' '+['','е','и','а'][sub]:''}`;
}
function measures(ms:number[]){return ms.length===1?'Такт '+ms[0]: 'Такты '+ms[0]+'–'+ms[ms.length-1];}

function Player({analysis:a}:{analysis:Analysis}) {
 const score=useMemo(()=>buildFragmentLesson(a.preview),[a]);
 const t=useGuitarTransport(score,'learning',undefined,true);
 const [mix,setMix]=useState<'guitar'|'full'|'backing'>('guitar');
 const seconds=60/t.tempo/score.ticksPerQuarter;
 function change(m:typeof mix){setMix(m);t.setGuitarOn(m!=='backing');t.setBackingOn(m!=='guitar');}
 return <div className="iw-player">
  <div className="iw-segments" aria-label="Источник синтеза">
   {([['guitar','Гитара'],['full','Вместе с партиями'],['backing','Другие партии']] as const).map(([m,l])=>
    <button key={m} disabled={m!=='guitar'&&!t.hasBacking} aria-pressed={mix===m} onClick={()=>change(m)}>{l}</button>)}
  </div>
  <PlaybackControls playing={t.playing} position={t.position.tick*seconds} duration={t.timeline.length*seconds}
   onToggle={()=>t.playing?t.pause():t.play()} onSeek={s=>t.seek(s/seconds)}
   loop={t.loop} onLoop={()=>t.setLoop(!t.loop)} speed={t.tempo/score.bpm}
   onSpeed={s=>t.setTempo(Math.round(score.bpm*s))} speeds={[.5,.75,1,1.25,1.5]}/>
  <small>Синтез по партитуре GP3, без ударных. {t.error}</small>
 </div>;
}

function BoardView({a}:{a:Analysis}) {
 const [scale,setScale]=useState(0),[region,setRegion]=useState(0),[label,setLabel]=useState<'notes'|'degrees'>('notes');
 const [selected,setSelected]=useState<Position|null>(null);
 const audio=useRef<AudioContext|null>(null);
 useEffect(()=>()=>{if(audio.current)void audio.current.close();},[]);
 const regions=a.boards.filter(b=>b.scale===a.scales[scale]?.name);
 const board=regions[region]??regions[0];
 async function play(p:Position){
  setSelected(p);
  window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:audio}));
  if(audio.current)void audio.current.close();
  try{const c=new AudioContext();audio.current=c;await c.resume();soundScoreNotes(c,[p],c.currentTime+.02,.65);}catch{/* Audio unavailable */}
 }
 if(!board)return <p>Для этого участка нет подтверждённых высот.</p>;
 const [lo,hi]=board.range;
 const frets=Array.from({length:hi-lo+1},(_,i)=>lo+i);
 if(lo>0&&board.positions.some(p=>p.fret===0))frets.unshift(0);
 return <div>
  <div className="iw-fields"><label>Звукоряд <select value={scale} onChange={e=>{setScale(+e.target.value);setRegion(0);setSelected(null);}}>
   {a.scales.map((s,i)=><option key={s.name} value={i}>{s.name}</option>)}</select></label>
   {regions.length>1&&<label>Область <select value={region} onChange={e=>{setRegion(+e.target.value);setSelected(null);}}>
    {regions.map((b,i)=><option key={i} value={i}>{b.range[0]}–{b.range[1]} лад</option>)}</select></label>}
   <div className="iw-segments">{(['notes','degrees'] as const).map(v=><button key={v} aria-pressed={label===v} onClick={()=>setLabel(v)}>{v==='notes'?'Ноты':'Ступени'}</button>)}</div>
  </div>
  <p>Ступени: {a.scales[scale].degrees.join(' · ')}</p>
  <p>{a.scales[scale].notes.join(' · ')}. {a.scales[scale].reason}
   {a.scales[scale].coverage!==undefined&&` Совпадение с высотами партии: ${Math.round(a.scales[scale].coverage!*100)}%.`}</p>
  <div className="iw-scroll"><div className="iw-board" style={{gridTemplateColumns:`35px repeat(${frets.length}, minmax(42px, 1fr))`}}>
   <span/>{frets.map(f=><span className="iw-fret-num" key={f}>{f}</span>)}
   {strings.map((s,i)=><div className="iw-board-row" key={i}><span>{i+1} {s}</span>{frets.map(f=>{
    const p=board.positions.find(n=>n.string===i+1&&n.fret===f);
    return <button key={f} disabled={!p} className={p?'iw-note '+p.role+(p.source?' from-score':''):''}
     aria-label={p?`${p.name}, струна ${i+1}, лад ${f}`:`Струна ${i+1}, лад ${f}`}
     onClick={()=>p&&void play(p)}>{p?(label==='notes'?p.name:p.degree):''}</button>;
   })}</div>)}
  </div></div>
  <div className="iw-legend">{Object.entries(roles).map(([k,v])=><span key={k} className={k}>{v}</span>)}</div>
  <p role="status">{selected?`${selected.name} · ступень ${selected.degree} · ${roles[selected.role]} · струна ${selected.string}, лад ${selected.fret}`:'Нажми на звук, чтобы услышать его. Рамкой отмечены позиции исходной партии.'}</p>
 </div>;
}

function Rhythm({a,tpq}:{a:Analysis;tpq:number}) {
 const [page,setPage]=useState(0);
 const bar=a.bars[page]??a.bars[0];
 const [count,denominator]=bar.meter;
 const beat=tpq*4/denominator;
 const subdivisions=4;
 const slots=Array.from({length:Math.min(count*subdivisions,48)},(_,i)=>i);
 const width=bar.end-bar.start;
 function countAt(tick:number){
  const b=a.bars.find(v=>tick>=v.start&&tick<v.end);
  if(!b)return '';
  const part=(tick-b.start)/(tpq*4/b.meter[1]);
  const whole=Math.floor(part)+1, sub=Math.round((part%1)*4)%4;
  return String(whole)+(sub?['',' е',' и',' а'][sub]:'');
 }
 return <div>
  <div className="iw-fields"><button disabled={!page} onClick={()=>setPage(page-1)}>←</button>
   <span>Такт {bar.measure} · {count}/{denominator}</span>
   <button disabled={page===a.bars.length-1} onClick={()=>setPage(page+1)}>→</button></div>
  <div className="iw-rhythm-count" style={{gridTemplateColumns:`repeat(${slots.length},1fr)`}}>
   {slots.map(i=><span key={i}>{i%4===0?i/4+1:['','е','и','а'][i%4]}</span>)}</div>
  <div className="iw-rhythm-line" style={{backgroundSize:`${beat/width*100}% 100%`}}>
   {a.rhythm.filter(e=>e.tick<bar.end&&e.tick+e.duration>bar.start).map((e,i)=><i key={i}
    className={`${e.attack?'attack':'rest'} ${e.accent?'accent':''} ${e.muted?'muted':''}`}
    style={{left:`${(Math.max(bar.start,e.tick)-bar.start)/width*100}%`,
     width:`${(Math.min(bar.end,e.tick+e.duration)-Math.max(bar.start,e.tick))/width*100}%`}}
    title={e.attack?`${countAt(e.tick)} · струны ${e.strings.join(', ')}${e.syncopation?' · возможная синкопа':''}`:'Пауза'}/>)}
  </div>
  <small>Полосы показывают длительности, яркие — акценты, серые — паузы, коричневые — приглушения.</small>
  {a.rhythm.some(e=>e.syncopation)&&<p>Возможная синкопа: звук начинается между долями и продолжается через следующую долю без новой атаки.</p>}
  <p>Рекомендация для медиатора: сначала сохрани счёт без нот. Затем сравни удары вниз и чередование вниз–вверх на ровных подразделениях.</p>
 </div>;
}

function Study({block:b,tpq,onPractice}:{block:Block;tpq:number;onPractice:(id:string)=>void}) {
 const a=b.analysis!;
 const [shape,setShape]=useState(0);
 const [path,setPath]=useState<'learn'|'create'>('learn');
 const [more,setMore]=useState(false);
 const sh=a.shapes[shape];
 return <section className="iw-task" data-kind={b.kind}>
  <span className="micro">НЕПРОРАБОТАННЫЙ БЛОК · {kindLabels[b.kind].toUpperCase()}</span>
  <h2>{measures(b.measures)} · {kindLabels[b.kind]}</h2>
  <p className="iw-lead">{a.guidance}</p>
  {b.fragment_id&&<button className="iw-link" onClick={()=>onPractice(b.fragment_id!)}>Сравнить с выбранным фрагментом в Practice →</button>}
  <Player analysis={a}/>
  <div className="iw-segments"><button aria-pressed={path==='learn'} onClick={()=>setPath('learn')}>1 · Освоить исходный материал</button>
   <button aria-pressed={path==='create'} onClick={()=>setPath('create')}>2 · Создать свой вариант</button></div>
  <p>{path==='learn'?'Послушай гитару отдельно, затем вместе с другими партиями. Найди короткий мотив на слух и сравни с синтезом.':
   a.own+' Измени окончание или ритм, затем послушай вариант рядом с исходной партией.'}</p>
  <details className="iw-harm-section" open><summary>Гармония и опорные звуки</summary>
   <p>{a.center?`Частая басовая опора — ${a.center}. Это гипотеза для проверки на слух.`:'Басовая опора не установлена.'}</p>
   <div className="iw-harmony">{a.harmony.slice(0,more?undefined:8).map((h,i)=><div key={i}
    style={{flexGrow:h.end-h.start}}><b>{h.chord??h.notes.join(' · ')}</b><small>{musicalCount(a,h.start,tpq)}{h.bass?' · бас '+h.bass:''}</small></div>)}</div>
   {a.bass_motion.length>0&&<p>Движение баса: {a.bass_motion.flatMap(e=>e.notes).filter((n,i,arr)=>i===0||n!==arr[i-1]).slice(0,16).join(' → ')}. Названия созвучий — аналитические предположения по одновременно звучащим нотам.</p>}
   {a.harmony.length>8&&<button className="iw-link" onClick={()=>setMore(!more)}>{more?'Свернуть':'Все смены звучания'}</button>}
   {sh&&<div className="iw-shape"><label>Форма из партии <select value={shape} onChange={e=>setShape(+e.target.value)}>
    {a.shapes.map((_,i)=><option key={i} value={i}>{i+1}</option>)}</select></label>
    <div>{strings.map((s,i)=><span key={i}>{s}<b>{sh.strings.find(n=>n.string===i+1)?.fret??'·'}</b></span>)}</div>
    <small>Лады звучащих струн; точка означает отсутствие ноты в этой форме. Для украшения сравни соседние звуки выбранного звукоряда, сохраняя общие ноты формы.</small></div>}
  </details>
  <details className="iw-tech-section"><summary>Исполнение и характер</summary>
   <p>{b.kind==='chords'?'Сравни общий удар и раздельное извлечение струн формы.':
    b.kind==='riff'?'Сравни одиночные атаки и созвучия, сохраняя ритмическую опору.':
    'Пропой движение фразы, затем сравни короткие атаки и протяжённые звуки.'}</p>
   <p>{a.techniques.length?'Пометки GP3: '+a.techniques.join(', ')+'. Проверяй их на слух.':'Специальные приёмы в событиях GP3 не отмечены.'}</p>
  </details>
  <details className="iw-board-section" open><summary>Звукоряд и гриф</summary><BoardView a={a}/></details>
  <details className="iw-rhythm-section" open><summary>Ритм и длительности</summary><Rhythm a={a} tpq={tpq}/></details>
  <details className="iw-theory-section"><summary>Немного теории</summary><p>{a.theory}</p><p>Сыграй опорный звук выбранного звукоряда, затем соседнюю ступень и вернись к опоре. Сравни звучание с басом на разных сменах гармонии.</p></details>
 </section>;
}

export function ImprovisationWorkspace({onPractice}:{onPractice:(id:string)=>void}) {
 const [data,setData]=useState<Data|null>(null),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 const [selected,setSelected]=useState<string|null>(null);
 useEffect(()=>{
  const c=new AbortController();
  fetch('/api/learning/improvisation',{signal:c.signal}).then(r=>{if(!r.ok)throw Error();return r.json() as Promise<Data>;})
   .then(d=>{if(d.schema_version!=='improvisation-2')throw Error();setData(d);setError(false);})
   .catch(()=>{if(!c.signal.aborted)setError(true);});
  return ()=>c.abort();
 },[retry]);
 if(error)return <section className="work-surface" role="status"><p>Анализ Improvisation недоступен.</p>
  <button onClick={()=>{setError(false);setRetry(n=>n+1);}}>Повторить</button></section>;
 if(!data)return <p role="status">Загружаем музыкальную карту…</p>;
 const first=data.lanes.flatMap(l=>l.items).find(i=>data.blocks[i.block_id]?.needs_study);
 const b=data.blocks[selected??first?.block_id??''];
 return <div className="improv-workspace">
  <section className="iw-map"><span className="micro">КАРТА ПАРТИТУРЫ</span><h2>Что ещё изучить</h2>
   <p>Блоки объединены по музыкальной роли. Выбери участок гитары, чтобы исследовать его или вернуться к знакомому материалу.</p>
   <div className="iw-legend">{Object.entries(coverageLabels).map(([k,v])=><span key={k} className={k}>{v}</span>)}</div>
   {data.lanes.map(l=><div className="iw-lane" key={l.track_id}><h3>{l.name}</h3>
    <div>{l.items.map((item,i)=>{const block=data.blocks[item.block_id];return <button key={i}
     className={'iw-map-block '+item.coverage} data-kind={block.kind} data-study={block.needs_study}
     aria-pressed={b?.id===block.id} onClick={()=>setSelected(block.id)}>
     <b>{kindLabels[block.kind]}</b><small>{measures(item.measures)}{item.repetitions>1?' · ×'+item.repetitions:''}</small>
     <span className="iw-map-category">{coverageLabels[item.coverage]}</span>
    </button>;})}</div></div>)}
   <small>{data.coverage_note} Порядок соответствует развёрнутым повторам GP3. Время MP3 с тактами не синхронизировано.</small>
  </section>
  {b?.needs_study&&b.analysis?<Study key={b.id} block={b} tpq={data.ticks_per_quarter} onPractice={onPractice}/>:
   b&&<section className="iw-task"><h2>{measures(b.measures)} · {kindLabels[b.kind]}</h2>
    <p>{coverageLabels[b.coverage]}. {b.kind==='rest'?'Здесь партия молчит.':'Отдельное упражнение не требуется.'}</p>
    {b.fragment_id&&<button className="iw-link" onClick={()=>onPractice(b.fragment_id!)}>Открыть Practice →</button>}</section>}
 </div>;
}
