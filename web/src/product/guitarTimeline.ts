import type {ScoreEvent, ScoreFragment} from './fragmentTypes';
import {buildImprovisationScenario} from './improvisationScenario';

export type GuitarMode = 'wait'|'learning'|'performance'|'improv';
export interface GuitarRegion {
 kind:'guided'|'free'; startTick:number; endTick:number; label:string; sourceIndex:0|1; span:number;
}
export interface GuitarTimeline {
 span:number; length:number; regions:GuitarRegion[];
}
function sourceSpan(fragment:ScoreFragment) {
 return Math.max(1,fragment.durationTicks??0,...fragment.events.map(e=>e.tick+e.duration));
}
export function buildGuitarTimeline(fragment:ScoreFragment,mode:GuitarMode,second?:ScoreFragment):GuitarTimeline {
 const span=sourceSpan(fragment);
 if(mode!=='improv')return {span,length:span,regions:[
  {kind:'guided',startTick:0,endTick:span,label:'Знакомая фраза',sourceIndex:0,span},
 ]};
 if(!second) {
  const regions=buildImprovisationScenario({...fragment,durationTicks:span}).map(r=>({...r,sourceIndex:0 as const,span}));
  return {span,length:regions[regions.length-1].endTick,regions};
 }
 const other=sourceSpan(second)*fragment.ticksPerQuarter/second.ticksPerQuarter;
 return {span,length:span*2+other*3,regions:[
  {kind:'guided',startTick:0,endTick:span,label:'Первая фраза',sourceIndex:0,span},
  {kind:'free',startTick:span,endTick:span*2,label:'Твой ход',sourceIndex:0,span},
  {kind:'guided',startTick:span*2,endTick:span*2+other,label:'Вторая фраза',sourceIndex:1,span:other},
  {kind:'free',startTick:span*2+other,endTick:span*2+other*3,label:'Твой ход · длинный ответ',sourceIndex:1,span:other},
 ]};
}
export function locateGuitarPosition(fragment:ScoreFragment,timeline:GuitarTimeline,tick:number,second?:ScoreFragment) {
 const bounded=Math.min(Math.max(0,tick),Math.max(0,timeline.length-1));
 const region=timeline.regions.find(r=>bounded>=r.startTick&&bounded<r.endTick)??timeline.regions[0];
 const source=region.sourceIndex===1&&second?second:fragment;
 const localTick=((bounded-region.startTick)%region.span)*source.ticksPerQuarter/fragment.ticksPerQuarter;
 let eventIndex=-1;
 if(region.kind==='guided') {
  for(let i=0;i<source.events.length;i++){
   if(source.events[i].tick>localTick)break;
   eventIndex=i;
  }
 }
 const event=eventIndex>=0?source.events[eventIndex]:undefined;
 const upcomingFree=timeline.regions.some(r=>r.kind==='free'&&r.startTick>bounded&&r.startTick-bounded<=fragment.ticksPerQuarter*2);
 return {tick:bounded,localTick,region:region.kind,sourceIndex:region.sourceIndex,eventIndex,event,remainingTicks:region.endTick-bounded,upcomingFree};
}
export type GuitarPosition = ReturnType<typeof locateGuitarPosition>;
export interface GuitarScheduledEvent {tick:number; event:ScoreEvent; ticksPerQuarter:number}
export function hasGuitarBacking(fragment:ScoreFragment) {
 return (fragment.accompanimentEvents??[]).some(e=>e.notes.some(n=>!n.percussion));
}
/** Independent score-synchronized practice channels. No recording is inferred. */
export function practiceAudioEvents(fragment:ScoreFragment,timeline:GuitarTimeline,guitar:boolean,backing:boolean):GuitarScheduledEvent[] {
 return [
  ...(guitar?guitarAudioEvents(fragment,'learning',timeline):[]),
  ...(backing&&hasGuitarBacking(fragment)?guitarAudioEvents(fragment,'performance',timeline):[])
 ].sort((a,b)=>a.tick-b.tick);
}
export function guitarAudioEvents(fragment:ScoreFragment,mode:GuitarMode,timeline:GuitarTimeline,second?:ScoreFragment):GuitarScheduledEvent[] {
 if(mode==='wait')return [];
 if(mode==='learning')return fragment.events.filter(e=>e.notes.length).map(event=>({tick:event.tick,event,ticksPerQuarter:fragment.ticksPerQuarter}));
 const result:GuitarScheduledEvent[]=[];
 for(const region of timeline.regions) {
  const source=region.sourceIndex===1&&second?second:fragment;
  const backing=mode==='improv'&&!hasGuitarBacking(source)
   ? [fragment,second].find((f):f is ScoreFragment=>!!f&&f.trackId===source.trackId&&hasGuitarBacking(f))??source
   : source;
  const factor=fragment.ticksPerQuarter/backing.ticksPerQuarter;
  const backingSpan=sourceSpan(backing)*factor;
  for(let base=region.startTick;base<region.endTick;base+=region.span) {
   const end=Math.min(base+region.span,region.endTick);
   for(let cycle=base;cycle<end;cycle+=backingSpan) for(const event of backing.accompanimentEvents??[]) {
    const tick=cycle+event.tick*factor;
    if(tick>=region.startTick&&tick<end&&event.notes.some(n=>!n.percussion)) {
     const available=(end-tick)/factor;
     const clipped={...event,duration:Math.min(event.duration,available),notes:event.notes.map(n=>({...n,durationTicks:n.durationTicks?Math.min(n.durationTicks,available):undefined}))};
     result.push({tick,event:clipped,ticksPerQuarter:backing.ticksPerQuarter});
    }
   }
  }
 }
 return result.sort((a,b)=>a.tick-b.tick);
}
