import {useRef, useState, useEffect} from 'react';
import {ChordDiagram} from '../visuals';
import {FretboardRows} from './FretboardRows';

const names=['C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B'];
const tuning=[64,59,55,50,45,40];
const intervals=['1','♭2','2','♭3','3','4','♭5','5','♭6','6','♭7','7'];
type Palette='free'|'scale'|'intervals'|'chord'|'anchor';
export function Board({initial='free',compact=false, pitches, title}:{initial?:Palette;compact?:boolean;pitches?:number[];title?:string}) {
 const [mode,setMode]=useState<Palette>(initial);
 const root=9;
 const [selected,setSelected]=useState<{s:number;f:number}|null>(null);
 const [labels,setLabels]=useState<'note'|'interval'>(initial==='intervals'?'interval':'note');
 const ctx=useRef<AudioContext|null>(null);
 useEffect(()=>()=>{void ctx.current?.close();},[]);
 const allowed=pitches??(mode==='scale'?[0,3,5,7,10]:mode==='chord'?[0,4,7]:mode==='intervals'?[0,3,4,7]:mode==='anchor'?[0]:[]);
 function sound(s:number,f:number) {
  setSelected({s,f});
  try {
   const c=ctx.current??new AudioContext();ctx.current=c;void c.resume();
   const osc=c.createOscillator(),gain=c.createGain();osc.type='triangle';osc.frequency.value=440*2**((tuning[s]+f-69)/12);
   gain.gain.setValueAtTime(.0001,c.currentTime);gain.gain.exponentialRampToValueAtTime(.13,c.currentTime+.012);gain.gain.exponentialRampToValueAtTime(.0001,c.currentTime+.65);
   osc.connect(gain);gain.connect(c.destination);osc.start();osc.stop(c.currentTime+.67);
  } catch { /* selection remains usable without audio synthesis */ }
 }
 const pitch=selected?(tuning[selected.s]+selected.f)%12:0;
 return <section className={'work-surface '+(compact?'compact':'')}>
  <div className="work-toolbar"><div><span className="micro">ИНТЕРАКТИВНЫЙ ГРИФ</span><h3>{title??'Исследуй ноты'}</h3></div>{!compact&&<div className="segmented" aria-label="Подписи грифа"><button className={labels==='note'?'selected':''} onClick={()=>setLabels('note')}>Ноты</button><button className={labels==='interval'?'selected':''} onClick={()=>setLabels('interval')}>Ступени</button></div>}</div>
  {!compact&&!pitches&&<div className="palette-controls"><div className="segmented">{([['scale','Гамма'],['intervals','Интервалы'],['chord','Тоны аккорда']] as const).map(([v,l])=><button key={v} className={mode===v?'selected':''} onClick={()=>{setMode(v);setLabels(v==='intervals'?'interval':'note');}}>{l}</button>)}</div><small>{mode==='scale'?'Ля минорная пентатоника · проверь на выбранном участке':mode==='intervals'?'A, C, C♯, E · сравни интервалы на слух':mode==='chord'?'A мажор · учебное трезвучие':'Тоника A · учебная палитра'}</small></div>}
  <div className="board-scroll"><div className="interactive-board">
   <div className="fret-count"><span></span>{Array.from({length:21},(_,f)=><span key={f}>{f||'0'}</span>)}</div>
   <FretboardRows tuning={tuning} frets={Array.from({length:21},(_,f)=>f)} rowClassName="string-row"
    renderLabel={m=><span className="string-label">{names[m%12]}</span>} renderCell={(midi,s,f)=>{
    const p=midi%12,interval=(p-root+12)%12,lit=allowed.includes(interval),active=selected?.s===s&&selected.f===f;
    return <button key={f} className={'fret-cell '+(f===0?'nut ':'')+(lit?'lit ':'')+(lit&&interval===0?'root-note ':'')+(active?'picked':'')} aria-label={names[p]+', струна '+(s+1)+', лад '+f} aria-pressed={active} onClick={()=>sound(s,f)}><span>{active||lit?(labels==='note'?names[p]:intervals[interval]):''}</span></button>;
   }}/>
  </div></div>
  <div className="board-readout"><span className="legend-dot"/>{selected?`Выбрано ${names[pitch]} · струна ${selected.s+1} · лад ${selected.f}${compact?'':' · '+intervals[(pitch-root+12)%12]}`:'Нажми на лад, чтобы услышать ноту'}{!compact&&<small>Палитра для сравнения на слух</small>}</div>
 </section>;
}
export function Chords(){
 const [minor,setMinor]=useState(false);
 return <section className="work-surface chord-work"><div><span className="micro">ИЗОЛИРОВАННЫЕ АККОРДЫ</span><h3>Услышь терцию</h3><div className="segmented"><button className={!minor?'selected':''} onClick={()=>setMinor(false)}>A мажор</button><button className={minor?'selected':''} onClick={()=>setMinor(true)}>A минор</button></div><p>{minor?'C — малая терция от A.':'C♯ — большая терция от A.'} Сыграй оба аккорда и сравни окраску.</p></div><ChordDiagram frets={minor?[-1,0,2,2,1,0]:[-1,0,2,2,2,0]}/></section>;
}
export function Pulse(){
 const [running,setRunning]=useState(false),[beat,setBeat]=useState(0),[tempo,setTempo]=useState(80);
 useEffect(()=>{if(!running)return;const t=window.setInterval(()=>setBeat(b=>(b+1)%4),60000/tempo);return()=>window.clearInterval(t);},[running,tempo]);
 return <section className="work-surface pulse-work"><span className="micro">ПРАКТИКА · НЕ СИНХРОНИЗИРОВАНО С ЗАПИСЬЮ</span><h3>Держи ровный пульс</h3><div className="beats">{[0,1,2,3].map(i=><div key={i} className={running&&beat===i?'beat-active':''}>{i+1}</div>)}</div><div className="pulse-controls"><button className="small-action" onClick={()=>{setBeat(0);setRunning(!running);}}>{running?'Остановить':'▶ Запустить пульс'}</button><label>Темп {tempo} уд/мин <input type="range" min="45" max="140" value={tempo} onChange={e=>setTempo(Number(e.target.value))}/></label></div></section>;
}

import type {LessonNote, JamPrompt} from './lesson';
import type {AudibleExample} from './pedagogy';

/** Short, locally synthesized teaching tones. No audio capture or source timing. */
function tone(context:AudioContext,midi:number,at:number,duration:number){
 const osc=context.createOscillator(),gain=context.createGain();
 osc.type='triangle';osc.frequency.value=440*2**((midi-69)/12);
 gain.gain.setValueAtTime(.0001,at);gain.gain.exponentialRampToValueAtTime(.12,at+.015);
 gain.gain.exponentialRampToValueAtTime(.0001,at+Math.max(.05,duration));
 osc.connect(gain);gain.connect(context.destination);osc.start(at);osc.stop(at+Math.max(.05,duration)+.01);
}
export function NotePlayer({notes,slow=false,tempo}:{notes:LessonNote[];slow?:boolean;tempo?:number}){
 const context=useRef<AudioContext|null>(null);
 const [playing,setPlaying]=useState(false);
 const timer=useRef<number|undefined>(undefined);
 function stop(){window.clearTimeout(timer.current);if(context.current){void context.current.close();context.current=null;}setPlaying(false);}
 useEffect(()=>()=>{window.clearTimeout(timer.current);if(context.current)void context.current.close();},[]);
 async function play(){
  if(playing){stop();return;}
  try{
   const c=new AudioContext();context.current=c;await c.resume();
   if(context.current!==c)return;
   const beat=tempo?60/tempo:slow?.85:.52;
   // Present a short interval as separate study tones, without source durations.
   const start=c.currentTime+.05;
   notes.forEach((n,i)=>tone(c,n.midi,start+i*beat,beat*.72));
   setPlaying(true);timer.current=window.setTimeout(stop,(notes.length*beat+.12)*1000);
  }catch{stop();}
 }
 return <div className="audio-demo"><button className="small-action" onClick={()=>void play()}>{playing?'■ Остановить':'▶ Послушать учебные ноты'}</button><small>Отдельные ноты · учебный пульс</small></div>;
}
export function SourceTab({notes,fingers,position,simultaneous=false}:{notes:LessonNote[];fingers:number[];position:string;simultaneous?:boolean}){
 function renderTabCell(s:number,i:number){
  const n=simultaneous?notes.find(n=>n.string===s+1):notes[i]?.string===s+1?notes[i]:undefined;
  if(!n)return '–';
  const finger=fingers[notes.indexOf(n)];
  return <>{n.fret}<sup title="Предложенный палец">{finger===0?'откр.':finger||''}</sup></>;
 }
 return <div className="source-tab" role="img" aria-label="Учебная табулатура без исходных длительностей, с предложенными пальцами">
  {['E','B','G','D','A','E'].map((name,s)=><div className="tab-line" key={s}><span>{name}</span>{Array.from({length:simultaneous?1:notes.length},(_,i)=><i key={i}>{renderTabCell(s,i)}</i>)}</div>)}
  <small>{simultaneous?'Две ноты одновременно':'Порядок нот'} · без длительностей</small>
  <div className="finger-guide"><b>Предложенные пальцы · {position}</b><div>{notes.map((n,i)=><span key={i}>{n.note} · струна {n.string} / лад {n.fret} · палец {fingers[i]||'—'}</span>)}</div></div>
 </div>;
}
export function JamPlayer({prompts}:{prompts:JamPrompt[]}){
 const context=useRef<AudioContext|null>(null);
 const timers=useRef<number[]>([]);
 const [phase,setPhase]=useState<'idle'|'listen'|'answer'|'paused'>('idle');
 const [remaining,setRemaining]=useState(0);
 const [index,setIndex]=useState(0);
 const prompt=prompts[index%prompts.length];
 function cleanup(){timers.current.forEach(t=>window.clearTimeout(t));timers.current=[];if(context.current){void context.current.close();context.current=null;}}
 useEffect(()=>()=>cleanup(),[]);
 function stop(){cleanup();setPhase('idle');setRemaining(0);setIndex(0);}
 function pause(){cleanup();setPhase('paused');setRemaining(0);}
 async function start(turn=index){
  cleanup();setIndex(turn);
  const current=prompts[turn%prompts.length];
  try{
   const c=new AudioContext();context.current=c;await c.resume();if(context.current!==c)return;
   const beat=60/current.tempo;let offset=0;const at=c.currentTime+.08;
   for(const event of current.events){if(event.midi!==null)tone(c,event.midi,at+offset*beat,event.beats*beat*.72);offset+=event.beats;}
   const answerStart=(offset*beat+.08)*1000, answerMs=current.responseBeats*beat*1000;
   setPhase('listen');setRemaining(current.responseBeats);
   timers.current.push(window.setTimeout(()=>setPhase('answer'),answerStart));
   for(let i=1;i<current.responseBeats;i++)timers.current.push(window.setTimeout(()=>setRemaining(current.responseBeats-i),answerStart+i*beat*1000));
   timers.current.push(window.setTimeout(()=>void start((turn+1)%prompts.length),answerStart+answerMs+350));
  }catch{pause();}
 }
 return <div className="jam-player"><div className={'jam-phase '+phase} aria-live="polite">
  <small>{prompt.title}</small><strong>{phase==='listen'?'Слушай партнёра':phase==='answer'?'Твоя очередь':phase==='paused'?'На паузе':'Готов к диалогу?'}</strong>
  <div className="jam-dots">{Array.from({length:prompt.responseBeats},(_,i)=><i key={i} className={phase==='answer'&&i<remaining?'lit':''}/>)}</div>
 </div><p>{prompt.description}</p><small>{prompt.explanation}</small><div className="help-actions">
  {(phase==='idle'||phase==='paused')?<button onClick={()=>void start()}>{phase==='paused'?'▶ Продолжить с начала фразы':'▶ Начать диалог'}</button>:<button onClick={pause}>Ⅱ Пауза</button>}
  {phase!=='idle'&&<button onClick={stop}>■ Остановить</button>}
  {phase!=='idle'&&<button onClick={()=>{const next=(index+1)%prompts.length;if(phase==='paused'){setIndex(next);}else void start(next);}}>Следующая фраза →</button>}
 </div></div>;
}

/** Playback for isolated comparisons and basic teaching exercises. */
export function ExamplePlayer({example,variations=false,blind=false,label,counts=false}:{example:AudibleExample;variations?:boolean;blind?:boolean;label?:string;counts?:boolean}){
 const context=useRef<AudioContext|null>(null);
 const timer=useRef<number|undefined>(undefined);
 const [playing,setPlaying]=useState(false);
 const [tempo,setTempo]=useState(example.tempo);
 const [variation,setVariation]=useState(0);
 const events=example.events.flatMap((e,i)=>variation===1&&i===0&&e.midi!==null?[e,{midi:null,beats:1}]:[{...e,beats:e.beats+(variation===2&&i===0?1:0)}]);
 function stop(){window.clearTimeout(timer.current);if(context.current){void context.current.close();context.current=null;}setPlaying(false);}
 useEffect(()=>()=>{window.clearTimeout(timer.current);if(context.current)void context.current.close();},[]);
 async function play(){
  if(playing){stop();return;}
  try{
   const c=new AudioContext();context.current=c;await c.resume();if(context.current!==c)return;
   let offset=0;const beat=60/tempo;
   for(const event of events){if(event.midi!==null)tone(c,event.midi,c.currentTime+.06+offset*beat,event.beats*beat*.72);offset+=event.beats;}
   setPlaying(true);timer.current=window.setTimeout(stop,(offset*beat+.15)*1000);
  }catch{stop();}
 }
 return <div className="example-player">{variations&&<div className="segmented">{['Основа','Пауза после начала','Длинное начало'].map((v,i)=><button disabled={playing} key={v} className={variation===i?'selected':''} onClick={()=>setVariation(i)}>{v}</button>)}</div>}<div className="audio-demo"><button className="small-action" onClick={()=>void play()}>{playing?'■ Остановить':label??'▶ Послушать пример'}</button><label>Темп {tempo} <input aria-label="Темп примера" type="range" min="40" max="110" value={tempo} disabled={playing} onChange={e=>setTempo(Number(e.target.value))}/></label></div>{!blind&&<small>{example.description}</small>}{(variations||counts)&&<p className="event-guide">Счёт в долях · {events.map(e=>`${e.midi===null?'пауза':names[e.midi%12]} × ${e.beats}`).join(' → ')}</p>}</div>;
}

/** Three rounds use the same teaching motif, with time reserved for the player. */
export function GuidedJam({example,variation}:{example:AudibleExample;variation?:string}){
 const context=useRef<AudioContext|null>(null),timers=useRef<number[]>([]);
 const [round,setRound]=useState(0),[phase,setPhase]=useState<'idle'|'listen'|'answer'|'done'>('idle');
 const [remaining,setRemaining]=useState(0),[answerBeats,setAnswerBeats]=useState(4);
 const labels=['Повтори услышанное','Измени одну деталь','Дай самостоятельный ответ'];
 function clean(){timers.current.forEach(t=>window.clearTimeout(t));timers.current=[];if(context.current){void context.current.close();context.current=null;}}
 useEffect(()=>()=>clean(),[]);
 function reset(){clean();setRound(0);setPhase('idle');setRemaining(0);}
 async function start(r:number){
  clean();setRound(r);
  try{
   const c=new AudioContext();context.current=c;await c.resume();if(context.current!==c)return;
   const beat=60/example.tempo;
   // Keep the partner's reference stable across rounds.
   let offset=0;
   for(const event of example.events){
    const beats=event.beats;
    if(event.midi!==null)tone(c,event.midi,c.currentTime+.06+offset*beat,beats*beat*.72);
    offset+=beats;
   }
   const answer=Math.max(4,Math.ceil(offset)),begin=(offset*beat+.06)*1000;
   setPhase('listen');setRemaining(answer);setAnswerBeats(answer);
   timers.current.push(window.setTimeout(()=>setPhase('answer'),begin));
   for(let i=1;i<answer;i++)timers.current.push(window.setTimeout(()=>setRemaining(answer-i),begin+i*beat*1000));
   timers.current.push(window.setTimeout(()=>{clean();setRemaining(0);if(r===2)setPhase('done');else{setRound(r+1);setPhase('idle');}},begin+answer*beat*1000));
  }catch{clean();setPhase('idle');}
 }
 return <div className="jam-player"><div className="jam-rounds">{labels.map((l,i)=><span key={l} className={round===i?'selected':''}>{i+1} · {l}</span>)}</div>
  <div className={'jam-phase '+phase} aria-live="polite"><small>Раунд {round+1} из 3 · {example.title}</small><strong>{phase==='listen'?'Слушай вопрос':phase==='answer'?'Твоя очередь':phase==='done'?'Диалог завершён':labels[round]}</strong><div className="jam-dots">{Array.from({length:answerBeats},(_,i)=><i key={i} className={phase==='answer'&&i<remaining?'lit':''}/>)}</div></div>
  <p>{['Сыграй те же звуки в паузе.',variation??'Сохрани звуки, измени ритм или громкость.','Используй знакомые звуки и придумай свой ответ с паузой.'][round]}</p>
  <div className="help-actions">{phase==='idle'&&<button onClick={()=>void start(round)}>▶ Начать раунд</button>}{phase==='done'&&<button onClick={reset}>Повторить диалог</button>}{(phase==='listen'||phase==='answer')&&<button onClick={reset}>■ Остановить</button>}
  {phase==='idle'&&round>0&&<button onClick={()=>setRound(round-1)}>Повторить прошлый раунд</button>}
  {phase==='done'&&<button onClick={()=>{setRound(2);setPhase('idle');}}>Повторить последний раунд</button>}</div>
 </div>;
}

/** Isolated teaching triads, distinct from the song's harmony. */
export function ChordComparison(){
 const context=useRef<AudioContext|null>(null);
 const timer=useRef<number|undefined>(undefined);
 const [playing,setPlaying]=useState(false);
 function stop(){window.clearTimeout(timer.current);if(context.current){void context.current.close();context.current=null;}setPlaying(false);}
 useEffect(()=>()=>{window.clearTimeout(timer.current);if(context.current)void context.current.close();},[]);
 async function play(minor:boolean){
  stop();
  try{
   const c=new AudioContext();context.current=c;await c.resume();if(context.current!==c)return;
   for(const pitch of [45,minor?48:49,52])tone(c,pitch,c.currentTime+.06,1.1);
   setPlaying(true);timer.current=window.setTimeout(stop,1250);
  }catch{stop();}
 }
 return <div className="example-player"><p><b>Сравни знакомые аккорды.</b> В учебных трезвучиях A и Am меняется одна высота. Послушай оба и найди изменившийся звук.</p>
  <div className="help-actions"><button onClick={()=>void play(false)}>▶ A мажор</button><button onClick={()=>void play(true)}>▶ A минор</button>{playing&&<button onClick={stop}>■ Остановить</button>}</div>
  <small>Изолированные учебные аккорды, не гармоническая схема записи.</small></div>;
}
