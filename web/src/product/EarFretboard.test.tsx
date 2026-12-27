import {describe,expect,it} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import {EarFretboard,EarNotation,earDegree,earNoteName,localFretboardRange} from './EarFretboard';

describe('ear fretboard',()=>{
 it('focuses on material bounds with real string and fret numbers',()=>{
  const layer={id:'a',label:'Опора',positions:[{string:4,fret:16,midi:66,role:'tone'}]};
  expect(localFretboardRange(layer)).toEqual({frets:[14,19],strings:[1,6]});
  const html=renderToStaticMarkup(<EarFretboard tuning={[64,59,55,50,45,40]}
   fretRange={[15,17]} stringRange={[4,4]} layers={[layer]}/>);
  expect(html).toContain('Струна 4, лад 16');
  expect(html).not.toContain('Струна 1,');
  expect(localFretboardRange({...layer,positions:[{string:6,fret:0,midi:40,role:'tone'}]}))
   .toEqual({frets:[0,5],strings:[1,6]});
 });
 it('uses sounding tuning and only marks matching positions',()=>{
  const html=renderToStaticMarkup(<EarFretboard tuning={[64,59,55,50,45,38]} fretRange={[0,2]} rootMidi={38} labelMode="degree" layers={[{id:'a',label:'Тоны',positions:[{string:6,fret:2,midi:40,role:'tone'},{string:1,fret:1,midi:99,role:'tone'}]}]}/>);
  expect(html).toContain('Струна 6, лад 2, E, tone');
  expect(html.match(/ear-fret ear-marked/g)).toHaveLength(1);
  expect(html).not.toContain('F, tone');
  expect(html).toContain('Струна 6, лад 0, D');
 });
 it('shades search regions without claiming exact notes',()=>{
  const html=renderToStaticMarkup(<EarFretboard tuning={[64,59,55,50,45,40]} fretRange={[0,3]} layers={[{id:'r',label:'Поиск',positions:[],region:{minFret:1,maxFret:2,strings:[1]}}]}/>);
  expect(html.match(/ear-fret ear-region/g)).toHaveLength(2);
  expect(html).not.toContain('ear-marked');
  expect(html).toContain('область: Поиск');
 });
 it('labels degrees relative to the supplied root',()=>{
  expect(earNoteName(61)).toBe('C♯');
  expect(earDegree(61,57)).toBe('3');
  expect(earDegree(60,57)).toBe('♭3');
 });
 it('identifies written guitar transposition',()=>{
  expect(renderToStaticMarkup(<EarNotation notes={[40,null,64]}/>)).toContain('звучит на октаву ниже');
  expect(renderToStaticMarkup(<EarNotation notes={[40]} guitarWritten={false}/>)).toContain('Концертная высота');
 });
});
