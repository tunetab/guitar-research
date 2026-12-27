import {afterEach, describe, expect, it, vi} from 'vitest';
import {emptyEarProgress, earStorageKey, guidedHints, isEarComplete, readEarProgress, writeEarProgress} from './earTypes';
import {sliceScoreFragment} from './FragmentAudioPlayer';
import type {ScoreFragment} from './fragmentTypes';

afterEach(() => vi.unstubAllGlobals());

describe('Ear progress persistence', () => {
  it('preserves previously revealed hints when migrating to the guided lesson', () => {
    const old={...emptyEarProgress(),revealed:{opening:['anchor','rhythm'],ending:['direction']},
      hidden:{opening:['rhythm']}};
    expect(guidedHints(old)).toEqual(['opening:anchor','ending:direction']);
    expect(guidedHints({...old,guided:['opening:anchor']})).toEqual(['opening:anchor']);
  });
  it('requires every mandatory fragment to be completed', () => {
    const done={...emptyEarProgress(),done:true};
    expect(isEarComplete({riff:done},['riff','rhythm'])).toBe(false);
    expect(isEarComplete({riff:done,rhythm:done},['riff','rhythm'])).toBe(true);
    expect(isEarComplete({},[])).toBe(false);
  });
  function storage() {
    const values = new Map<string, string>();
    const localStorage = {
      getItem: (key: string) => values.get(key) ?? null,
      setItem: (key: string, value: string) => {values.set(key, value);},
    };
    vi.stubGlobal('localStorage', localStorage);
    return values;
  }

  it('round-trips reveals, hidden hints, active hint, and assessment per fragment', () => {
    const values = storage();
    expect(readEarProgress()).toEqual({});
    const progress = {
      riff: {...emptyEarProgress(), part: 'opening', started: true,
        revealed: {opening: ['anchor', 'rhythm']}, hidden: {opening: ['anchor']},
        active: {opening: 'rhythm'}, assessment: [0, 2]},
      'solo-a': {...emptyEarProgress(), done: true, started: true},
    };
    writeEarProgress(progress);
    expect(values.has(earStorageKey)).toBe(true);
    expect(readEarProgress()).toEqual(progress);
    expect(emptyEarProgress().revealed).not.toBe(emptyEarProgress().revealed);
  });

  it('tolerates malformed or unavailable storage', () => {
    const values = storage();
    for (const raw of ['{', 'null', '[]', '42']) {
      values.set(earStorageKey, raw);
      expect(readEarProgress()).toEqual({});
    }
    vi.stubGlobal('localStorage', {
      getItem: () => {throw Error('blocked');},
      setItem: () => {throw Error('blocked');},
    });
    expect(readEarProgress()).toEqual({});
    expect(() => writeEarProgress({})).not.toThrow();
  });
});


function scoreFixture(events: ScoreFragment['events'], durationTicks: number): ScoreFragment {
  return {
    id: 'test', title: 'Test', source: 'Synthetic fixture', description: 'Synthetic fixture',
    notes: [], hints: [], solution: '', fingering: '', techniques: [],
    practice: {goal: '', steps: [], completeWhen: ''},
    improvisation: {constraint: '', prompt: '', success: ''}, jamPromptId: '',
    trackId: 'test', measureStart: 1, measureEnd: 1, audioStart: null, audioEnd: null,
    evidence: 'Synthetic fixture', bpm: 100, ticksPerQuarter: 240, durationTicks, events,
  };
}

describe('Ear audio slices', () => {
  it('rebases attacks, clips note tails and leaves the source unchanged', () => {
    const source = scoreFixture([
        {tick: 0, duration: 120, notes: []},
        {tick: 240, duration: 120, notes: [
          {string: 1, fret: 0, midi: 64, note: 'E4', techniques: [], durationTicks: 120},
        ]},
        {tick: 480, duration: 240, notes: [
          {string: 2, fret: 5, midi: 64, note: 'E4', techniques: [], durationTicks: 300},
        ]},
        {tick: 720, duration: 240, notes: []},
      ], 960);
    const before = structuredClone(source);
    const slice = sliceScoreFragment(source, 240, 600);
    expect(slice.id).toBe('test@240-600');
    expect(slice.durationTicks).toBe(360);
    expect(slice.events.map(e => [e.tick, e.duration])).toEqual([[0, 120], [240, 120]]);
    expect(slice.events[1].notes[0].durationTicks).toBe(120);
    expect(source).toEqual(before);
  });

  it('includes the start boundary and excludes the end boundary', () => {
    const source = scoreFixture([
      {tick: 0, duration: 240, notes: []},
      {tick: 240, duration: 240, notes: []},
    ], 480);
    expect(sliceScoreFragment(source, 0, 240).events.map(e => e.tick)).toEqual([0]);
    expect(sliceScoreFragment(source, 240, 480).events.map(e => e.tick)).toEqual([0]);
  });
});
