export type GuitarVoice = 'rhythm'|'lead'|'bass';
export interface SoundNote {
  midi:number; dead?:boolean; durationTicks?:number; percussion?:boolean; voice?:GuitarVoice;
}

// Plucked-string synthesis for the supplied pitched score. No drum samples are used.
const buffers = new WeakMap<BaseAudioContext, Map<string, AudioBuffer>>();
function stringBuffer(context:BaseAudioContext, midi:number, voice:GuitarVoice, dead:boolean) {
  let cache=buffers.get(context);
  if(!cache){cache=new Map();buffers.set(context,cache);}
  const key=`${midi}:${voice}:${dead}`;
  const cached=cache.get(key);
  if(cached)return cached;
  const rate=context.sampleRate;
  const length=Math.ceil(rate*(dead?.09:voice==='lead'?2.8:voice==='bass'?2.4:1.6));
  const buffer=context.createBuffer(1,length,rate), out=buffer.getChannelData(0);
  const frequency=440*2**((midi-69)/12);
  const period=Math.max(2,Math.round(rate/frequency));
  const delay=new Float32Array(period);
  let seed=(midi*7919+71)>>>0;
  for(let i=0;i<period;i++){seed=(seed*1664525+1013904223)>>>0;delay[i]=seed/2147483648-1;}
  const damping=dead?.78:voice==='lead'?.996:voice==='bass'?.997:.985;
  let previous=0;
  for(let i=0;i<length;i++){
    const j=i%period, current=delay[j], next=delay[(j+1)%period];
    delay[j]=damping*(current*.5+next*.5);
    // Soft saturation gives rhythm and lead different electric-guitar colours.
    const bright=current-previous*.7;
    previous=current;
    const signal=voice==='bass'?current:Math.tanh(bright*(voice==='lead'?3.2:2.1));
    out[i]=signal*(dead?Math.exp(-i/(rate*.018)):1);
  }
  cache.set(key,buffer);
  return buffer;
}

/** Prepare the selected voices before starting the transport clock. */
export function prepareScoreNotes(context:BaseAudioContext,notes:SoundNote[]) {
 for(const n of notes)if(!n.percussion)stringBuffer(context,n.midi,n.voice??'rhythm',!!n.dead);
}

export function soundScoreNotes(context:BaseAudioContext, notes:SoundNote[], at:number, seconds:number, secondsPerTick=0) {
  const pitched=notes.filter(n=>!n.percussion);
  for(const note of pitched){
    const voice=note.voice??'rhythm';
    const source=context.createBufferSource(), gain=context.createGain();
    source.buffer=stringBuffer(context,note.midi,voice,!!note.dead);
    const span=note.durationTicks&&secondsPerTick?note.durationTicks*secondsPerTick:seconds;
    const duration=Math.max(.04,Math.min(source.buffer.duration,span*.96));
    const level=.24/Math.sqrt(Math.max(1,pitched.length));
    gain.gain.setValueAtTime(.0001,at);
    gain.gain.exponentialRampToValueAtTime(level,at+.005);
    gain.gain.setValueAtTime(level,at+Math.max(.006,duration-.025));
    gain.gain.exponentialRampToValueAtTime(.0001,at+duration);
    source.connect(gain);gain.connect(context.destination);
    source.onended=()=>{source.disconnect();gain.disconnect();};
    source.start(at);source.stop(at+duration+.01);
  }
}
