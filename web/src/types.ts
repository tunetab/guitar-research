export interface TrackSource { id: string; type: string; filename: string; contentType: string; storageKey: string }
export interface Track { id: string; title: string; artist: string; sources: TrackSource[]; createdAt: string }
export interface RunMetrics { inputTokens: number; outputTokens: number; toolCalls: number; durationMs: number; estimatedCostUsd: number }
export interface AnalysisRun { id: string; trackId: string; status: string; configuration: Record<string, unknown>; createdAt: string; startedAt?: string; finishedAt?: string; metrics?: RunMetrics; error?: string }
export interface AgentEvent { id: string; runId: string; timestamp: string; type: string; payload: Record<string, unknown> }
export type BlockType = 'THEORY' | 'EXERCISE' | 'HINT' | 'AUDIO_FRAGMENT' | 'TAB_FRAGMENT' | 'FRETBOARD' | 'CHORD_DIAGRAM' | 'JAM';
export interface LessonBlock { type: BlockType | string; title?: string; text?: string; [key: string]: unknown }
export interface LessonSection { id: string; title: string; blocks: LessonBlock[] }
export interface Lesson { id: string; trackId: string; analysisRunId: string; title: string; description: string; sections: LessonSection[] }
