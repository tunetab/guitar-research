import type {ScoreFragment} from './fragmentTypes';

export interface ImprovisationRegion {
  kind: 'guided'|'free';
  startTick: number;
  endTick: number;
  label: string;
}
/** An educational arrangement of supplied excerpts; never a source song section map. */
export function buildImprovisationScenario(fragment: ScoreFragment): ImprovisationRegion[] {
  const span = fragment.durationTicks ?? Math.max(1,...fragment.events.map(e=>e.tick+e.duration));
  return [
    {kind:'guided',startTick:0,endTick:span,label:'Знакомая фраза'},
    {kind:'free',startTick:span,endTick:span*2,label:'Твой ход'},
    {kind:'guided',startTick:span*2,endTick:span*3,label:'Вернись к фразе'},
    {kind:'free',startTick:span*3,endTick:span*5,label:'Твой ход · длинный ответ'},
  ];
}

/** Allowed source positions, not a scale or an inferred chord. */
export function improvisationPositions(fragment: ScoreFragment) {
  return [...new Map(fragment.events.flatMap(e=>e.notes).filter(n=>!n.dead)
    .map(n=>[`${n.string}:${n.fret}`,n])).values()];
}
