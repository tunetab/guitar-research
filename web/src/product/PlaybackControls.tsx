import type {CSSProperties} from 'react';
import './playback-controls.css';

export function formatPlaybackTime(seconds:number) {
  const value=Number.isFinite(seconds)?Math.max(0,seconds):0;
  return `${Math.floor(value/60)}:${String(Math.floor(value%60)).padStart(2,'0')}`;
}

export function PlaybackIcon({name}:{name:'play'|'pause'|'repeat'}) {
  if(name==='repeat')return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M17 3l4 4-4 4M3 11V9a2 2 0 0 1 2-2h16M7 21l-4-4 4-4m14 0v2a2 2 0 0 1-2 2H3"/>
  </svg>;
  return <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
    {name==='play'?<path d="M8 5.5v13l11-6.5z"/>:<><rect x="7" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></>}
  </svg>;
}

type Props={
  playing:boolean;position:number;duration:number;onToggle:()=>void;
  onSeek?:(seconds:number)=>void;disabled?:boolean;
  loop?:boolean;onLoop?:()=>void;
  speed?:number;onSpeed?:(speed:number)=>void; speeds?:number[];
};

/** Shared transport with a real, keyboard accessible progress control. */
export function PlaybackControls({playing,position,duration,onToggle,onSeek,disabled=false,loop,onLoop,speed,onSpeed,speeds=[.5,.75,1,1.25,1.5,2]}:Props) {
  const length=Number.isFinite(duration)&&duration>0?duration:0;
  const current=Math.min(length,Math.max(0,Number.isFinite(position)?position:0));
  const style={'--played':`${length?current/length*100:0}%`} as CSSProperties;
  return <div className="playback-controls">
    <button type="button" className="transport-play" onClick={onToggle} disabled={disabled}
      aria-label={playing?'Пауза':'Воспроизвести'} title={playing?'Пауза':'Воспроизвести'}>
      <PlaybackIcon name={playing?'pause':'play'}/>
    </button>
    <input className="transport-seek" style={style} type="range" min="0" max={length||1} step=".01"
      aria-label="Позиция воспроизведения" aria-valuetext={formatPlaybackTime(current)}
      value={current} disabled={disabled||!length||!onSeek} onChange={e=>onSeek?.(Number(e.target.value))}/>
    <span className="transport-time">{formatPlaybackTime(current)} <span>/</span> {formatPlaybackTime(length)}</span>
    {onLoop&&<button type="button" className="transport-tool" aria-label="Зациклить" title="Зациклить"
      aria-pressed={!!loop} onClick={onLoop} disabled={disabled}><PlaybackIcon name="repeat"/></button>}
    {onSpeed&&<select className="transport-speed" aria-label="Скорость воспроизведения" value={speed??1}
      onChange={e=>onSpeed(Number(e.target.value))} disabled={disabled}>
      {speeds.map(n=><option key={n} value={n}>{n}×</option>)}
    </select>}
  </div>;
}
