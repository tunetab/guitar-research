import type {EarPosition} from './EarFretboard';

export interface RightHandAttack {
 tick:number;duration_ticks:number;
 strings:{string:number;state:'sounding'|'open'|'muted'|'ghost';open:boolean;palm_mute:boolean}[];
 suggested_direction:'down'|'up'|null;suggested_accent:boolean;
 shape_id:string|null;
}
export interface RightHandPattern {
 duration_ticks:number;ticks_per_quarter:number;direction_provenance:'teacher_suggestion';
 attacks:RightHandAttack[];
 shapes:{id:string;positions:EarPosition[];root_midi:number|null}[];
}
export interface EarHint {
 id:string;type:string;title:string;explanation:string;action:string;
 snapshot?:{positions:EarPosition[];root_midi?:number;view?:{
  min_positive_fret:number|null;max_positive_fret:number|null;open:boolean;positions?:EarPosition[]}};
 scale?:{root_midi:number;pitch_classes:number[];positions:EarPosition[];
   coverage:{covered_midi:number[];uncovered_midi:number[]}};
 rhythm?:{duration_ticks:number;attacks:{tick:number;duration_ticks:number}[]};
 right_hand?:RightHandPattern;
 theory?:{title:string;explanation:string;concepts:string[];positions?:EarPosition[]};
}
export interface EarPart {
 id:string;title:string;start_tick:number;end_tick:number;instruction:string;hints:EarHint[];
}
export interface EarFragment {
 id:string;direction?:'riff'|'rhythm'|'solo';objective:string;instruction:string;self_assessment:string[];
 tuning_midi:number[];duration_ticks:number;ticks_per_quarter:number;parts:EarPart[];
}
export interface EarProgress {
 guided?:string[];part:string;revealed:Record<string,string[]>;hidden:Record<string,string[]>;
 active:Record<string,string>;assessment:number[];done:boolean;started:boolean;
}
export type EarProgressMap=Record<string,EarProgress>;
export function guidedHints(progress:EarProgress):string[] {
 if(progress.guided)return progress.guided;
 return Object.entries(progress.revealed).flatMap(([part,ids])=>
  ids.filter(id=>!progress.hidden[part]?.includes(id)).map(id=>part+':'+id));
}
export const earStorageKey='guitar-lab:ear:v1';
export function isEarComplete(progress:EarProgressMap,requiredIds:string[]):boolean {
 return requiredIds.length>0&&requiredIds.every(id=>progress[id]?.done===true);
}
export function emptyEarProgress():EarProgress {
 return {part:'whole',revealed:{},hidden:{},active:{},assessment:[],done:false,started:false};
}
export function readEarProgress():EarProgressMap {
 try {
  const value=JSON.parse(localStorage.getItem(earStorageKey)||'{}');
  return value&&typeof value==='object'&&!Array.isArray(value)?value:{};
 }catch{return {};}
}
export function writeEarProgress(value:EarProgressMap) {
 try{localStorage.setItem(earStorageKey,JSON.stringify(value));}catch{/* storage optional */}
}
