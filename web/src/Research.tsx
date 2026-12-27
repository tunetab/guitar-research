import React from 'react';

import {Routes, Route, useLocation} from 'react-router-dom';
import {AudioPlayer, Waveform} from './visuals';
import {TrackForm} from './TrackForm';
import {api, type Workspace} from './api';
import {Icon, LoadState, LessonBlockView, useLoad} from './components';
import {workspaceFromPath, humanize} from './format';



function Shell({children}: {children: React.ReactNode}) {
  const path = useLocation().pathname.split('/').filter(Boolean).slice(1);
  const space: Workspace = workspaceFromPath('/'+path.join('/'));
  return <div className="shell"><aside className="sidebar">
    <a className="brand" href="/research"><span className="brand-mark"><Icon name="wave" size={27}/></span><span>Guitar Lab<small>RESEARCH STUDIO</small></span></a>
    <div className="nav-label">WORKSPACE</div>
    <nav aria-label="Workspace">
      {[['','grid','Track setup'],['runs/'+space,'activity','Agent run'],['lessons/'+space,'book','Lesson']].map(([href,icon,label])=><a key={label} href={'/research'+(href?'/'+href:'')} className={(path.join('/')===href || (!path.length && !href))?'active':''}><Icon name={icon}/>{label}</a>)}
    </nav>
    <div className="sidebar-foot"><span className="status-dot"/> Local workspace</div>
  </aside><main><header className="topbar"><span>Guitar Lab <span className="slash">/</span> {path[0]==='runs'?'Agent run':path[0]==='lessons'?'Lesson':'Track setup'}</span><span className="local-pill"><span className="status-dot"/> Local studio</span></header>{children}</main></div>;
}
function Setup() {
  const track = useLoad(signal=>api.track('demo',signal),'demo-track');
  const context = useLoad(signal=>api.context(signal),'research-context');
  const audio = (context.data?.analysis as {audio?:{waveform?:number[]}}|undefined)?.audio;
  const duration = (context.data?.facts as {audio?:{duration_seconds?:number}}|undefined)?.audio?.duration_seconds;
  return <div className="page"><div className="eyebrow accent">WORKSPACE / 01</div><h1>Track setup</h1>
    <p className="lead">Explore a track, inspect the analysis, and open its learning material.</p>
    <section className="hero"><div className="hero-copy"><span className="tag"><Icon name="flask" size={15}/> Research workspace</span><h2>Music analysis studio</h2><p>Review locally available source material and follow the research workflow from evidence to lesson.</p><div className="actions"><a className="button primary" href="/research/runs/research">Open research run <Icon name="arrow" size={17}/></a><a className="button" href="/research/lessons/research">Open research lesson</a></div></div><div className="hero-art" aria-hidden="true">{Array.from({length:34},(_,i)=><i key={i} style={{height: 12+Math.abs(Math.sin(i*1.7)*Math.cos(i*.19))*102}}/>)}</div></section>
    <TrackForm/>
    {audio?.waveform && duration && <section className="panel recording"><div className="eyebrow">LOCAL RESEARCH AUDIO</div><h2>Recording overview</h2><Waveform values={audio.waveform} duration={duration}/><p className="muted">Peak envelope · {duration.toFixed(1)} seconds · alignment unverified</p><AudioPlayer/></section>}
    <div className="section-heading"><div><div className="eyebrow">AVAILABLE WORKSPACE</div><h2>Demo track</h2></div></div>
    <LoadState {...track}/>{track.data && <section className="panel track"><div className="tile-icon"><Icon name="wave" size={27}/></div><div className="grow"><h3>{track.data.title}</h3><p>{track.data.artist}</p><div className="source-list">{track.data.sources?.map(s=><span className="tag" key={s.id}><Icon name="file" size={14}/>{s.filename}</span>)}</div></div><a className="button" href="/research/runs/demo">View run <Icon name="arrow" size={16}/></a></section>}
  </div>;
}
function RunPage() {
  const space = workspaceFromPath(useLocation().pathname.replace(/^\/research/, ""));
  const run=useLoad(signal=>api.run(space,signal),space+'-run');
  const events=useLoad(signal=>api.events(space,signal),space+'-events');
  const [selected,setSelected]=React.useState<string>();
  const current=events.data?.find(e=>e.id===selected);
  return <div className="page"><div className="eyebrow accent">WORKSPACE / 02</div><h1>Agent run</h1><p className="lead">Inspect the execution record and the evidence produced at each step.</p>
    <LoadState {...run}/>{run.data && <section className="panel"><div className="row"><h2>Run overview</h2><span className="tag">{run.data.status}</span></div><p className="muted">{run.data.id}</p>
      {run.data.metrics && <div className="metrics">{Object.entries(run.data.metrics).map(([k,v])=><div key={k}><small>{humanize(k)}</small><strong>{v == null ? "Not available" : String(v)}</strong></div>)}</div>}
      {run.data.error && <p role="alert">{run.data.error}</p>}<a className="button primary" href={'/research/lessons/'+space}>Open lesson <Icon name="arrow" size={16}/></a></section>}
    <div className="section-heading"><div><div className="eyebrow">EXECUTION LOG</div><h2>Agent events</h2></div></div><LoadState {...events}/>
    {events.data && <div className="event-layout"><div className="event-list">{events.data.map(e=><button key={e.id} className={'event '+(e.id===selected?'chosen':'')} onClick={()=>setSelected(e.id)}><Icon name="activity"/><span><strong>{e.type}</strong><small>{e.timestamp}</small></span></button>)}</div><div className="panel"><h3>Event details</h3>{current?<pre>{JSON.stringify(current.payload,null,2)}</pre>:<p className="muted">Select an event to inspect its payload.</p>}</div></div>}
  </div>;
}
function LessonPage() {
  const space = workspaceFromPath(useLocation().pathname.replace(/^\/research/, ""));
  const lesson=useLoad(signal=>api.lesson(space,signal),space+'-lesson');
  return <div className="page"><div className="eyebrow accent">WORKSPACE / 03</div><LoadState {...lesson}/>{lesson.data && <><h1>{lesson.data.title}</h1><p className="lead">{lesson.data.description}</p><nav className="section-nav" aria-label="Lesson sections">{lesson.data.sections.map(s=><a href={'#'+s.id} key={s.id}>{s.title}</a>)}</nav>
    {lesson.data.sections.map((section,i)=><section className="lesson-section" id={section.id} key={section.id}><div className="eyebrow">SECTION {String(i+1).padStart(2,'0')}</div><h2>{section.title}</h2><div className="blocks">{section.blocks.map((block,j)=><LessonBlockView key={j} block={block}/>)}</div></section>)}</>}</div>;
}
export function Research(){return <Shell><Routes><Route path='/research' element={<Setup/>}/><Route path='/research/runs/:workspace' element={<RunPage/>}/><Route path='/research/lessons/:workspace' element={<LessonPage/>}/><Route path='*' element={<Setup/>}/></Routes></Shell>}
