import {cues,sequence,smooth} from './cues.js';

// ANA-01 is an edited video. Use period-clock snapshots, never wall time since
// the previous shot. The clocks are independent of editable lighting durations.
const scenes=[
  // score, seconds left, TOR advantage, label for the preview
  [1,3,null,false,'Team intro'],
  [1,3,null,false,'Live play'],
  [1,3,null,false,'Pressure'],
  [1,3,308,true,'Toronto power play'],
  [2,3,288,true,'Anaheim scores shorthanded'],
  [2,3,233,true,'Toronto still on the power play'],
  [2,4,229,false,'Toronto scores'],
  [2,4,null,false,'Live play'],
  [2,4,null,false,'Intermission']
];
export const clockText=seconds=>Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0');
export function showScore(index){
  const [home,away,seconds,pp,label]=scenes[index];
  return {home,away,label,pp, time:seconds===null?'–:––':clockText(seconds),
    advantage:pp?clockText(120-(308-seconds)):null, source:seconds!==null};
}

// Output tracks are decoupled. Only the end of a scheduled projection can
// fade into the next cue. A manual jump into play immediately clears the sheet.
export function staging(f,step,previous,playhead,hold=false){
  const {key,elapsed:s}=f;
  const projectionMode=f.projection ? key:null;
  const before=step ? sequence[(step.index+sequence.length-1)%sequence.length][0] : previous;
  const projectionTime=playhead;
  let bands=key==='away'?'live':key, main=key, crown=bands, bandLight=1;
  // The projectors are already dark at the first frame of active play.
  if(projectionMode && step && sequence[(step.index+1)%sequence.length][0]==='live'){
    // ANA-CLIP-02, 7.10 to 8.60s. Smooth the exposure change seen on the phone.
    const u=(s-step.duration+Math.min(step.duration,1))/Math.min(step.duration,1);
    const fade=smooth((u-.31)/.32);
    f.projection*=1-fade;
    f.ice+=(1-f.ice)*fade;
    f.house+=(cues.live.house-f.house)*fade;
    f.beams*=1-fade;
    bandLight=1-.86*smooth((u-.58)/.42);
    if(u>.78) main='live';
  }
  if(key==='live' && (before==='intro'||before==='break')){
    bandLight=.14+.86*smooth((s-.06)/.34);
  }
  // ANA-CLIP-03. The top frame changes at about 4.38s, both ribbons
  // by 4.42s, then the main picture by 4.45s. This cue uses that order.
  if(key==='power'){
    if(s<.03)crown='live';
    if(s<.065)bands='live';
    if(s<.10)main='live';
  }
  // Give the returning pair of orange bands a short hold before normal play.
  const routine=bands==='live' && (key==='away' || (key==='live' &&
    (s>=2.6 || !['intro','break'].includes(before))));
  const span=Math.min(1,cues.home.seconds/3);
  const spot=key==='home'?smooth((s-.4*span)/(.8*span))*(hold?1:smooth((cues.home.seconds-s)/(1.2*span))):0;
  return {projectionMode,projectionTime,bands,main,crown,bandLight,spot,routine};
}
