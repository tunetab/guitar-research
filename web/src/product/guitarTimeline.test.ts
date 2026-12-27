import {describe,expect,it} from 'vitest';
import {lessonFragments} from './lesson';
import type {ScoreFragment} from './fragmentTypes';
import {buildGuitarTimeline,guitarAudioEvents,locateGuitarPosition,practiceAudioEvents,hasGuitarBacking} from './guitarTimeline';

function score(id:string,unit=960):ScoreFragment {
 const note={string:1,fret:0,midi:64,note:'E4',techniques:[]};
 return {...lessonFragments[1],id,events:[
  {tick:0,duration:unit,notes:[note]},
  {tick:unit,duration:unit,notes:[]},
 ],accompanimentEvents:[
  {tick:0,duration:unit,notes:[{...note,string:2,midi:59}]},
  {tick:unit,duration:unit,notes:[{...note,percussion:true}]},
 ],durationTicks:unit*2,bpm:72,ticksPerQuarter:unit,trackId:'guitar',
 measureStart:1,measureEnd:1,audioStart:null,audioEnd:null,evidence:'test'};
}
describe('guitar timeline',()=>{
 it('mixes independent practice channels without including percussion',()=>{
  const a=score('a'),timeline=buildGuitarTimeline(a,'learning');
  expect(hasGuitarBacking(a)).toBe(true);
  expect(practiceAudioEvents(a,timeline,false,false)).toHaveLength(0);
  expect(practiceAudioEvents(a,timeline,true,false)[0].event.notes[0].midi).toBe(64);
  expect(practiceAudioEvents(a,timeline,false,true)[0].event.notes[0].midi).toBe(59);
  expect(practiceAudioEvents(a,timeline,true,true)).toHaveLength(2);
  expect(hasGuitarBacking({...a,accompanimentEvents:[]})).toBe(false);
 });
 it('switches guided and free regions using the second source at its own tick resolution',()=>{
  const a=score('a'),b=score('b',480),timeline=buildGuitarTimeline(a,'improv',b);
  expect(timeline.length).toBe(9600);
  expect(locateGuitarPosition(a,timeline,2000,b).region).toBe('free');
  const second=locateGuitarPosition(a,timeline,4200,b);
  expect(second.sourceIndex).toBe(1);
  expect(second.localTick).toBe(180);
  expect(second.eventIndex).toBe(0);
  expect(locateGuitarPosition(a,timeline,6500,b).event).toBeUndefined();
 });
 it('plays only target for learning and pitched accompaniment for performance',()=>{
  const a=score('a');
  expect(guitarAudioEvents(a,'learning',buildGuitarTimeline(a,'learning'))).toHaveLength(1);
  const perf=guitarAudioEvents(a,'performance',buildGuitarTimeline(a,'performance'));
  expect(perf).toHaveLength(1);
  expect(perf[0].event.notes[0].midi).toBe(59);
 });
 it('keeps accompaniment running across free sections',()=>{
  const a=score('a'),b=score('b',480),timeline=buildGuitarTimeline(a,'improv',b);
  const sounds=guitarAudioEvents(a,'improv',timeline,b);
  expect(sounds.map(e=>e.tick)).toEqual([0,1920,3840,5760,7680]);
 });
 it('reuses the other source accompaniment as an educational loop when a measure is silent',()=>{
  const a=score('a'),b={...score('b'),accompanimentEvents:[]};
  const timeline=buildGuitarTimeline(a,'improv',b);
  const sounds=guitarAudioEvents(a,'improv',timeline,b);
  expect(sounds.map(e=>e.tick)).toEqual([0,1920,3840,5760,7680]);
  expect(guitarAudioEvents(b,'performance',buildGuitarTimeline(b,'performance'))).toHaveLength(0);
 });
});
