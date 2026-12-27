import {describe, expect, it} from 'vitest';
import {audibleExamples, exercises, pedagogyLesson} from './pedagogy';

describe('offline teaching material', () => {
  it('provides a sequenced curriculum with observable goals', () => {
    expect(pedagogyLesson.prerequisites.length).toBeGreaterThan(0);
    expect(pedagogyLesson.objectives.length).toBeGreaterThan(0);
    expect(pedagogyLesson.sequence.length).toBeGreaterThanOrEqual(5);
    for (const step of pedagogyLesson.sequence) {
      expect(step.goal.length).toBeGreaterThan(0);
      expect(step.steps.length).toBeGreaterThan(0);
      expect(step.completeWhen.length).toBeGreaterThan(0);
    }
  });

  it('resolves every teaching reference and gives actionable checks', () => {
    const ids = new Set(audibleExamples.map(e => e.id));
    expect(ids.size).toBe(audibleExamples.length);
    for (const concept of pedagogyLesson.concepts) {
      expect(ids.has(concept.exampleId)).toBe(true);
      expect([concept.plainLanguage, concept.hear, concept.try, concept.check].every(Boolean)).toBe(true);
    }
    for (const exercise of exercises) {
      expect(ids.has(exercise.exampleId)).toBe(true);
      expect([exercise.goal, exercise.instruction, exercise.success, exercise.transfer].every(Boolean)).toBe(true);
    }
  });

  it('keeps all example positions playable in standard tuning', () => {
    const openMidi = [64, 59, 55, 50, 45, 40];
    for (const example of audibleExamples) {
      for (const note of example.notes) {
        expect(note.string).toBeGreaterThanOrEqual(1);
        expect(note.string).toBeLessThanOrEqual(6);
        expect(note.fret).toBeGreaterThanOrEqual(0);
        expect(openMidi[note.string - 1] + note.fret).toBe(note.midi);
      }
    }
  });
});

describe('worked musical variations', () => {
  it('keeps the shifted attack within the same four-beat bar', () => {
    const model = audibleExamples.find(e => e.id === 'gesture-model')!;
    const shifted = audibleExamples.find(e => e.id === 'gesture-rhythm')!;
    const attacks = (events: typeof model.events) => {
      let beat = 0;
      return events.flatMap(e => {
        const start = beat;
        beat += e.beats;
        return e.midi === null ? [] : [{ midi: e.midi, start }];
      });
    };
    expect(model.events.reduce((sum, e) => sum + e.beats, 0)).toBe(4);
    expect(shifted.events.reduce((sum, e) => sum + e.beats, 0)).toBe(4);
    expect(attacks(model.events)).toEqual([{ midi: 45, start: 0 }, { midi: 52, start: 1 }, { midi: 45, start: 2 }]);
    expect(attacks(shifted.events)).toEqual([{ midi: 45, start: 0 }, { midi: 52, start: 1.5 }, { midi: 45, start: 2 }]);
  });
});
