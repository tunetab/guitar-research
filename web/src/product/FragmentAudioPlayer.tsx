import {useEffect, useSyncExternalStore} from 'react';
import type {ScoreFragment} from './fragmentTypes';
import {getFragmentTransport} from './fragmentTransport';
import {PlaybackControls} from './PlaybackControls';

export function FragmentAudioPlayer({fragment,originalAvailable}:{fragment:ScoreFragment;originalAvailable:boolean}) {
  const transport=getFragmentTransport(fragment,originalAvailable);
  const state=useSyncExternalStore(transport.subscribe,transport.getSnapshot,transport.getSnapshot);
  useEffect(()=>{
    transport.retain();
    return ()=>transport.release();
  },[transport]);
  return <div className="fragment-audio-player">
    <div className="fragment-source-switch" role="group" aria-label="Источник аудио">
      <span title={!originalAvailable?'Границы фразы в записи не проверены':undefined}>
        <button type="button" aria-pressed={state.mode==='original'} disabled={!originalAvailable}
          onClick={()=>transport.change('original')}>Оригинал</button>
      </span>
      <button type="button" aria-pressed={state.mode==='synth'} onClick={()=>transport.change('synth')}>Синтез по табам</button>
    </div>
    {!originalAvailable&&<small className="fragment-source-note">Оригинал пока недоступен</small>}
    <PlaybackControls playing={state.playing} position={state.position} duration={state.duration}
      onToggle={transport.toggle} disabled={!state.ready} onLoop={transport.toggleLoop}
      loop={state.loop} onSeek={transport.seek}/>
    {state.error&&<p role="status">{state.error}</p>}
  </div>;
}
