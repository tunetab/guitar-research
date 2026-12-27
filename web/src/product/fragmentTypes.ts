import type {SharedFragment} from './lesson';
import type {GuitarVoice} from './scoreSound';

export interface ScoreEvent {
  tick: number;
  duration: number;
  notes: {string: number; fret: number; midi: number; note: string; techniques: string[]; dead?: boolean; percussion?: boolean; voice?: GuitarVoice; durationTicks?: number}[];
}
export interface ScoreFragment extends SharedFragment {
  events: ScoreEvent[];
  durationTicks?: number;
  accompanimentEvents?: ScoreEvent[];
  bpm: number;
  ticksPerQuarter: number;
  trackId: string;
  measureStart: number;
  measureEnd: number;
  audioStart: number | null;
  audioEnd: number | null;
  evidence: string;
}
