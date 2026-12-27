import {useEffect,useRef,useState} from 'react';
import {getRecording,requestFullTrack,getPlayback,setPlayback,clearPlayback} from './playback';
import {formatPlaybackTime,PlaybackIcon} from './PlaybackControls';

/** Audio seconds share the drawing width, but do not map to score ticks. */
export function RecordingNavigator({available,src}:{available:boolean;src?:string}) {
 const audio=useRef<HTMLAudioElement>(null);
 const owner=useRef({});
 const [error,setError]=useState(false);
 const [local,setLocal]=useState({playing:false,position:0,duration:0});
 useEffect(()=>()=>{audio.current?.pause();clearPlayback(owner.current);},[src]);
 function read(){
  const a=audio.current;
  return {playing:!!a&&!a.paused,position:a?.currentTime??0,
   duration:a&&Number.isFinite(a.duration)?a.duration:0};
 }
 function toggle(){
  const a=audio.current;
  if(!a)return;
  if(!a.paused){a.pause();return;}
  const previous=getPlayback();
  if(previous&&previous.owner!==owner.current&&previous.read().playing)previous.toggle();
  setPlayback({owner:owner.current,title:'Оригинальная запись',kind:'recording',read,toggle,
   seek:s=>{if(audio.current)audio.current.currentTime=s;}});
  void a.play().catch(()=>setError(true));
 }
 const [,refresh]=useState(0);
 useEffect(()=>{const timer=window.setInterval(()=>refresh(n=>n+1),250);return ()=>window.clearInterval(timer);},[]);
 const recording=getRecording(), state=src?local:recording?.read();
 const duration=state?.duration??0;
 const position=Math.min(state?.position??0,duration);
 const step=duration>300?60:30;
 const marks=duration>0?Array.from({length:Math.floor(duration/step)+1},(_,i)=>i*step):[];
 return <div className="recording-navigator">
  {src&&<audio ref={audio} src={src} preload="metadata"
   onLoadedMetadata={()=>setLocal(read())} onTimeUpdate={()=>setLocal(read())}
   onPlay={()=>{setError(false);setLocal(read());}} onPause={()=>setLocal(read())}
   onEnded={()=>setLocal(read())} onError={()=>setError(true)}/>}
  {error&&<span className="recording-error" role="status">Запись недоступна.</span>}
  <div className="recording-controls">
   <button className="recording-play" disabled={!available} onClick={src?toggle:requestFullTrack}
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
     onChange={e=>{const t=Number(e.target.value);
      if(src&&audio.current){audio.current.currentTime=t;setLocal(read());}
      else recording?.seek?.(t);refresh(n=>n+1);}}/>
   </div>
   <div className="recording-ticks" aria-label="Время аудиозаписи">
    {marks.map(t=><span key={t} style={{left:`${t/duration*100}%`}}>{formatPlaybackTime(t)}</span>)}
   </div>
  </div>
 </div>;
}
