import {describe, expect, it} from 'vitest';
import {buildFragmentLesson, deriveFragmentTeaching, type RawCatalogFragment} from './fragmentLesson';

describe('GP3 fragment teaching', () => {
  it('groups actual chord notes and preserves the gap before the next event', () => {
    const note = {measure: 1, voice: 0, beat_index: 0, start_tick: 0, duration_ticks: 960, string: 5, fret: 0, midi: 45, techniques: []};
    const raw: RawCatalogFragment = {
      id: 'riff', label: 'Candidate', source_track_id: '2', source_track_name: 'Guitar I', measure_start: 1, measure_end: 1,
      tempo_bpm: 72, ticks_per_quarter: 960, selection_evidence: 'Local score', events_truncated: true,
      events: [note, {...note, string: 4, fret: 7, midi: 57, techniques: ['ghostNote']}, {...note, beat_index: 2, start_tick: 1920, midi: 48, fret: 3}],
    };
    const lesson = buildFragmentLesson(raw);
    expect(lesson.events.map(e => e.notes.length)).toEqual([2, 0, 1]);
    expect(lesson.events[1]).toEqual({tick: 960, duration: 960, notes: []});
    expect(lesson.hints[0].text).toContain('созвучие');
    expect(lesson.hints[1].text).toContain('малая терция вверх');
    expect(lesson.techniques[0].name).toBe('ghostNote');
    expect(lesson.audioStart).toBeNull();
    expect(lesson.description).toContain('внутри созвучия');
    expect(lesson.improvisation.constraint).toContain('A2, A3, C3');
  });
  it('does not invent a melodic interval for one chord or a note for silence', () => {
    const single = deriveFragmentTeaching({events: [{notes: [{string: 5, fret: 0, midi: 45}, {string: 4, fret: 7, midi: 57}]}]});
    expect(single.hints[1].text).toContain('одно звучащее событие');
    const silent = deriveFragmentTeaching({events: [{notes: []}]});
    expect(silent.hints).toEqual([]);
    expect(silent.summary).toContain('нет звучащих нот');
  });
  it('keeps muted attacks unpitched, sustains ties, and excludes percussion from guitar playback', () => {
    const note = {measure: 1, voice: 0, beat_index: 0, start_tick: 0, duration_ticks: 960, string: 5, fret: 0, midi: 45, type: 'normal', techniques: []};
    const raw: RawCatalogFragment = {
      id: 'rhythm', label: 'Candidate', source_track_id: '2', source_track_name: 'Guitar I', measure_start: 1, measure_end: 1,
      tempo_bpm: 72, ticks_per_quarter: 960, selection_evidence: 'Local', events_truncated: false, duration_ticks: 3840,
      events: [note, {...note, beat_index: 1, start_tick: 960, type: 'tie'}, {...note, beat_index: 2, start_tick: 1920, midi: 59, type: 'dead'}],
      accompaniment: [{source_track_id: '2', percussion: false, events: [note]}, {source_track_id: '4', percussion: true, events: [{...note, fret: 46, midi: 99}]}, {source_track_id: '3', percussion: false, events: [note]}],
    };
    const lesson = buildFragmentLesson(raw);
    expect(lesson.events.flatMap(e => e.notes).length).toBe(2);
    expect(lesson.events[0].notes[0].durationTicks).toBe(1920);
    expect(lesson.events.flatMap(e => e.notes).find(n => n.dead)?.note).toBe('×');
    expect(lesson.notes.map(n => n.midi)).toEqual([45]);
    expect(lesson.improvisation.constraint).not.toContain('B3');
    expect(lesson.accompanimentEvents?.flatMap(e => e.notes).length).toBe(1);
    expect(lesson.accompanimentEvents?.flatMap(e => e.notes).some(n => n.percussion)).toBe(false);
    expect(lesson.accompanimentEvents?.flatMap(e => e.notes)[0].voice).toBe('lead');
    expect(lesson.events.flatMap(e => e.notes)[0].voice).toBe('rhythm');
    expect(lesson.solution).toContain('2: ×: приглушённая атака');
    expect(lesson.solution).toContain('3: пауза');
    expect(lesson.improvisation.prompt).toContain('замени последнее звучащее событие первым');
    expect(lesson.durationTicks).toBe(3840);
    expect(lesson.events.at(-1)).toEqual({tick: 2880, duration: 960, notes: []});
  });

});
