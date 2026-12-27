import type {ReactNode} from 'react';

/** Shared string rows. Each caller supplies its own labels, cells and styling. */
export function FretboardRows({tuning,frets,rowClassName,renderLabel,renderCell}:{
 tuning:number[];
 frets:number[];
 rowClassName:string;
 renderLabel:(midi:number,stringIndex:number)=>ReactNode;
 renderCell:(midi:number,stringIndex:number,fret:number)=>ReactNode;
}){
 return <>{tuning.map((m,s)=><div className={rowClassName} key={s}>
  {renderLabel(m,s)}{frets.map(f=>renderCell(m+f,s,f))}
 </div>)}</>;
}
