import type {ScoreFragment} from './fragmentTypes';
import {soundScoreNotes} from './scoreSound';
import {clearPlayback,setPlayback} from './playback';

/** Render only the selected supplied guitar part, without accompaniment. */
export async function renderGuitar(fragment:ScoreFragment):Promise<Blob> {
  const unit=60/fragment.bpm/fragment.ticksPerQuarter;
  const ticks=fragment.durationTicks??Math.max(1,...fragment.events.map(e=>e.tick+e.duration));
  const rate=44100;
  const length=Math.max(1,Math.ceil(ticks*unit*rate));
  const context=new OfflineAudioContext(1,length,rate);
  for(const e of fragment.events) if(e.notes.length)
    soundScoreNotes(context,e.notes,e.tick*unit,e.duration*unit,unit);
  const buffer=await context.startRendering();
  const samples=buffer.getChannelData(0);
  const bytes=new ArrayBuffer(44+samples.length*2), view=new DataView(bytes);
  const str=(offset:number,s:string)=>{for(let i=0;i<s.length;i++)view.setUint8(offset+i,s.charCodeAt(i));};
  str(0,'RIFF');view.setUint32(4,36+samples.length*2,true);str(8,'WAVE');str(12,'fmt ');
  view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,1,true);
  view.setUint32(24,rate,true);view.setUint32(28,rate*2,true);view.setUint16(32,2,true);
  view.setUint16(34,16,true);str(36,'data');view.setUint32(40,samples.length*2,true);
  samples.forEach((v,i)=>view.setInt16(44+i*2,Math.max(-1,Math.min(1,v))*32767,true));
  return new Blob([bytes],{type:'audio/wav'});
}

type Mode = 'original'|'synth';
export type FragmentTransportState = {
  mode: Mode; playing: boolean; position: number; duration: number;
  loop: boolean; speed:number; error: string; ready: boolean;
};

const initial: FragmentTransportState = {
  mode:'synth', playing:false, position:0, duration:0, loop:false, speed:1, error:'', ready:false,
};

/** One transport per fragment, shared by the map detail and curriculum card. */
class FragmentTransport {
  private state = initial;
  private listeners = new Set<()=>void>();
  private audio: HTMLAudioElement | null = null;
  private users = 0;
  private generation = 0;
  private synthUrl = '';
  private owner = {};
  constructor(private fragment:ScoreFragment, private originalAvailable:boolean) {}
  getSnapshot = () => this.state;
  subscribe = (listener:()=>void) => {
    this.listeners.add(listener);
    return ()=>{this.listeners.delete(listener);};
  };
  private update(patch:Partial<FragmentTransportState>) {
    this.state = {...this.state,...patch};
    this.listeners.forEach(listener=>listener());
  }
  private read = () => ({
    playing:!!this.audio&&!this.audio.paused,
    position:this.audio?.currentTime??0,
    duration:Number.isFinite(this.audio?.duration)?this.audio!.duration:0,
  });
  private other = (event:Event) => {
    if((event as CustomEvent).detail!==this.owner)this.audio?.pause();
  };
  private publish = () => {
    setPlayback({
      owner:this.owner,title:this.fragment.title,
      kind:this.state.mode==='synth'?'Синтез по табам':'Фрагмент записи',
      read:this.read,toggle:this.toggle,seek:this.seek,
    });
  };
  retain = () => {
    this.users++;
    if(this.audio)return;
    const token=++this.generation;
    const audio=new Audio();
    this.audio=audio;
    audio.preload='metadata';
    audio.loop=this.state.loop;
    audio.playbackRate=this.state.speed;
    audio.preservesPitch=true;
    const sync=()=>{
      const state=this.read();
      this.update({...state,ready:state.duration>0});
    };
    audio.addEventListener('loadedmetadata',sync);
    audio.addEventListener('timeupdate',sync);
    audio.addEventListener('pause',sync);
    audio.addEventListener('ended',sync);
    audio.addEventListener('play',()=>{
      sync();
      window.dispatchEvent(new CustomEvent('guitar-lab:play',{detail:this.owner}));
      this.publish();
    });
    audio.addEventListener('error',()=>{
      if(audio.getAttribute('src'))this.update({error:'Аудиофрагмент недоступен.'});
    });
    window.addEventListener('guitar-lab:play',this.other);
    void renderGuitar(this.fragment).then(blob=>{
      if(token!==this.generation)return;
      this.synthUrl=URL.createObjectURL(blob);
      if(this.state.mode==='synth')audio.src=this.synthUrl;
    }).catch(()=>{
      if(token===this.generation)this.update({error:'Синтез недоступен в этом браузере.'});
    });
  };
  release = () => {
    if(--this.users>0)return;
    this.generation++;
    window.removeEventListener('guitar-lab:play',this.other);
    this.audio?.pause();
    this.audio=null;
    clearPlayback(this.owner);
    if(this.synthUrl)URL.revokeObjectURL(this.synthUrl);
    this.synthUrl='';
    this.state=initial;
    // React StrictMode can immediately retain this transport again.
    queueMicrotask(()=>{
      if(this.users===0&&transports.get(this.fragment.id)===this)transports.delete(this.fragment.id);
    });
  };
  toggle = () => {
    const audio=this.audio;
    if(!audio||!audio.getAttribute('src'))return;
    if(!audio.paused)audio.pause();
    else void audio.play().catch(()=>this.update({error:'Не удалось воспроизвести фрагмент.'}));
  };
  seek = (seconds:number) => {
    if(!this.audio||!Number.isFinite(this.audio.duration))return;
    this.audio.currentTime=Math.max(0,Math.min(seconds,this.audio.duration));
    this.update({position:this.audio.currentTime});
  };
  change = (mode:Mode) => {
    if(mode===this.state.mode||(mode==='original'&&!this.originalAvailable))return;
    const audio=this.audio;
    audio?.pause();
    clearPlayback(this.owner);
    this.update({mode,playing:false,position:0,duration:0,ready:false,error:''});
    if(!audio)return;
    const src=mode==='synth'?this.synthUrl:`/api/learning/original-clips/${encodeURIComponent(this.fragment.id)}`;
    if(src)audio.src=src;
    else audio.removeAttribute('src');
  };
  setSpeed = (speed:number) => {
    if(![.5,.75,1].includes(speed))return;
    if(this.audio){this.audio.preservesPitch=true;this.audio.playbackRate=speed;}
    this.update({speed});
  };
  toggleLoop = () => {
    const loop=!this.state.loop;
    if(this.audio)this.audio.loop=loop;
    this.update({loop});
  };
}

const transports = new Map<string,FragmentTransport>();
export function getFragmentTransport(fragment:ScoreFragment, originalAvailable:boolean) {
  let transport=transports.get(fragment.id);
  if(!transport){
    transport=new FragmentTransport(fragment,originalAvailable);
    transports.set(fragment.id,transport);
  }
  return transport;
}
