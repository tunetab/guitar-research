import {useEffect, useMemo, useSyncExternalStore} from 'react';
import type {ScoreFragment} from './fragmentTypes';
import {getFragmentTransport} from './fragmentTransport';
import {PlaybackControls} from './PlaybackControls';

export function sliceScoreFragment(fragment:ScoreFragment,startTick:number,endTick:number):ScoreFragment {
  const events=fragment.events.filter(e=>e.tick>=startTick&&e.tick<endTick).map(e=>({
    ...e,tick:e.tick-startTick,duration:Math.min(e.duration,endTick-e.tick),
    notes:e.notes.map(n=>({...n,durationTicks:Math.min(n.durationTicks??e.duration,endTick-e.tick)}))
  }));
  return {...fragment,id:fragment.id+'@'+startTick+'-'+endTick,events,durationTicks:endTick-startTick};
}

export function FragmentAudioPlayer({fragment,originalAvailable,range,showSpeed=false}:{
  fragment:ScoreFragment;originalAvailable:boolean;range?:{startTick:number;endTick:number};showSpeed?:boolean
}) {
  const start=range?.startTick??0,end=range?.endTick??fragment.durationTicks;
  const isPart=start>0||(end!==undefined&&end!==(fragment.durationTicks??end));
  const selected=useMemo(()=>isPart&&end!==undefined?sliceScoreFragment(fragment,start,end):fragment,
    [fragment,start,end,isPart]);
  const transport=getFragmentTransport(selected,originalAvailable&&!isPart);
  const state=useSyncExternalStore(transport.subscribe,transport.getSnapshot,transport.getSnapshot);
  useEffect(()=>{
    transport.retain();
    return ()=>transport.release();
  },[transport]);
  return <div className="fragment-audio-player">
    <div className="fragment-source-switch" role="group" aria-label="Источник аудио">
      <span title={(!originalAvailable||isPart)?'Границы фразы в записи не проверены':undefined}>
        <button type="button" aria-pressed={state.mode==='original'} disabled={!originalAvailable||isPart}
          onClick={()=>transport.change('original')}>Оригинал</button>
      </span>
      <button type="button" aria-pressed={state.mode==='synth'} onClick={()=>transport.change('synth')}>Синтез по табам</button>
    </div>
    {(!originalAvailable||isPart)&&<small className="fragment-source-note">Оригинал пока недоступен</small>}
    <PlaybackControls playing={state.playing} position={state.position} duration={state.duration}
      onToggle={transport.toggle} disabled={!state.ready} onLoop={transport.toggleLoop}
      loop={state.loop} onSeek={transport.seek} speed={state.speed}
      onSpeed={showSpeed?transport.setSpeed:undefined} speeds={[.5,.75,1]}/>
    {state.error&&<p role="status">{state.error}</p>}
  </div>;
}
