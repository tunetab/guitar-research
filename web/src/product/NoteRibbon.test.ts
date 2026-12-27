import {describe, expect, it} from 'vitest';
import {ribbonTimeline,ribbonLength} from './NoteRibbon';
import {lessonFragments} from './lesson';

describe('ribbon timeline',()=>{
 it('groups the selected simultaneous octave into one event',()=>{
  const result=ribbonTimeline(lessonFragments[0]);
  expect(result).toHaveLength(1);
  expect(result[0].notes).toHaveLength(2);
 });
 it('uses equal study beats for legacy sequential notes',()=>{
  expect(ribbonTimeline(lessonFragments[1]).map(e=>e.beat)).toEqual([0,1,2]);
 });
 it('includes trailing silence in the selected span',()=>{
  const fragment={...lessonFragments[1],ticksPerQuarter:960,durationTicks:3840,events:[
   {tick:0,duration:480,notes:[{string:1,fret:0,midi:64,note:'E4',techniques:[]}]},
  ]};
  expect(ribbonLength(fragment)).toBe(4);
 });
 it('includes extended tied note durations in the span',()=>{
  const fragment={...lessonFragments[1],ticksPerQuarter:960,events:[
   {tick:0,duration:480,notes:[{string:1,fret:0,midi:64,note:'E4',techniques:[],durationTicks:1920}]},
  ]};
  expect(ribbonLength(fragment)).toBe(2);
 });
 it('preserves selected score offsets and durations including rests',()=>{
  const n={string:1,fret:0,midi:64,note:'E4',techniques:[]};
  const result=ribbonTimeline({...lessonFragments[0],ticksPerQuarter:960,events:[
   {tick:1920,duration:480,notes:[n]},
   {tick:3360,duration:960,notes:[n]},
  ]});
  expect(result.map(e=>[e.beat,e.duration])).toEqual([[0,.5],[1.5,1]]);
 });
});
