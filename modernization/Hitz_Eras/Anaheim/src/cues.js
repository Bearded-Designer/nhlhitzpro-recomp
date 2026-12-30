// Each preset is a sample of arena presentation. Scores are illustrative snapshots.
// The three one-shots share their lengths with the native presentation envelopes.
export const cues = {
  live:     {name:'Live play',    hue:0xff681c, house:.8,  energy:.24, ice:1,    projection:0, beams:.02},
  pressure: {name:'Pressure',     hue:0xff9e33, house:.85, energy:.72, ice:1,    projection:0, beams:.08, seconds:2.3},
  power:    {name:'Power play',   hue:0xff1826, house:.66, energy:.65, ice:1,    projection:0, beams:.12},
  home:     {name:'Home goal',    hue:0xff580e, house:.78, energy:1,   ice:.96,  projection:0, beams:.45, seconds:8.1},
  away:     {name:'Away goal',    hue:0x4d9eff, house:.77, energy:.31, ice:1,    projection:0, beams:.02, seconds:5.1},
  break:    {name:'Intermission', hue:0xff4086, house:.40, energy:.80, ice:.54,  projection:1, beams:.66},
  intro:    {name:'Team intro',   hue:0xff651c, house:.21, energy:.95, ice:.34,  projection:1, beams:1}
};
export const sequence=[['intro',6],['live',4],['pressure',2.3],['power',5],['home',8.1],['power',5],['away',5.1],['live',3],['break',6]];
export let length = sequence.reduce((v,[,d])=>v+d,0);
export const clamp=(v,l=0,h=1)=>Math.min(h,Math.max(v,l));
export function smooth(x){x=clamp(x);return x*x*(3-2*x)}
export function atTime(t){
  t=((t%length)+length)%length;
  for(const [index,[key,duration]] of sequence.entries()){
    if(t<duration-1e-8) return {key,index,elapsed:t,duration};
    t-=duration;
  }
  return {key:'intro',index:0,elapsed:0,duration:sequence[0][1]};
}
export function sample(key,elapsed,hold=false) {
  let preset=cues[key], end=preset.seconds;
  if (!hold && elapsed>=end) {key='live'; preset=cues[key]; elapsed-=end; end=undefined}
  const decay=end && !hold ? smooth((end-elapsed)/Math.min(1.6,end*.6)) : 1;
  const frame={key,elapsed, hue:preset.hue};
  for(const k of ['energy','house','ice','projection','beams'])
    frame[k]=cues.live[k]+(preset[k]-cues.live[k])*decay;
  return frame;
}

// Editable light levels and show timings. Import is all-or-nothing. Ice and
// projection remain tied to the cue so a color preset can't dim active play.
export const profileSchema='anaheim.lights.v1';
const factory=JSON.parse(JSON.stringify(cues));
for(const [key,c] of Object.entries(cues)){
  factory[key].duration=c.seconds??sequence.find(([id])=>id===key)[1];
  factory[key].speed=1;
  c.duration=factory[key].duration;
  c.speed=1;
}
const ranges={house:[.08,1],energy:[0,1],beams:[0,1],speed:[0,2],duration:[1,60]};
export function profile(source=cues){
  const out={schema:profileSchema,cues:{}};
  for(const [id,c] of Object.entries(source)){
    const row={color:'#'+c.hue.toString(16).padStart(6,'0')};
    for(const k of Object.keys(ranges))row[k]=c[k];
    out.cues[id]=row;
  }
  return out;
}
export function applyProfile(data=profile(factory)){
  if(data?.schema!==profileSchema)throw Error('Select an Anaheim lighting JSON file.');
  const next={};
  for(const id of Object.keys(factory)){
    const row=data.cues?.[id];
    if(typeof row?.color!=='string'||!/^#[0-9a-f]{6}$/i.test(row.color))throw Error('Invalid color for '+id+'.');
    const value={...factory[id],hue:parseInt(row.color.slice(1),16)};
    for(const [k,[low,high]] of Object.entries(ranges)){
      const v=row[k];
      if(!Number.isFinite(v)||v<low||v>high)throw Error('Check '+id+' '+k+' ('+low+' to '+high+').');
      value[k]=v;
    }
    if(value.seconds)value.seconds=value.duration;
    next[id]=value;
  }
  Object.assign(cues,next);
  sequence.forEach(([key],i)=>{
    // The first play segment is the reference. Short reprises keep their original ratio.
    sequence[i][1]=cues[key].duration*(key==='live' && i!==1 ? .75 : 1);
  });
  length=sequence.reduce((sum,[,d])=>sum+d,0);
}
export function ledHue(key){
  return factory[key].hue===cues[key].hue?null:cues[key].hue;
}
