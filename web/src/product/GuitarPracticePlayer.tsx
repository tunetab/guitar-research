import {memo, useEffect, useRef, useState} from 'react';
import {InteractiveFretboard} from './InteractiveFretboard';
import {ScrollingTablature, type ChordLabel} from './ScrollingTablature';
import {useGuitarTransport} from './useGuitarTransport';
import type {ScoreFragment} from './fragmentTypes';
import type {GuitarMode, GuitarPosition} from './guitarTimeline';
import './guitar-player.css';

const Fretboard=memo(InteractiveFretboard);
export type {GuitarMode, GuitarPosition} from './guitarTimeline';

export function PlaybackTransport({transport,mode}:{transport:ReturnType<typeof useGuitarTransport>;mode:GuitarMode}) {
 const t=transport;
 if(mode==='wait')return <div className="guitar-transport">
  <button onClick={()=>t.step(-1)} disabled={t.position.eventIndex<=0}>← Предыдущее</button>
  <button className="small-action" onClick={()=>void t.audition()} disabled={!t.position.event?.notes.length}>▶ Послушать событие</button>
  <button onClick={()=>t.step(1)} disabled={t.position.eventIndex>=t.timelineEventCount-1}>Следующее →</button>
 </div>;
 return <div className="guitar-transport">
  <div className="guitar-transport-main">
   <button className="small-action" onClick={()=>t.playing?t.pause():t.play()}>{t.playing?'Ⅱ Пауза':'▶ Играть'}</button>
   <button onClick={t.stop}>■ В начало</button>
   <label>Темп {t.tempo} BPM <input type="range" min="40" max="180" value={t.tempo} onChange={e=>t.setTempo(Number(e.target.value))}/></label>
   <label><input type="checkbox" checked={t.loop} disabled={mode==='improv'} onChange={e=>t.setLoop(e.target.checked)}/> Цикл</label>
   <label><input type="checkbox" checked={t.metronome} onChange={e=>t.setMetronome(e.target.checked)}/> Метроном</label>
   <label><input type="checkbox" checked={t.countIn} onChange={e=>t.setCountIn(e.target.checked)}/> Отсчёт</label>
  </div>
  <label className="guitar-seek">Позиция <input type="range" min="0" max={Math.max(1,t.timeline.length-1)} step="1" value={Math.floor(t.position.tick)} onChange={e=>t.seek(Number(e.target.value))}/></label>
 </div>;
}

export function GuitarPracticePlayer({fragment,secondFragment,mode,onPositionChange,chords=[]}:{
 fragment:ScoreFragment; secondFragment?:ScoreFragment; mode:GuitarMode;
 onPositionChange?:(position:GuitarPosition)=>void; chords?:ChordLabel[];
}) {
 const t=useGuitarTransport(fragment,mode,secondFragment);
 const [showHints,setShowHints]=useState(true);
 const source=t.position.sourceIndex===1&&secondFragment?secondFragment:fragment;
 const free=t.position.region==='free';
 const notify=useRef(onPositionChange);
 notify.current=onPositionChange;
 useEffect(()=>{notify.current?.(t.position);},[t.position.tick,t.position.sourceIndex,t.position.region]);
 const remaining=t.position.remainingTicks/fragment.ticksPerQuarter*60/t.tempo;
 const boardTick=mode==='wait'?undefined:Math.floor(t.position.localTick/(source.ticksPerQuarter/16))*(source.ticksPerQuarter/16);
 const backing=(source.accompanimentEvents??[]).some(e=>e.notes.some(n=>!n.percussion));
 return <section className="guitar-player">
  <header className="guitar-player-header"><div><span className="micro">ГИТАРНЫЙ ТРЕНАЖЁР</span><h3>{fragment.title}{secondFragment&&mode==='improv'? ` / ${secondFragment.title}`:''}</h3></div>
   {mode!=='wait'&&<label className="guitar-hint-toggle"><input type="checkbox" checked={showHints} onChange={e=>setShowHints(e.target.checked)}/> Подсказки грифа</label>}
  </header>
  <div className="guitar-status" aria-live="off">
   {t.countRemaining>0?<strong>Отсчёт · {t.countRemaining}</strong>:free?<><strong>Твой ход</strong><span>Осталось {remaining.toFixed(1)} с</span></>:<><strong>{mode==='wait'?'Пошаговое изучение':'Знакомая фраза'}</strong><span>{t.position.upcomingFree?'Скоро свободный ответ':`Событие ${Math.max(0,t.position.eventIndex+1)} / ${source.events.length}`}</span></>}
  </div>
  <ScrollingTablature fragment={fragment} secondFragment={secondFragment} timeline={t.timeline} position={t.position} seek={mode==='wait'?()=>{}:t.seek} chords={chords}/>
  {showHints||mode==='wait'?<Fretboard key={source.id} events={source.events} eventIndex={t.position.eventIndex} tick={boardTick} region={t.position.region}
   ticksPerQuarter={source.ticksPerQuarter} onPick={mode==='wait'?note=>void t.auditionNote(note):undefined}/>:null}
  <div className="guitar-coaching">
   {free?'Выбирай необязательные позиции на грифе, оставь паузу и повтори свой мотив.':mode==='wait'?'Оставляй удерживаемые пальцы на месте, когда это удобно. Перейди к следующему событию вручную.':'Следи за курсором и выделяй новые атаки отдельно от удержания пальцев.'}
   {mode==='performance'&&!backing&&<p>Для этого фрагмента нет нотного сопровождения. Можно играть с метрономом.</p>}
  </div>
  <PlaybackTransport transport={t} mode={mode}/>
  {t.error&&<p role="status">{t.error}</p>}
  <small>Звук синтезируется по нотам GP3. Тембр и приёмы записи могут отличаться. Привязка к MP3 не подтверждена.</small>
 </section>;
}
