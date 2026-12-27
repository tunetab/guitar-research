import type {ScoreEvent} from './fragmentTypes';
export interface FingerPosition {string:number; fret:number; finger:number; retained:boolean}
export interface FingeringFrame {hold:FingerPosition[]; pick:ScoreEvent['notes']; warnings:string[]}
/** Small deterministic recommendation, not performer fingering or motion capture.
 * Retain a finger only when neither its string nor its finger is needed elsewhere.
 */
export function planFingering(events:ScoreEvent[]):FingeringFrame[] {
 let held:FingerPosition[]=[];
 const soundingUntil=new Map<string,number>();
 return events.map((event,eventIndex)=>{
  const pick=event.notes.filter(n=>!n.percussion);
  const fretted=pick.filter(n=>!n.dead&&n.fret>0);
  const frets=[...new Set(fretted.map(n=>n.fret))].sort((a,b)=>a-b);
  const priorFrets=held.map(h=>h.fret);
  const combined=[...frets,...priorFrets];
  const keepPosition=combined.length>0&&Math.max(...combined)-Math.min(...combined)<=3;
  const base=keepPosition?Math.min(...combined):(frets[0]??0);
  const warnings:string[]=[];
  if(frets.length && frets.at(-1)!-base>3)warnings.push('Широкая позиция: смести руку или выбери удобные пальцы самостоятельно.');
  const requested:FingerPosition[]=fretted.map(n=>{
   const old=held.find(h=>h.string===n.string&&h.fret===n.fret);
   return {string:n.string,fret:n.fret,finger:old?.finger??Math.min(4,n.fret-base+1),retained:!!old};
  });
  // Avoid assigning a preserved finger to a different fret in the same event.
  for(const p of requested) {
   if(requested.some(q=>q!==p&&q.finger===p.finger&&q.fret!==p.fret))p.finger=Math.min(4,p.fret-base+1);
  }
  if(requested.some((p,i)=>requested.some((q,j)=>i!==j&&p.finger===q.finger&&p.fret!==q.fret)))warnings.push('Автоподсказка не решает эту растяжку: подбери аппликатуру вручную.');
  if(requested.some((p,i)=>requested.some((q,j)=>i!==j&&p.finger===q.finger&&p.fret===q.fret)))warnings.push('Один палец на нескольких струнах — возможное баррэ; проверь удобство.');
  for(const n of pick)if(!n.dead&&n.fret>0)soundingUntil.set(`${n.string}:${n.fret}`,event.tick+(n.durationTicks??event.duration));
  const touched=new Set(pick.map(n=>n.string));
  const retained=held.filter(h=>{
   const nextTouch=events.slice(eventIndex+1,eventIndex+5).flatMap(e=>e.notes).find(n=>n.string===h.string&&!n.percussion);
   return ((soundingUntil.get(`${h.string}:${h.fret}`)??0)>event.tick||!!nextTouch&&!nextTouch.dead&&nextTouch.fret===h.fret);
  }).filter(h=>!touched.has(h.string)&&!requested.some(p=>p.finger===h.finger&&(p.string!==h.string||p.fret!==h.fret))).map(h=>({...h,retained:true}));
  held=[...retained,...requested];
  return {hold:held.map(h=>({...h})),pick,warnings};
 });
}
export function frameAtTick(events:ScoreEvent[],tick:number):number {
 let result=-1;
 events.forEach((e,i)=>{if(e.tick<=tick)result=i;});
 return result;
}
