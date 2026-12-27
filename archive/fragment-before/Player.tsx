import {useEffect, useRef, useState} from 'react';

const clock = (s:number) => Number.isFinite(s) ? Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0') : '0:00';
export function Player() {
  const audio = useRef<HTMLAudioElement>(null);
  const [playing,setPlaying]=useState(false);
  const [time,setTime]=useState(0);
  const [duration,setDuration]=useState(0);
  const [speed,setSpeed]=useState(1);
  const [loop,setLoop]=useState(false);
  const [start,setStart]=useState('0');
  const [end,setEnd]=useState('');
  const [settings,setSettings]=useState(false);
  const [error,setError]=useState('');
  const loopRef=useRef(false);
  const bounds=useRef({start:0,end:0});
  useEffect(()=>{loopRef.current=loop;},[loop]);

  async function toggle() {
    const a=audio.current;
    if(!a)return;
    if(!a.paused){a.pause();return;}
    try {await a.play();setError('');} catch {setError('Барабанная подложка недоступна. Проверьте локальный файл источника.');}
  }
  function changeLoop() {
    if(loop){setLoop(false);return;}
    const a=Number(start),b=Number(end || duration);
    if(!duration||!Number.isFinite(a)||!Number.isFinite(b)||a<0||b<=a||b>duration){setError('Укажите границы внутри записи.');return;}
    bounds.current={start:a,end:b};setError('');setLoop(true);
    if(audio.current)audio.current.currentTime=a;
  }
  function markBoundary(boundary:'start'|'end') {
    const time=audio.current?.currentTime;
    if(time==null || !Number.isFinite(time))return;
    const value=(Math.floor(time*10)/10).toFixed(1);
    if(boundary==='start')setStart(value);else setEnd(value);
    setLoop(false);setError('');
  }
  return <section className="studio-player" aria-label="Плеер барабанной подложки">
    <audio ref={audio} src="/api/learning/backing" preload="metadata"
      onLoadedMetadata={()=>{const d=audio.current?.duration??0;if(Number.isFinite(d)){setDuration(d);setEnd(String(Math.floor(d*10)/10));}}}
      onPlay={()=>setPlaying(true)} onPause={()=>setPlaying(false)} onEnded={()=>setPlaying(false)}
      onError={()=>setError('Барабанная подложка недоступна. Проверьте локальный файл источника.')}
      onTimeUpdate={()=>{const a=audio.current;if(!a)return;if(loopRef.current&&a.currentTime>=bounds.current.end){a.currentTime=bounds.current.start;}setTime(a.currentTime);}}/>
    {settings&&<div className="player-settings">
      <strong>Границы повтора</strong><span>Отметь начало и конец во время прослушивания или введи секунды.</span>
      <div className="help-actions"><button onClick={()=>markBoundary('start')} disabled={!duration}>Начало здесь</button><button onClick={()=>markBoundary('end')} disabled={!duration}>Конец здесь</button></div>
      <div className="player-fields"><label>Начало <input type="number" min="0" step=".1" value={start} onChange={e=>{setStart(e.target.value);setLoop(false);}}/></label><label>Конец <input type="number" min="0" step=".1" value={end} onChange={e=>{setEnd(e.target.value);setLoop(false);}}/></label><button onClick={()=>{setSettings(false);if(!loop)changeLoop();}}>Применить</button></div>
    </div>}
    <div className="player-inner">
      <button className="play-round" onClick={()=>void toggle()} aria-label={playing?'Пауза':'Воспроизвести'}>{playing?'Ⅱ':'▶'}</button>
      <div className="player-name"><strong>Living Loving Maid</strong><span>Барабанная подложка</span></div>
      <span className="player-time">{clock(time)}</span>
      <input className="seek" aria-label="Позиция подложки" type="range" min="0" max={duration||1} step=".1" value={time} onChange={e=>{const t=Number(e.target.value);if(audio.current)audio.current.currentTime=t;setTime(t);}} style={{background:`linear-gradient(to right,#efa57c ${duration?time/duration*100:0}%,#354540 0%)`}}/>
      <span className="player-time">{clock(duration)}</span>
      <label className="speed-control"><span className="sr-only">Скорость</span><select value={speed} onChange={e=>{const v=Number(e.target.value);setSpeed(v);if(audio.current)audio.current.playbackRate=v;}}>{[.5,.65,.75,.85,1,1.15].map(v=><option key={v} value={v}>{v}×</option>)}</select></label>
      <button className={'player-tool '+(loop?'on':'')} aria-pressed={loop} onClick={changeLoop} title="Повтор выбранного диапазона">↻ <span>Повтор</span></button>
      <button className="player-tool" onClick={()=>setSettings(!settings)} aria-expanded={settings} title="Настроить границы повтора">⚙</button>
    </div>{error&&<p className="player-error" role="status">{error}</p>}
  </section>;
}
