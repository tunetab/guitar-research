import {renderToStaticMarkup} from 'react-dom/server';
import {describe,expect,it} from 'vitest';
import {CompositionMap} from './CompositionMap';
import {RecordingNavigator} from './RecordingNavigator';
import {setRecording} from './playback';

describe('composition map',()=>{
 it('groups occurrences into instrument lanes and preserves the selected role',()=>{
  const html=renderToStaticMarkup(<CompositionMap duration={400}
   sections={[{id:'a',title:'Рифф',start_tick:0,end_tick:400,description:''}]}
   parts={[{id:'g',title:'Ритм-гитара',occurrences:[
    {start_tick:0,end_tick:100,state:'pattern',pattern_id:'p'},
    {start_tick:200,end_tick:300,state:'pattern',pattern_id:'p'}]}]}
   patterns={[{id:'p',label:'Рифф 1',part_id:'g'}]} axis={[{measure:1,tick:0},{measure:2,tick:200}]}
   fragments={[{id:'f',title:'Рифф',map_label:'Рифф',learning_role:'EXACT_REPRODUCTION',
    guitar_part_ids:['g'],occurrences:[{start_tick:0,end_tick:100},{start_tick:200,end_tick:300}]}]}
   selection={{kind:'fragment',id:'f',occurrence:1}} select={()=>{}}/>);
  expect(html).toContain('arrangement-block exact_reproduction');
  expect(html.match(/aria-pressed="true"/g)).toHaveLength(1);
  expect(html).toContain('Ритм-гитара');
  expect(html).toContain('composition-axis');
 });
 it('marks partial assignments below the pattern label',()=>{
  const html=renderToStaticMarkup(<CompositionMap duration={400}
   sections={[{id:'s',title:'Раздел',start_tick:0,end_tick:400,description:''}]}
   parts={[{id:'g',title:'Гитара',occurrences:[{start_tick:0,end_tick:400,state:'pattern',pattern_id:'p'}]}]}
   patterns={[{id:'p',label:'Ритм 2 · вариация 1',part_id:'g'}]} axis={[]}
   fragments={[{id:'f',title:'Фраза',map_label:'Фраза',learning_role:'IMPROVISATION',
    guitar_part_ids:['g'],occurrences:[{start_tick:100,end_tick:200}]}]}
   selection={null} select={()=>{}}/>);
  expect(html).toContain('arrangement-block neutral');
  expect(html).toContain('arrangement-indicator improvisation');
  expect(html).toContain('left:25%;width:25%');
  expect(html).toContain('Ритм 2а');
 });
 it('renders the recording ruler without creating another audio element',()=>{
  setRecording({owner:{},title:'Recording',kind:'recording',read:()=>({playing:true,position:30,duration:90}),toggle:()=>{}});
  const html=renderToStaticMarkup(<RecordingNavigator available/>);
  setRecording(null);
  expect(html).toContain('Позиция в записи');
  expect(html).toContain('0:30 / 1:30');
  expect(html).not.toContain('<audio');
 });
});
