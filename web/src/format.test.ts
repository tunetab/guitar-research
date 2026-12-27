import {describe, expect, it} from 'vitest';
import {humanize, workspaceFromPath} from './format';
describe('workspace routing', () => {
  it('resolves research and demo paths', () => {
    expect(workspaceFromPath('/runs/research')).toBe('research');
    expect(workspaceFromPath('/lessons/demo')).toBe('demo');
    expect(workspaceFromPath('/')).toBe('demo');
  });
});
describe('labels', () => {
  it('formats block and metric names', () => {
    expect(humanize('AUDIO_FRAGMENT')).toBe('AUDIO FRAGMENT');
    expect(humanize('inputTokens')).toBe('input Tokens');
  });
});
import {validListeningRange} from './format';
describe('manual listening bounds', () => {
  it('accepts a bounded range and rejects invalid input', () => {
    expect(validListeningRange('0','10',12)).toBe(true);
    for (const [a,b] of [['','2'],['2','1'],['-1','2'],['1','13'],['NaN','2']]) {
      expect(validListeningRange(a,b,12)).toBe(false);
    }
    expect(validListeningRange('0','2',NaN)).toBe(false);
  });
});
