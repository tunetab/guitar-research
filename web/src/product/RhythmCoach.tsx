import {useEffect,useRef,useState} from 'react';
import {PlaybackControls} from './PlaybackControls';
import './rhythm-coach.css';

export type RhythmEvent={tick:number;duration:number;attack:boolean;strings:number[];accent:boolean;
 muted:boolean;palm_muted?:boolean;palm_strings?:number[];open_strings?:number[];dead_strings?:number[];syncopation:boolean};
type Bar={measure:number;start:number;end:number;meter:number[]};
export type RhythmSource={bars:Bar[];rhythm:RhythmEvent[]};

function gcd(a:number,b:number):number{return b?gcd(b,a%b):Math.abs(a);}
/** Keep exact score offsets, including tuplets, instead of rounding to sixteenths. */
export function rhythmCount(offset:number,beat:number):string {
 const whole=Math.floor(offset/beat)+1, rem=offset%beat;
 if(!rem)return String(whole);
 const d=gcd(rem,beat), n=rem/d, den=beat/d;
 if(den===2)return whole+' и';
 if(den===4)return whole+' '+['','е','и','а'][n];
 return whole+' + '+n+'/'+den;
}

function guide(events:RhythmEvent[]):string {
 const attacks=events.filter(e=>e.attack);
 if(!attacks.length)return 'В этом такте нет атак. Сохрани пульс и дождись следующего входа.';
 const single=attacks.filter(e=>e.strings.length===1).length;
 const palm=attacks.filter(e=>e.palm_muted).length;
 const parts=[single===attacks.length?'Играй одиночные струны, сохраняя ровный пульс.':
  single?'Чередуй одиночные звуки и удары по нескольким струнам.':'Собирай звучащие струны в один удар, сохраняя пульс.'];
 if(palm)parts.push(palm===attacks.length?'В партитуре отмечено приглушение ладонью.':'Сравни приглушённые ладонью атаки с остальными.');
 if(events.some(e=>!e.attack))parts.push('Оставляй паузы тихими.');
 if(attacks.some(e=>e.accent))parts.push('Выдели отмеченные акценты.');
 return parts.join(' ');
}

export function RhythmCoach({a,tpq,tempo}:{a:RhythmSource;tpq:number;tempo:number}) {
 const [page,setPage]=useState(0),[playing,setPlaying]=useState(false),[loop,setLoop]=useState(false);
 const [speed,setSpeed]=useState(1),[position,setPosition]=useState(0),[arrows,setArrows]=useState(false);
 const resumeAt=useRef(0);
 const bar=a.bars[page]??a.bars[0];
 const events=a.rhythm.filter(e=>e.tick>=bar.start&&e.tick<bar.end);
 // Several voices can attack at the same time. Display them as a single strike.
 const grouped:RhythmEvent[]=[];
 for(const e of [...events].sort((x,y)=>x.tick-y.tick)){
  const prev=grouped[grouped.length-1];
  if(prev&&prev.tick===e.tick){
   prev.strings=[...new Set([...prev.strings,...e.strings])];
   prev.open_strings=[...new Set([...(prev.open_strings??[]),...(e.open_strings??[])])];
   prev.dead_strings=[...new Set([...(prev.dead_strings??[]),...(e.dead_strings??[])])];
   prev.palm_strings=[...new Set([...(prev.palm_strings??[]),...(e.palm_strings??[])])];
   prev.attack ||=e.attack;prev.accent ||=e.accent;prev.palm_muted ||=e.palm_muted;
  }else grouped.push({...e,strings:[...e.strings]});
 }
 const width=bar.end-bar.start, beat=tpq*4/bar.meter[1];
 const beats=Math.ceil(width/beat);
 const subdivisions=grouped.every(e=>Number.isInteger((e.tick-bar.start)/(beat/4)))?4:
  grouped.every(e=>Number.isInteger((e.tick-bar.start)/(beat/2)))?2:1;
 const divisions=beats*subdivisions;
 const active=grouped.findIndex((e,i)=>e.tick-bar.start<=position&&
  (i===grouped.length-1?position<width:position<grouped[i+1].tick-bar.start));
 useEffect(()=>{
  if(!playing)return;
  let context:AudioContext;
  try{context=new AudioContext();}catch{return;}
  let frame=0,stopped=false,cycle=0;
  const seconds=60/(tempo*speed*tpq), duration=width*seconds;
  const start=context.currentTime+.08-resumeAt.current*seconds;
  const hits=grouped.filter(e=>e.attack);
  function schedule(at:number){
   for(const e of hits){
    const t=at+(e.tick-bar.start)*seconds;
    if(t<context.currentTime+.01)continue;
    const osc=context.createOscillator(),gain=context.createGain();
    osc.frequency.value=e.muted?350:e.accent?1100:750;
    gain.gain.setValueAtTime(.0001,t);
    gain.gain.exponentialRampToValueAtTime(e.accent?.16:.09,t+.005);
    gain.gain.exponentialRampToValueAtTime(.0001,t+.045);
    osc.connect(gain);gain.connect(context.destination);osc.start(t);osc.stop(t+.05);
   }
  }
  void context.resume().then(()=>{if(!stopped)schedule(start);}).catch(()=>{});
  function tick(){
   if(stopped)return;
   const elapsed=Math.max(0,context.currentTime-start);
   if(elapsed>=duration*(cycle+1)){
    if(!loop){setPosition(width);setPlaying(false);return;}
    cycle=Math.floor(elapsed/duration);
    schedule(Math.max(context.currentTime+.01,start+cycle*duration));
   }
   setPosition(Math.min(width,Math.max(0,(elapsed-cycle*duration)/seconds)));
   frame=requestAnimationFrame(tick);
  }
  frame=requestAnimationFrame(tick);
  return ()=>{stopped=true;cancelAnimationFrame(frame);void context.close();};
 },[playing,loop,speed,page,a,tpq,tempo,width,bar.start]);
 function move(p:number){setPlaying(false);resumeAt.current=0;setPosition(0);setPage(p);}
 function toggle(){resumeAt.current=position>=width?0:position;setPlaying(!playing);}
 return <div className="rh-coach">
  <h4>Как устроен этот ритм</h4><p>{guide(grouped)}</p>
  <div className="iw-fields"><button disabled={!page} onClick={()=>move(page-1)}>←</button>
   <b>Такт {bar.measure}</b><button disabled={page===a.bars.length-1} onClick={()=>move(page+1)}>→</button></div>
  <PlaybackControls playing={playing} position={position*60/(tempo*speed*tpq)}
   duration={width*60/(tempo*speed*tpq)} onToggle={toggle} loop={loop} onLoop={()=>{resumeAt.current=position;setLoop(!loop);}}
   speed={speed} onSpeed={s=>{setPlaying(false);resumeAt.current=0;setPosition(0);setSpeed(s);}} speeds={[.5,.75,1,1.25]}/>
  <div className="rh-scroll"><div className="rh-grid" style={{minWidth:Math.max(390,divisions*27+72)}}>
   <div className="rh-ruler">{Array.from({length:divisions},(_,i)=><span key={i} style={{left:`${i*beat/subdivisions/width*100}%`}}>{rhythmCount(i*beat/subdivisions,beat)}</span>)}</div>
   <div className="rh-track">
    {Array.from({length:beats},(_,i)=><i key={i} className="rh-line" style={{left:`${i*beat/width*100}%`}}/>)}
    {grouped.map((e,i)=><div key={i} className={'rh-event'+(active===i&&playing?' current':'')}
     style={{left:`${(e.tick-bar.start)/width*100}%`}} title={rhythmCount(e.tick-bar.start,beat)}>
     <b>{!e.attack?'·':e.muted?'×':e.accent?'●':'•'}</b>
     {arrows&&e.attack&&<small>{Number.isInteger((e.tick-bar.start)/(beat/2))?
      Math.round((e.tick-bar.start)/(beat/2))%2?'↑':'↓':'?'}</small>}
    </div>)}
   </div>
   <h4>Работа правой руки</h4>
   <div className="rh-strings">
    {['e','B','G','D','A','E'].map((s,j)=><div key={s} className="rh-string"><label>{j+1} {s}</label>
     {grouped.map((e,i)=>e.attack&&e.strings.includes(j+1)&&<span key={i}
      className={'rh-hit'+(e.dead_strings?.includes(j+1)?' dead':e.palm_strings?.includes(j+1)?' palm':e.open_strings?.includes(j+1)?' open':'')+(active===i&&playing?' current':'')}
      style={{left:`${(e.tick-bar.start)/width*100}%`}}
      title={`Струна ${j+1} · ${rhythmCount(e.tick-bar.start,beat)}`}/>)}</div>)}
   </div>
  </div></div>
  <small>• атака · ● акцент · × приглушённый удар · · пауза. На струнах: кольцо — открытая, коричневый — palm mute, × — приглушённая.</small>
  <label className="rh-option"><input type="checkbox" checked={arrows} onChange={e=>setArrows(e.target.checked)}/> Показать рекомендацию по медиатору</label>
  {arrows&&<small>↓ вниз, ↑ вверх на ровных восьмых. Это учебный вариант, направление в GP3 не подтверждено. ? — выбери удобный удар.</small>}
  <h4>Пространство для импровизации</h4>
  <p>{grouped.some(e=>!e.attack)?'Сохрани основные атаки и попробуй короткий ответ в одной из пауз. Вернись к первой атаке следующего такта.':
   'Сохрани пульс и акценты. Попробуй заменить одну атаку коротким мелодическим ответом и вернись к началу рисунка.'}</p>
  <details><summary>Немного теории</summary><p><b>Акцент</b> — более выделенный звук. Попробуй сыграть тот же рисунок ровно, затем выдели одну атаку.</p>
   <p><b>Пауза</b> — место, где звук не начинается. Продолжай считать и во время тишины.</p></details>
 </div>;
}
