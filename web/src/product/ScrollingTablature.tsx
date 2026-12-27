import {useEffect, useMemo, useRef, useState} from 'react';
import {planFingering} from './fingeringPlan';
import type {ScoreFragment} from './fragmentTypes';
import type {GuitarTimeline, GuitarPosition} from './guitarTimeline';

export interface ChordLabel {tick:number; label:string}
const techniqueNames:Record<string,string> = {
 ghostNote:'ghost note',palmMute:'palm mute',bend:'bend',slides:'slide',
 hammer:'hammer-on / pull-off',vibrato:'вибрато',harmonic:'флажолет',
 letRing:'дать звучать',staccato:'стаккато',tremoloPicking:'тремоло',
};
export function ChordTimeline({labels,x}:{labels:ChordLabel[];x:(tick:number)=>number}) {
 return <g className="guitar-chord-labels">{labels.map((c,i)=><text key={i} x={x(c.tick)+5} y={22}>{c.label}</text>)}</g>;
}

/** All geometry is derived from the transport tick. The cursor stays fixed. */
export function ScrollingTablature({fragment,secondFragment,timeline,position,seek,chords=[]}:{
 fragment:ScoreFragment; secondFragment?:ScoreFragment; timeline:GuitarTimeline; position:GuitarPosition;
 seek:(tick:number)=>void; chords?:ChordLabel[];
}) {
 const container=useRef<HTMLDivElement>(null);
 const [width,setWidth]=useState(800);
 useEffect(()=>{
  if(!container.current)return;
  const observer=new ResizeObserver(entries=>setWidth(Math.max(240,entries[0].contentRect.width)));
  observer.observe(container.current);
  return ()=>observer.disconnect();
 },[]);
 const plans=useMemo(()=>[planFingering(fragment.events),planFingering(secondFragment?.events??[])],[fragment.events,secondFragment?.events]);
 const cursor=width*.27, scale=96/Math.max(1,fragment.ticksPerQuarter);
 const x=(tick:number)=>cursor+(tick-position.tick)*scale;
 const rows=['E','B','G','D','A','E'];
 const y=(s:number)=>48+(s-1)*25;
 const drawRegions=timeline.regions.filter(r=>x(r.endTick)>0&&x(r.startTick)<width);
 return <div className="guitar-tab" ref={container}>
  <svg width="100%" height="222" viewBox={`0 0 ${width} 222`} role="img" aria-label="Движущаяся табулатура, шесть струн"
   onClick={e=>{const rect=e.currentTarget.getBoundingClientRect();seek(position.tick+(e.clientX-rect.left-cursor)/scale);}}>
   <rect width={width} height="222" fill="var(--tab-bg, #151c24)"/>
   {rows.map((_,i)=><line key={i} x1="0" x2={width} y1={y(i+1)} y2={y(i+1)} stroke="#66747f" strokeWidth={1+i*.12}/>)}
   {drawRegions.map((r,i)=>{
    const source=r.sourceIndex===1&&secondFragment?secondFragment:fragment;
    const factor=fragment.ticksPerQuarter/source.ticksPerQuarter;
    const positions:{tick:number;label:string}[]=[];
    let lastPosition=0, lastLabel=0;
    for(const [j,frame] of plans[r.sourceIndex].entries()) {
     if(!frame.hold.length)continue;
     const hand=Math.min(...frame.hold.map(h=>h.fret-h.finger+1));
     if(hand!==lastPosition && (!positions.length||source.events[j].tick-lastLabel>=source.ticksPerQuarter)) {
      positions.push({tick:source.events[j].tick,label:`Поз. ${Math.max(1,hand)}`});
      lastPosition=hand;lastLabel=source.events[j].tick;
     }
    }
    return <g key={i}>
    {r.kind==='free'&&<rect x={x(r.startTick)} y="30" width={(r.endTick-r.startTick)*scale} height="188" fill="#655024" opacity=".34"/>}
    <line x1={x(r.startTick)} x2={x(r.startTick)} y1="30" y2="192" stroke="#64717d" strokeWidth="1.5"/>
    <text x={Math.max(5,x(r.startTick)+5)} y="39" className="guitar-region-label">{r.kind==='free'?'Твой ход':r.label}</text>
    {r.kind==='guided'&&positions.map((p,j)=><text key={j} x={x(r.startTick+p.tick*factor)+4} y="19" className="guitar-position-label">{p.label}</text>)}
    {Array.from({length:Math.max(0,Math.ceil((r.endTick-r.startTick)/r.span)-1)},(_,k)=><line key={k} x1={x(r.startTick+(k+1)*r.span)} x2={x(r.startTick+(k+1)*r.span)} y1="30" y2="192" stroke="#64717d" strokeWidth="1.5"/>)}
    {r.kind==='guided'&&source.events.map((event,j)=>{
     const tick=r.startTick+event.tick*factor, px=x(tick);
     if(px>width+30||x(tick+event.duration*factor)<-30)return null;
     const active=position.region==='guided'&&position.eventIndex===j&&position.tick>=r.startTick&&position.tick<r.endTick;
     return <g key={j}>
      {event.notes.length===0
       ? <><line x1={px} x2={x(tick+event.duration*factor)} y1="198" y2="198" stroke="#73818e" strokeDasharray="3 3"/><text x={px+3} y="211" className="guitar-rest">пауза</text></>
       : <>
        {event.notes.filter(n=>!n.percussion).map((n,k)=>{
         const yy=y(n.string), duration=n.durationTicks??event.duration;
         return <g key={k}>
          <line x1={px} x2={x(tick+duration*factor)} y1={yy} y2={yy} stroke={active?'#64e5c4':'#687783'} strokeWidth="2"/>
          <rect x={px-11} y={yy-10} width="22" height="20" rx="5" fill={active?'#64e5c4':'#263440'} stroke={active?'#64e5c4':'#60707d'}/>
          <text x={px} y={yy+5} textAnchor="middle" fill={active?'#10251f':'#e5edf2'} fontSize="13" fontWeight="700">{n.dead?'×':n.fret}</text>
          <title>{n.techniques.map(t=>techniqueNames[t]??t).join(', ')}</title>
         </g>;
        })}
        <line x1={px} x2={x(tick+event.duration*factor)} y1="198" y2="198" stroke={active?'#64e5c4':'#748390'} strokeWidth="3"/>
       </>}
     </g>;
    })}
    {r.kind==='free'&&<text x={x(r.startTick)+8} y="211" className="guitar-rest">Свободная игра</text>}
   </g>;})}

   <ChordTimeline labels={chords.filter(c=>x(c.tick)>-100&&x(c.tick)<width)} x={x}/>
   {position.region==='guided'&&position.event&&<text x="30" y="214" className="guitar-technique">
    {[...new Set(position.event.notes.flatMap(n=>n.techniques))].map(t=>techniqueNames[t]??t).join(' · ')}
   </text>}
   <rect x="0" y="0" width="25" height="222" fill="#18212a" opacity=".96"/>
   {rows.map((name,i)=><text key={i} x="12" y={y(i+1)+4} textAnchor="middle" fill="#adb9c4" fontSize="12">{name}</text>)}
   <line x1={cursor} x2={cursor} y1="28" y2="216" stroke="#65e5c3" strokeWidth="2"/>
   <path d={`M ${cursor-5} 24 L ${cursor+5} 24 L ${cursor} 30 Z`} fill="#65e5c3"/>
  </svg>
 </div>;
}
