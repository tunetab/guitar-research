import type {CSSProperties} from 'react';
import {RecordingNavigator} from './RecordingNavigator';
import './composition-map.css';

export type MapRange = {start_tick:number;end_tick:number};
export type MapSection = MapRange & {id:string;title:string;description:string;display_on_map?:boolean};
export type MapFragment = {id:string;title:string;map_label:string;learning_role:string;
  guitar_part_ids:string[];occurrences:MapRange[]};
export type MapSelection = {kind:'section';id:string}|{kind:'fragment';id:string;occurrence:number}
 |{kind:'pattern';id:string;part:string;occurrence:number}|{kind:'state';part:string;occurrence:number};
export type Pattern = {id:string;label:string;part_id:string;variation_of?:string|null};
export type Part = {id:string;title:string;track_id?:string;occurrences?:(
 MapRange & {state:'pattern'|'rest'|'unknown';pattern_id?:string;measure?:number})[]};

const roleClass=(role:string)=>['exact_reproduction','signature_phrase','improvisation'].includes(role.toLowerCase())?role.toLowerCase():'neutral';
const shortLabel=(label:string)=>label.replace(/ · вариация (\d+)/g,(_,n:string)=>String.fromCharCode(0x430+Math.max(0,Number(n)-1)));

export function CompositionMap({sections,parts,patterns=[],fragments,axis,duration,selection,select,recordingAvailable=false,showRecording=true,recordingSrc}:{
 sections:MapSection[];parts:Part[];patterns?:Pattern[];fragments:MapFragment[];axis:{measure:number;tick:number}[];
 duration:number;selection:MapSelection|null;select:(value:MapSelection)=>void;recordingAvailable?:boolean;showRecording?:boolean;recordingSrc?:string;
}) {
 const visible=sections.filter(s=>s.display_on_map!==false);
 const end=duration;
 const ticks=axis.filter(a=>a.tick<end);
 const position=(range:MapRange):CSSProperties=>({left:`${range.start_tick/end*100}%`,width:`${(Math.min(end,range.end_tick)-range.start_tick)/end*100}%`});
 return <div className="composition-scroll" role="region" aria-label="Карта композиции" tabIndex={0}>
  <div className="composition-grid">
   {showRecording&&<RecordingNavigator available={recordingAvailable} src={recordingSrc}/>}
   <div className="composition-score">
    <div className="composition-row"><span className="composition-label">Такты</span>
     <div className="composition-axis">{ticks.map((a,i)=><span key={a.measure} className={i===0?'axis-first':''}
      style={{left:`${a.tick/end*100}%`}}>{a.measure}</span>)}</div></div>
    <div className="composition-row"><span className="composition-label">Разделы</span>
     <div className="composition-track composition-sections">{visible.map(s=><button key={s.id} className="composition-section"
      style={position(s)} title={s.title} aria-pressed={selection?.kind==='section'&&selection.id===s.id}
      onClick={()=>select({kind:'section',id:s.id})}><span>{s.title}</span></button>)}</div></div>
    {parts.map(part=><div className="composition-row" key={part.id}>
     <span className="composition-label">{part.title}</span><div className="composition-track composition-lane">
      {ticks.map(a=><i className="composition-gridline" key={a.measure} style={{left:`${a.tick/end*100}%`}}/>)}
      {(part.occurrences??[]).map((o,i)=>{
       if(o.start_tick>=end)return null;
       const pattern=patterns.find(p=>p.id===o.pattern_id);
       const label=pattern?.label??(o.state==='rest'?'Пауза':'Нет данных');
       const selected=selection?.kind==='pattern'&&selection.part===part.id&&selection.occurrence===i
         ||selection?.kind==='state'&&selection.part===part.id&&selection.occurrence===i;
       const overlaps=fragments.filter(f=>f.guitar_part_ids.includes(part.id)).flatMap(f=>f.occurrences.flatMap((r,j)=>
        r.start_tick<o.end_tick&&r.end_tick>o.start_tick?[{fragment:f,range:r,index:j}]:[]));
       const full=overlaps.find(x=>x.range.start_tick<=o.start_tick&&x.range.end_tick>=o.end_tick);
       const fullSelected=full&&selection?.kind==='fragment'&&selection.id===full.fragment.id&&selection.occurrence===full.index;
       return <div key={i} className={`arrangement-cell ${o.state}`} style={position(o)}>
        <button className={`arrangement-block ${full?roleClass(full.fragment.learning_role):'neutral'}`}
         title={label} aria-label={`${part.title} · ${label} · такт ${o.measure??(ticks.filter(t=>t.tick<=o.start_tick).at(-1)?.measure??1)}`}
         aria-pressed={!!(fullSelected||selected)}
         onClick={()=>select(full?{kind:'fragment',id:full.fragment.id,occurrence:full.index}:
          pattern?{kind:'pattern',id:pattern.id,part:part.id,occurrence:i}:{kind:'state',part:part.id,occurrence:i})}>
         {o.state==='pattern'&&(o.end_tick-o.start_tick)/end>=.018&&<>
          <span className="pattern-label-full">{shortLabel(label)}</span>
          <span className="pattern-label-compact">{shortLabel(label).replace('Фраза ','Фр. ')}</span>
         </>}
        </button>
        {!full&&overlaps.map(({fragment,range,index})=>{
         const start=Math.max(o.start_tick,range.start_tick), stop=Math.min(o.end_tick,range.end_tick);
         return <button key={fragment.id+'-'+index} className={`arrangement-indicator ${roleClass(fragment.learning_role)}`}
          style={{left:`${(start-o.start_tick)/(o.end_tick-o.start_tick)*100}%`,width:`${(stop-start)/(o.end_tick-o.start_tick)*100}%`}}
          title={fragment.title} aria-label={fragment.title}
          aria-pressed={selection?.kind==='fragment'&&selection.id===fragment.id&&selection.occurrence===index}
          onClick={()=>select({kind:'fragment',id:fragment.id,occurrence:index})}/>;
        })}
       </div>;
      })}
     </div></div>)}
   </div>
  </div>
 </div>;
}
