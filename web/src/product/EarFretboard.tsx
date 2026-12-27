import {useState} from 'react';
import {FretboardRows} from './FretboardRows';
import './ear-fretboard.css';

export interface EarPosition {
 string:number; // 1 is the highest string
 fret:number;
 midi:number; // sounding pitch
 role:string;
}
export interface EarLayer {
 id:string;
 label:string;
 positions:EarPosition[];
 color?:string;
 region?:{minFret:number;maxFret:number;strings?:number[];open?:boolean};
}
export type EarLabelMode='none'|'note'|'degree';
export interface EarFretboardProps {
 tuning:number[]; // sounding MIDI, string 1 first
 layers:EarLayer[];
 rootMidi?:number;
 fretRange?:[number,number];
 stringRange?:[number,number]; // actual 1-based string numbers
 includeOpen?:boolean;
 labelMode?:EarLabelMode;
 activeMidi?:number;
 onPick?:(midi:number)=>void;
}
/** Focus the view on the current hint; other visible layers are clipped to it. */
export function localFretboardRange(layer:EarLayer,minWidth=6):{frets:[number,number];strings:[number,number];open?:boolean}|undefined {
 const frets=layer.region?[layer.region.minFret,layer.region.maxFret]:layer.positions.map(p=>p.fret);
 const strings=layer.region?.strings??layer.positions.map(p=>p.string);
 if(!frets.length||!strings.length)return;
 const open=layer.region?.open??(frets.includes(0)&&frets.some(f=>f>5));
 const focused=open?frets.filter(f=>f>0):frets;
 const low=focused.length?Math.min(...focused):0,high=focused.length?Math.max(...focused):0;
 const width=Math.max(minWidth,high-low+1);
 const start=Math.max(0,Math.min(low-Math.floor((width-(high-low+1))/2),37-width));
 return {frets:[start,Math.min(36,start+width-1)],strings:[1,6],...(open?{open:true}:{})};
}
const names=['C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B'];
const degrees=['1','♭2','2','♭3','3','4','♭5','5','♭6','6','♭7','7'];
const pc=(n:number)=>((n%12)+12)%12;
export const earNoteName=(midi:number)=>names[pc(midi)];
export const earDegree=(midi:number,root:number)=>degrees[pc(midi-root)];

export function EarFretboard({tuning,layers,rootMidi,fretRange=[0,12],stringRange=[1,tuning.length],includeOpen=false,labelMode='note',activeMidi,onPick}:EarFretboardProps){
 const [picked,setPicked]=useState<string|null>(null);
 const [lo,hi]=fretRange;
 const frets=[...(includeOpen&&lo>0?[0]:[]),...Array.from({length:Math.max(0,hi-lo+1)},(_,i)=>lo+i)];
 const stringNumbers=Array.from({length:tuning.length},(_,i)=>i+1).filter(s=>s>=stringRange[0]&&s<=stringRange[1]);
 const strings=stringNumbers.map(s=>tuning[s-1]);
 return <section className="ear-board" aria-label="Гриф для слуховой практики"
  style={{width:`min(100%, ${Math.max(280,65+frets.length*50)}px)`}}>
  <div className="ear-board-scroll" tabIndex={0} role="group" aria-label="Струны и лады">
   <div className="ear-board-grid" style={{gridTemplateColumns:`2.5rem repeat(${frets.length}, minmax(2.35rem, 1fr))`}}>
    <span aria-hidden="true"/>{frets.map(f=><span className="ear-fret-number" key={'f'+f}>{f}</span>)}
    <FretboardRows tuning={strings} frets={frets} rowClassName="ear-string"
     renderLabel={(open,s)=><span className="ear-string-label">{stringNumbers[s]} {earNoteName(open)}</span>}
     renderCell={(midi,s,f)=>{
      const string=stringNumbers[s];
      const matches=layers.filter(l=>l.positions.some(p=>p.string===string&&p.fret===f&&p.midi===midi));
      const regions=layers.filter(l=>l.region&&((f===0&&l.region.open)||(f>=l.region.minFret&&f<=l.region.maxFret))&&(!l.region.strings||l.region.strings.includes(string)));
      const key=string+':'+f, selected=activeMidi!==undefined?activeMidi===midi:picked===key;
      const label=labelMode==='note'?earNoteName(midi):labelMode==='degree'&&rootMidi!==undefined?earDegree(midi,rootMidi):'';
      const role=matches.flatMap(l=>l.positions.filter(p=>p.string===string&&p.fret===f&&p.midi===midi).map(p=>p.role));
      return <button type="button" key={f} className={`ear-fret ${f===0?'ear-nut ':''}${regions.length?'ear-region ':''}${matches.length?'ear-marked ':''}${selected?'ear-active':''}`}
       style={{...(matches[0]?.color?{'--ear-mark':matches[0].color}:{}),...(regions[0]?.color?{'--ear-region-color':regions[0].color}:{})} as React.CSSProperties}
       aria-label={`Струна ${string}, лад ${f}, ${earNoteName(midi)}${role.length?', '+role.join(', '):''}${regions.length?', область: '+regions.map(l=>l.label).join(', '):''}`}
       aria-pressed={selected} onClick={()=>{setPicked(key);onPick?.(midi);}}>
       <span>{matches.length||selected?label||'·':''}</span>
      </button>;
     }}/>
   </div>
  </div>
  <div className="ear-board-legend">{layers.map(l=><span key={l.id}><i style={l.color?{background:l.color}:undefined}/>{l.label}</span>)}</div>
 </section>;
}

/** Simple treble staff for the same teaching pitches. Guitar notation sounds an octave lower. */
export function EarNotation({notes,activeIndex=-1,guitarWritten=true}:{notes:(number|null)[];activeIndex?:number;guitarWritten?:boolean}){
 const stepNames=['C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B'];
 const letterIndex:Record<string,number>={C:0,D:1,E:2,F:3,G:4,A:5,B:6};
 const width=Math.max(160,70+notes.length*42);
 function staffY(m:number){
  const written=m+(guitarWritten?12:0), name=stepNames[pc(written)], octave=Math.floor(written/12)-1;
  return 76-(octave*7+letterIndex[name[0]]-(4*7+2))*5;
 }
 const ys=notes.filter((m):m is number=>m!==null).map(staffY);
 const top=Math.min(0,...ys.map(y=>y-32)), bottom=Math.max(130,...ys.map(y=>y+32));
 return <div className="ear-notation"><svg viewBox={`0 ${top} ${width} ${bottom-top}`} role="img" aria-label={guitarWritten?'Ноты в гитарной записи, звучат на октаву ниже':'Ноты в концертной высоте'}>
  {[0,1,2,3,4].map(i=><line key={i} x1="8" x2={width-8} y1={36+i*10} y2={36+i*10} stroke="currentColor" strokeWidth="1"/>)}
  <text x="12" y="69" fontSize="43" fill="currentColor">𝄞</text>
  {guitarWritten&&<text x="23" y="90" fontSize="11" fill="currentColor">8</text>}
  {notes.map((m,i)=>{
   const x=61+i*42;
   if(m===null)return <text key={i} x={x} y="61" fill="currentColor">𝄽</text>;
   const written=m+(guitarWritten?12:0), name=stepNames[pc(written)];
   const y=staffY(m); // E4 is the bottom line
   const ledger:number[]=[];
   for(let p=86;p<=y;p+=10)ledger.push(p);
   for(let p=26;p>=y;p-=10)ledger.push(p);
   const down=y<56;
   return <g key={i} fill={i===activeIndex?'#e79b49':'currentColor'} stroke={i===activeIndex?'#e79b49':'currentColor'}>
    {ledger.map(p=><line key={p} x1={x-11} x2={x+11} y1={p} y2={p}/>)}
    {name.length>1&&<text x={x-19} y={y+4} stroke="none" fontSize="15">{name[1]}</text>}
    <ellipse cx={x} cy={y} rx="7" ry="4.5" transform={`rotate(-20 ${x} ${y})`}/>
    <line x1={x+(down?-6:6)} x2={x+(down?-6:6)} y1={y} y2={y+(down?28:-28)}/>
   </g>;
  })}
 </svg><small>{guitarWritten?'Гитарная запись · звучит на октаву ниже':'Концертная высота'} · условные длительности</small></div>;
}
