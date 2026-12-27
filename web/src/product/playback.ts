export interface PlaybackState {
  playing: boolean;
  position: number;
  duration: number;
}

export interface PlaybackSource {
  owner: object;
  title: string;
  kind: string;
  read: () => PlaybackState;
  toggle: () => void;
  seek?: (seconds: number) => void;
}

let active: PlaybackSource | null = null;
let recording: PlaybackSource | null = null;
export function setRecording(source: PlaybackSource | null) { recording = source; }
export function getRecording() { return recording; }
const listeners = new Set<() => void>();
export function subscribePlayback(listener: () => void) { listeners.add(listener); return () => { listeners.delete(listener); }; }
export function setPlayback(source: PlaybackSource) { active = source; listeners.forEach(f=>f()); }
export function getPlayback() { return active; }
export function clearPlayback(owner: object) { if (active?.owner === owner) { active = null; listeners.forEach(f=>f()); } }
export function requestFullTrack() { window.dispatchEvent(new Event('guitar-lab:full-track')); }
