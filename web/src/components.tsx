import {useEffect, useState, type ReactNode} from 'react';
import type {LessonBlock} from './types';
import {BlockVisual} from './visuals';
export function useLoad<T>(loader: (signal: AbortSignal) => Promise<T>, key: string) {
  const [state, setState] = useState<{data?: T; error?: string; loading: boolean}>({loading:true});
  useEffect(() => {
    const controller = new AbortController();
    setState({loading:true});
    loader(controller.signal).then(data => {if (!controller.signal.aborted) setState({data, loading:false});})
      .catch(error => {if (!controller.signal.aborted) setState({error: String(error.message || error), loading:false});});
    return () => controller.abort();
  // The key describes the loader's inputs.
  }, [key]);
  return state;
}
export function Icon({name, size=20}: {name: string; size?: number}) {
  const paths: Record<string, ReactNode> = {
    wave: <><path d="M2 12h3l2-7 4 14 3-16 3 12 2-3h3"/></>,
    grid: <><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></>,
    activity: <path d="M2 12h5l3-8 4 16 3-8h5"/>,
    book: <><path d="M12 6c-3-3-7-3-10-2v14c4-1 7 0 10 3 3-3 6-4 10-3V4c-3-1-7-1-10 2z"/><path d="M12 6v15"/></>,
    arrow: <><path d="M4 12h15m-6-6 6 6-6 6"/></>,
    file: <><path d="M5 2h10l5 5v15H5z"/><path d="M14 2v6h6M8 13h8m-8 4h8"/></>,
    layers: <><path d="m2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5"/></>,
    flask: <><path d="M9 3h6m-5 0v7l-6 9c-1 2 0 3 2 3h12c2 0 3-1 2-3l-6-9V3M7 16h10"/></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] || paths.file}</svg>;
}
export function LoadState({loading,error}: {loading:boolean; error?:string}) {
  if (loading) return <div className="notice" role="status">Loading workspace…</div>;
  if (error) return <div className="notice error" role="alert">Could not load workspace. Check the backend connection. <small>{error}</small></div>;
  return null;
}
export function LessonBlockView({block}: {block: LessonBlock}) {
  const [revealed,setRevealed] = useState(false);
  const label = block.type.replaceAll('_',' ');
  return <article className={'lesson-block block-' + block.type.toLowerCase()}><div className="eyebrow">{label}</div>
    {block.title && <h3>{block.title}</h3>}
    {block.type === 'HINT' ? <><button className="subtle" onClick={()=>setRevealed(!revealed)}>{revealed?'Hide hint':'Reveal hint'}</button>{revealed && <p>{block.text}</p>}</> : <p>{block.text}</p>}
    <BlockVisual block={block}/>
    {Array.isArray(block.evidence) && block.evidence.length>0 && <details className="evidence"><summary>Evidence references</summary><ul>{block.evidence.map((e,i)=><li key={i}>{String(e)}</li>)}</ul></details>}
  </article>;
}
