export function humanize(value: string): string {
  return value.replaceAll('_', ' ').replace(/([a-z])([A-Z])/g, '$1 $2');
}
export function workspaceFromPath(path: string): 'demo' | 'research' {
  return path.split('/').filter(Boolean)[1] === 'research' ? 'research' : 'demo';
}
export function validListeningRange(start: string, end: string, duration: number): boolean {
  const a = Number(start), b = Number(end);
  return start.trim() !== '' && end.trim() !== '' && Number.isFinite(duration)
    && Number.isFinite(a) && Number.isFinite(b) && a >= 0 && b > a && b <= duration;
}
