import {describe,expect,it} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import {ScoreTabOverview} from './ScrollingTablature';
import type {ScoreFragment} from './fragmentTypes';

describe('full Practice score preview',()=>{
 it('renders every event, bar boundary and the current cursor',()=>{
  const fragment={ticksPerQuarter:960,durationTicks:3840,events:[
   {tick:0,duration:960,notes:[{string:6,fret:0,midi:40,note:'E',techniques:[]}]},
   {tick:960,duration:960,notes:[]},
   {tick:1920,duration:1920,notes:[{string:1,fret:5,midi:69,note:'A',techniques:['vibrato']}]}
  ]} as unknown as ScoreFragment;
  const html=renderToStaticMarkup(<ScoreTabOverview fragment={fragment} position={1920}
   seek={()=>{}} bounds={[{measure:7,start:0,end:1920},{measure:8,start:1920,end:3840}]}/>);
  expect(html).toContain('Такт 7');
  expect(html).toContain('Такт 8');
  expect(html).toContain('Событие 3');
  expect(html).toContain('пауза');
  expect(html).toContain('pointer-events="none"');
 });
});
