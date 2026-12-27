import {useEffect, useRef, useState, useSyncExternalStore} from 'react';
import {PlaybackControls} from './PlaybackControls';
import {clearPlayback,getPlayback,setPlayback,setRecording,subscribePlayback,type PlaybackSource} from './playback';

export function BottomPlayer() {
 const audio=useRef<HTMLAudioElement>(null);
 const [error,setError]=useState('');
 const source=useSyncExternalStore(subscribePlayback,getPlayback,getPlayback);
 const [,refresh]=useState(0);
 const full=useRef<PlaybackSource>({
  owner:{},title:'Living Loving Maid · Led Zeppelin',kind:'Предоставленная аудиозапись',
  read:()=>({playing:!!audio.current&&!audio.current.paused,position:audio.current?.currentTime??0,
   duration:Number.isFinite(audio.current?.duration)?audio.current!.duration:0}),
  toggle:()=>{const a=audio.current;if(!a)return;if(!a.paused)a.pause();else void a.play().catch(()=>setError('Не удалось воспроизвести запись.'));},
  seek:seconds=>{if(audio.current&&Number.isFinite(audio.current.duration))audio.current.currentTime=seconds;}
 });
 useEffect(()=>{
  setRecording(full.current);
  const request=()=>full.current.toggle();
  const other=(e:Event)=>{if((e as CustomEvent).detail!==full.current.owner)audio.current?.pause();};
  window.addEventListener('guitar-lab:full-track',request);
  window.addEventListener('guitar-lab:play',other);
  return ()=>{window.removeEventListener('guitar-lab:full-track',request);window.removeEventListener('guitar-lab:play',other);clearPlayback(full.current.owner);setRecording(null);};
 },[]);
 useEffect(()=>{const timer=window.setInterval(()=>refresh(n=>n+1),200);return ()=>window.clearInterval(timer);},[]);
 const selected=source??full.current;
 const state=selected.read();
 return <section className="studio-player" aria-label="Нижний аудиоплеер">
  <audio ref={audio} src="/api/learning/track-audio?v=18bf6140" preload="metadata"
   onPlay={()=>{setError('');window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:full.current.owner}));setPlayback(full.current);}}
   onError={()=>setError('Запись недоступна.')}/>
  <div className="player-inner">
   <div className="player-name"><strong>{selected.title}</strong><span>{selected.kind}</span></div>
   <PlaybackControls playing={state.playing} position={state.position} duration={state.duration}
     onToggle={selected.toggle} onSeek={selected.seek}/>
  </div>
  {error&&<p className="player-error" role="status">{error}</p>}
 </section>;
}
