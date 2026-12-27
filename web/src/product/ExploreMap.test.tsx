import {describe, expect, it} from 'vitest';
import {modeLink, roleClass, roleLabel} from './ExploreMap';

describe('Explore educational roles',()=>{
  it('labels the three teaching roles independently of color',()=>{
    expect(roleLabel('EXACT_REPRODUCTION')).toBe('Точное исполнение');
    expect(roleLabel('SIGNATURE_PHRASE')).toBe('Характерная фраза');
    expect(roleLabel('IMPROVISATION')).toBe('Импровизация');
    expect(roleClass('EXACT_REPRODUCTION')).toBe('exact');
    expect(roleClass('SIGNATURE_PHRASE')).toBe('signature');
    expect(roleClass('IMPROVISATION')).toBe('improv');
  });
  it('links to existing learning modes',()=>{
    expect(modeLink('EAR')).toBe('/learn/ear');
    expect(modeLink('PRACTICE')).toBe('/learn/practice');
    expect(modeLink('IMPROVISATION')).toBe('/learn/improvisation');
  });
});
