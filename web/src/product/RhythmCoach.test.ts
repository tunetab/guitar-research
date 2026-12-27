import {describe,expect,it} from 'vitest';
import {rhythmCount} from './RhythmCoach';

describe('rhythmCount',()=>{
 it('counts beats and subdivisions without rounding tuplets',()=>{
  expect(rhythmCount(0,960)).toBe('1');
  expect(rhythmCount(480,960)).toBe('1 и');
  expect(rhythmCount(720,960)).toBe('1 а');
  expect(rhythmCount(1200,960)).toBe('2 е');
  expect(rhythmCount(320,960)).toBe('1 + 1/3');
 });
});
