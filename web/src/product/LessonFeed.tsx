import {useEffect,useRef,useState} from 'react';
import {Link} from 'react-router-dom';
import {Artwork} from './Artwork';
import './lesson-feed.css';

type GeneratedSummary={id:string;metadata:{title:string;artist:string}};
export type FeedLesson={id:string;title:string;artist:string;path:string;kind:'studio'|'generated'};

export function feedLessons(generated:GeneratedSummary[]):FeedLesson[]{
 return generated.map(item=>({id:item.id,title:item.metadata.title,artist:item.metadata.artist,
   path:'/lessons/'+encodeURIComponent(item.id)+'/'+'explore',
   kind:'generated' as const}));
}

function Cover({lesson,index}:{lesson:FeedLesson;index:number}){
 if(lesson.kind==='studio')return <div className="feed-cover"><Artwork/></div>;
 return <div className={'feed-cover feed-cover-generated cover-tone-'+index%4} aria-hidden="true">
  <div className="feed-disc"><i/></div><span className="feed-cover-mark">GL / SOUND STUDIES</span>
 </div>;
}

export function LessonFeed({started}:{current:string;started:boolean}){
 const [generated,setGenerated]=useState<GeneratedSummary[]>([]);
 const [status,setStatus]=useState<'loading'|'ready'|'error'>('loading');
 const [attempt,setAttempt]=useState(0);
 const rail=useRef<HTMLDivElement>(null);
 const [edges,setEdges]=useState({left:false,right:false});
 const publicDemo=import.meta.env.VITE_PUBLIC_DEMO==='true';
 useEffect(()=>{
  if(publicDemo)return;
  const controller=new AbortController();
  fetch('/api/generated',{signal:controller.signal})
   .then(r=>{if(!r.ok)throw Error('catalog');return r.json() as Promise<GeneratedSummary[]>;})
   .then(items=>{
    if(!Array.isArray(items)||items.some(i=>!i||typeof i.id!=='string'||
      typeof i.metadata?.title!=='string'||typeof i.metadata?.artist!=='string'))throw Error('catalog');
    setGenerated(items);setStatus('ready');
   }).catch(()=>{if(!controller.signal.aborted)setStatus('error');});
  return ()=>controller.abort();
 },[attempt,publicDemo]);
 const lessons=feedLessons(generated);
 useEffect(()=>{
  const el=rail.current;
  if(!el)return;
  function update(){if(el)setEdges({left:el.scrollLeft>2,right:el.scrollLeft+el.clientWidth<el.scrollWidth-2});}
  update();
  const observer=new ResizeObserver(update);
  observer.observe(el);
  el.addEventListener('scroll',update,{passive:true});
  return ()=>{observer.disconnect();el.removeEventListener('scroll',update);};
 },[lessons.length]);
 function scroll(direction:number){
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  rail.current?.scrollBy({left:direction*(rail.current.clientWidth*.8),behavior:reduced?'instant':'smooth'});
 }
 return <section className="lesson-feed" aria-labelledby="lesson-feed-title">
  <div className="feed-heading"><div><span className="micro">БИБЛИОТЕКА GUITAR LAB</span>
   <h1 id="lesson-feed-title">Доступные уроки</h1>
   <p>Выбери композицию и начни музыкальное исследование.</p></div>
   {(edges.left||edges.right)&&<div className="feed-controls" aria-label="Прокрутка уроков">
    <button type="button" disabled={!edges.left} onClick={()=>scroll(-1)} aria-label="Предыдущие уроки">←</button>
    <button type="button" disabled={!edges.right} onClick={()=>scroll(1)} aria-label="Следующие уроки">→</button>
   </div>}
  </div>
  <div className="feed-rail" ref={rail}>
   {lessons.map((lesson,index)=><article className="feed-card" key={lesson.kind+lesson.id}>
    <Cover lesson={lesson} index={index}/>
    <div className="feed-card-copy"><span className="feed-type">ГИТАРНЫЙ УРОК</span>
     <h2>{lesson.title}</h2><p>{lesson.artist}</p>
     <Link className="feed-open" to={lesson.path}>
      {lesson.kind==='studio'&&started?'Продолжить урок':'Открыть урок'} <span aria-hidden="true">↗</span>
     </Link>
    </div>
   </article>)}
  </div>
  {!publicDemo&&status==='loading'&&<p className="feed-status" role="status">Загружаем остальные уроки…</p>}
  {!publicDemo&&status==='error'&&<p className="feed-status" role="status">Не удалось загрузить остальные уроки. <button type="button"
   onClick={()=>{setStatus('loading');setAttempt(n=>n+1);}}>Повторить</button></p>}
 </section>;
}
