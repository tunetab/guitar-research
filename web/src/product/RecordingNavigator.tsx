import {useEffect,useState} from 'react';
import {getRecording,requestFullTrack} from './playback';
import {formatPlaybackTime,PlaybackIcon} from './PlaybackControls';

/** Audio seconds share the drawing width, but do not map to score ticks. */
export function RecordingNavigator({available}:{available:boolean}) {
 const [,refresh]=useState(0);
 useEffect(()=>{const timer=window.setInterval(()=>refresh(n=>n+1),250);return ()=>window.clearInterval(timer);},[]);
 const recording=getRecording(), state=recording?.read();
 const duration=state?.duration??0;
 const position=Math.min(state?.position??0,duration);
 const step=duration>300?60:30;
 const marks=duration>0?Array.from({length:Math.floor(duration/step)+1},(_,i)=>i*step):[];
 return <div className="recording-navigator">
  <div className="recording-controls">
   <button className="recording-play" disabled={!available} onClick={requestFullTrack}
    aria-label={state?.playing?'Пауза записи':'Воспроизвести запись'}>
    <PlaybackIcon name={state?.playing?'pause':'play'}/>
   </button>
   <span className="recording-clock">{formatPlaybackTime(position)} / {formatPlaybackTime(duration)}</span>
  </div>
  <div className="recording-transport">
   <div className="recording-ruler">
    <div className="recording-rail" aria-hidden="true"><i style={{width:`${duration?position/duration*100:0}%`}}/></div>
    <input type="range" className="recording-progress" aria-label="Позиция в записи" min="0" max={duration||1} step=".1"
     disabled={!available||!duration} value={position}
     onChange={e=>{recording?.seek?.(Number(e.target.value));refresh(n=>n+1);}}/>
   </div>
   <div className="recording-ticks" aria-label="Время аудиозаписи">
    {marks.map(t=><span key={t} style={{left:`${t/duration*100}%`}}>{formatPlaybackTime(t)}</span>)}
   </div>
  </div>
 </div>;
}
