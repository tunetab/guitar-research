import type {AgentEvent, AnalysisRun, Lesson, Track} from './types';
export type Workspace = 'demo' | 'research';
async function request<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch('/api/' + path, {signal});
  if (!response.ok) throw new Error('Backend returned ' + response.status);
  return response.json() as Promise<T>;
}
export const api = {
  track: (space: Workspace, signal?: AbortSignal) => request<Track>(space + '/track', signal),
  run: (space: Workspace, signal?: AbortSignal) => request<AnalysisRun>(space + '/run', signal),
  events: (space: Workspace, signal?: AbortSignal) => request<AgentEvent[]>(space + '/events', signal),
  lesson: (space: Workspace, signal?: AbortSignal) => request<Lesson>(space + '/lesson', signal),
  context: (signal?: AbortSignal) => request<Record<string, unknown>>('research/context', signal),
};
