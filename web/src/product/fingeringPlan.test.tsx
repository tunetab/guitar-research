import {describe,it,expect} from 'vitest';
import {renderToStaticMarkup} from 'react-dom/server';
import type {ScoreEvent} from './fragmentTypes';
import {planFingering} from './fingeringPlan';
import {InteractiveFretboard} from './InteractiveFretboard';
const n=(string:number,fret:number)=>({string,fret,midi:45+fret,note:'A',techniques:[]});
const e=(notes:ScoreEvent['notes'],tick=0):ScoreEvent=>({notes,tick,duration:960});
describe('sequence fingering',()=>{
 it('retains a safe previous finger, then releases it for an open-string attack',()=>{
  const frames=planFingering([e([n(6,5)]),e([n(5,7)],960),e([n(6,5)],1920),e([n(6,0)],2880)]);
  expect(frames[1].hold.find(h=>h.string===6)?.retained).toBe(true);
  expect(frames[3].hold.some(h=>h.string===6)).toBe(false);
  expect(frames[3].pick[0].fret).toBe(0);
 });
 it('releases a retained finger when it is needed elsewhere and keeps chord attacks simultaneous',()=>{
  const frames=planFingering([e([n(6,5)]),e([n(5,5),n(4,7)],960)]);
  expect(frames[1].hold.some(h=>h.string===6)).toBe(false);
  expect(frames[1].pick).toHaveLength(2);
  expect(frames[1].hold.map(h=>h.finger)).toEqual([1,3]);
 });
 it('does not assign a fretting finger to muted or percussion attacks',()=>{
  const [frame]=planFingering([e([{...n(2,0),dead:true},{...n(1,46),percussion:true}])]);
  expect(frame.hold).toEqual([]);
  expect(frame.pick).toHaveLength(1);
 });
 it('renders finger numbers, open attacks, next action and accessible independent overlays',()=>{
  const html=renderToStaticMarkup(<InteractiveFretboard events={[e([n(5,0),n(4,7)]),e([n(3,9)],960)]} eventIndex={0}/>);
  expect(html).toContain('Hold · держать');expect(html).toContain('Pick · извлечь');
  expect(html).toContain('держать пальцем 1');expect(html).toContain('открытая, извлечь сейчас');
  expect(html).toContain('Далее:');expect(html).toContain('пальцы исполнителя не установлены');
 });
 it('shows optional source positions without mandatory holds in free response',()=>{
  const html=renderToStaticMarkup(<InteractiveFretboard events={[e([n(4,7)])]} eventIndex={0} region="free"/>);
  expect(html).toContain('необязательная позиция исходного фрагмента');
  expect(html).toContain('обязательных нот нет');
  expect(html).not.toContain('держать пальцем');
  expect(html).not.toContain('извлечь сейчас');
 });

 it('releases positions with no sustained duration or upcoming reuse',()=>{
  const frames=planFingering([e([n(6,5)]),e([n(5,7)],960),e([],1920)]);
  expect(frames[1].hold.some(h=>h.string===6)).toBe(false);
  expect(frames[2].hold).toEqual([]);
 });

});
