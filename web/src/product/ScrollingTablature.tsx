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
export function ScrollingTablature({fragment,secondFragment,timeline,position,seek,chords=[],compact=false}:{
 fragment:ScoreFragment; secondFragment?:ScoreFragment; timeline:GuitarTimeline; position:GuitarPosition;
 seek:(tick:number)=>void; chords?:ChordLabel[];compact?:boolean;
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
 if(compact) {
  const gaps=fragment.events.slice(1).map((e,i)=>e.tick-fragment.events[i].tick).filter(n=>n>0);
  const scale=Math.max(82/fragment.ticksPerQuarter,gaps.length?25/Math.min(...gaps):0),cursor=Math.min(180,width*.18);
  const x=(tick:number)=>cursor+(tick-position.tick)*scale;
  const y=(s:number)=>34+(s-1)*18;
  const first=Math.max(0,Math.floor((position.tick-cursor/scale)/fragment.ticksPerQuarter));
  const last=Math.min(Math.ceil(timeline.length/fragment.ticksPerQuarter),Math.ceil((position.tick+(width-cursor)/scale)/fragment.ticksPerQuarter));
  const technique:Record<string,string>={bend:'b',slides:'/',hammer:'leg.',vibrato:'~',palmMute:'PM',ghostNote:'g',staccato:'·',harmonic:'◇'};
  return <div className="guitar-tab practice-tab" ref={container}>
   <svg width="100%" height="151" viewBox={`0 0 ${width} 151`} role="group" aria-label="Интерактивная табулатура"
    onClick={e=>{const r=e.currentTarget.getBoundingClientRect();seek(position.tick+(e.clientX-r.left-cursor)/scale);}}>
    <rect width={width} height="151" fill="#19222a"/>
    {Array.from({length:Math.max(0,last-first+1)},(_,i)=>{
     const beat=first+i,tick=beat*fragment.ticksPerQuarter,px=x(tick);
     return <g key={beat}><line x1={px} x2={px} y1="18" y2="137" stroke={beat===0?'#a99a88':'#394650'} strokeWidth={beat===0?2:1}/>
      <text x={px+4} y="14" fill="#aebbc4" fontSize="11">{`¼ ${beat+1}`}</text></g>;
    })}
    {rows.map((_,i)=><line key={i} x1="0" x2={width} y1={y(i+1)} y2={y(i+1)} stroke="#677781"/>)}
    <line x1={cursor} x2={cursor} y1="18" y2="140" stroke="#f1a178" strokeWidth="2" opacity=".8"/>
    {fragment.events.map((event,i)=>{
     const px=x(event.tick);
     if(px<-30||px>width+30)return null;
     const active=position.eventIndex===i;
     return <g key={i} tabIndex={0} role="button" aria-label={`Позиция ${i+1}`}
      onClick={e=>{e.stopPropagation();seek(event.tick);}}
      onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();seek(event.tick);}}}>
      {!event.notes.length&&<text x={px+2} y="143" fill="#aebbc4" fontSize="10">пауза</text>}
      {event.notes.filter(n=>!n.percussion).map((n,k)=>{
       const marks=n.techniques.map(t=>technique[t]).filter(Boolean).join(' ');
       return <g key={k}>
        <line x1={px} x2={x(event.tick+(n.durationTicks??event.duration))} y1={y(n.string)} y2={y(n.string)} stroke={active?'#f1a178':'#677781'} strokeWidth="2"/>
        <rect x={px-9} y={y(n.string)-8} width="18" height="16" rx="3" fill={active?'#f1a178':'#263440'} stroke={active?'#f1a178':'#60707d'}/>
        <text x={px} y={y(n.string)+4} textAnchor="middle" fill={active?'#241b15':'#edf1f3'} fontSize="12" fontWeight="700">{n.dead?'×':n.fret}</text>
        {marks&&<text x={px+10} y={y(n.string)-5} fill="#eac29a" fontSize="9">{marks}</text>}
       </g>;
      })}
     </g>;
    })}
    <rect width="25" height="151" fill="#18212a"/>
    {rows.map((name,i)=><text key={i} x="12" y={y(i+1)+4} textAnchor="middle" fill="#adb9c4" fontSize="11">{name}</text>)}
   </svg>
  </div>;
 }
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

/** Static full-fragment view of the same score used by the Practice transport. */
export function ScoreTabOverview({fragment,position,seek,bounds,active=true}:{
 fragment:ScoreFragment;position:number;seek:(tick:number)=>void;
 bounds:{measure:number;start:number;end:number}[];active?:boolean;
}) {
 const scroller=useRef<HTMLDivElement>(null);
 const duration=Math.max(1,fragment.durationTicks??0,...fragment.events.map(e=>e.tick+e.duration));
 const gaps=fragment.events.slice(1).map((e,i)=>e.tick-fragment.events[i].tick).filter(n=>n>0);
 const scale=Math.max(65/fragment.ticksPerQuarter,gaps.length?24/Math.min(...gaps):0);
 const inset=48, width=Math.max(320,inset+duration*scale+18);
 const x=(tick:number)=>inset+tick*scale;
 const y=(string:number)=>42+(string-1)*23;
 useEffect(()=>{
  if(!active||!scroller.current)return;
  const el=scroller.current, px=x(position);
  if(px<el.scrollLeft+inset||px>el.scrollLeft+el.clientWidth-35)
   el.scrollLeft=Math.max(0,px-el.clientWidth*.3);
 },[position,scale,active]);
 return <div className="iw-score-scroll" ref={scroller} tabIndex={0} role="group" aria-label="Полная табулатура Practice">
  <svg width={width} height="185" viewBox={`0 0 ${width} 185`} role="group" aria-label="Шесть струн, длительности и границы тактов"
   onClick={e=>{if(active){const rect=e.currentTarget.getBoundingClientRect();seek(Math.max(0,Math.min(duration,(e.clientX-rect.left-inset)/scale)));}}}>
   <rect width={width} height="185" fill="#19222a"/>
   {bounds.map(b=><g key={b.measure}><line x1={x(b.start)} x2={x(b.start)} y1="20" y2="161" stroke="#a3aeb6" strokeWidth="2"/>
    <text x={x(b.start)+5} y="14" fontSize="11" fill="#c6d0d7">Такт {b.measure}</text></g>)}
   {Array.from({length:6},(_,i)=><line key={i} x1={inset} x2={width} y1={y(i+1)} y2={y(i+1)} stroke="#677781"/>)}
   {fragment.events.map((event,i)=>{
    const current=active&&position>=event.tick&&position<event.tick+event.duration;
    const px=x(event.tick);
    return <g key={i} role={active?'button':undefined} tabIndex={active?0:undefined} aria-label={`Событие ${i+1}`}
     onClick={e=>{if(active){e.stopPropagation();seek(event.tick);}}}
     onKeyDown={e=>{if(active&&(e.key==='Enter'||e.key===' ')){e.preventDefault();seek(event.tick);}}}>
     {!event.notes.length&&<text x={px+2} y="176" fill="#b5c1ca" fontSize="10">пауза</text>}
     {event.notes.filter(n=>!n.percussion).map((n,k)=>{
      const symbols:Record<string,string>={bend:'b',slides:'/',hammer:'leg.',vibrato:'~',palmMute:'PM',ghostNote:'g',staccato:'·',harmonic:'◇',letRing:'l.r.'};
      const marks=n.techniques.map(t=>symbols[t]??t).join(' ');
      return <g key={k}>
       <title>{n.techniques.map(t=>techniqueNames[t]??t).join(', ')}</title>
       <line x1={px} x2={x(event.tick+(n.durationTicks??event.duration))} y1={y(n.string)} y2={y(n.string)} stroke={current?'#f1a178':'#677781'} strokeWidth="2"/>
       <rect x={px-10} y={y(n.string)-9} width="20" height="18" rx="3" fill={current?'#f1a178':'#263440'} stroke="#60707d"/>
       <text x={px} y={y(n.string)+4} textAnchor="middle" fill={current?'#241b15':'#edf1f3'} fontSize="12" fontWeight="700">{n.dead?'×':n.fret}</text>
       {marks&&<text x={px+10} y={y(n.string)-8} fill="#eac29a" fontSize="9">{marks}</text>}
      </g>;
     })}
     <line x1={px} x2={x(event.tick+event.duration)} y1="166" y2="166" stroke={current?'#f1a178':'#748390'} strokeWidth="3"/>
    </g>;
   })}
   {active&&<line x1={x(position)} x2={x(position)} y1="20" y2="180" stroke="#f1a178" strokeWidth="2" pointerEvents="none"/>}
   <rect width="34" height="185" fill="#18212a"/>
   {['E','B','G','D','A','E'].map((n,i)=><text key={i} x="16" y={y(i+1)+4} textAnchor="middle" fill="#adb9c4" fontSize="12">{n}</text>)}
  </svg>
 </div>;
}
