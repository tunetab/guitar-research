import {describe, expect, it} from 'vitest';
import {modeLink, roleClass, roleLabel} from './ExploreMap';

describe('Explore role presentation', () => {
  it.each([
    ['Точное исполнение', 'Точное исполнение', 'exact'],
    ['Характерная фраза', 'Характерная фраза', 'signature'],
    ['Импровизация', 'Импровизация', 'improv'],
    ['SIGNATURE_PHRASE', 'Характерная фраза', 'signature'],
  ])('supports the role %s', (role, label, style) => {
    expect(roleLabel(role)).toBe(label);
    expect(roleClass(role)).toBe(style);
  });

  it('preserves an unrecognized role label for inspection', () => {
    expect(roleLabel('OTHER')).toBe('OTHER');
  });
});

describe('Explore curriculum destinations', () => {
  it.each([
    ['ear', '/learn/ear'],
    ['EAR', '/learn/ear'],
    ['IMPROVISATION', '/learn/improvisation'],
    ['PRACTICE', '/learn/practice'],
  ])('routes %s to its learning mode', (mode, destination) => {
    expect(modeLink(mode)).toBe(destination);
  });
});
