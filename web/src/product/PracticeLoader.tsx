import {useEffect,useState} from 'react';
import {PracticeStudio} from './PracticeStudio';
import {buildFragmentLesson,type RawCatalogFragment} from './fragmentLesson';
import type {ScoreFragment} from './fragmentTypes';
import './practice-shell.css';

export function PracticeLoader({selected,select,onComplete}:{
 selected:string;select:(id:string)=>void;onComplete:()=>void
}){
 const [fragments,setFragments]=useState<ScoreFragment[]|null>(null);
 const [error,setError]=useState(false),[retry,setRetry]=useState(0);
 useEffect(()=>{
  const controller=new AbortController();
  fetch('/api/learning/catalog',{signal:controller.signal})
   .then(r=>{if(!r.ok)throw Error('catalog');return r.json() as Promise<{fragments:RawCatalogFragment[]}>;})
   .then(c=>{const f=c.fragments.map(buildFragmentLesson);if(!f.length)throw Error('empty');setFragments(f);setError(false);})
   .catch(()=>{if(!controller.signal.aborted)setError(true);});
  return ()=>controller.abort();
 },[retry]);
 if(error)return <p role="status">Каталог недоступен. <button onClick={()=>{setError(false);setRetry(n=>n+1);}}>Повторить</button></p>;
 if(!fragments)return <p role="status">Загружаем фрагменты…</p>;
 return <PracticeStudio fragment={fragments.find(f=>f.id===selected)??fragments[0]}
  fragments={fragments} select={select} onComplete={onComplete}/>;
}
