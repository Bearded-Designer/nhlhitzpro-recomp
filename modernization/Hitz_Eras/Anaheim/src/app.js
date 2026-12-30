import {Color} from 'three';
import {setupEditor} from './editor.js';
import {cues,atTime,length,sample,clamp} from './cues.js';
import {showScore,clockText,staging} from './presentation.js';
import {createVenue} from './venue.js';

const $=id=>document.getElementById(id);
const canvas=$('view');
const defaults={intensity:1,led:1,house:1,ice:1};
const options={...defaults};
const buttons={};
let show=false,paused=false,t=0,clock=0,elapsed=0,key='live',total=0,last=0;
let previous='',localTime=0;
const score={time:'12:38',home:2,away:1};
const frame={wash:new Color()}, hue=new Color();
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const params=new URLSearchParams(location.search);
const fields=['energy','house','ice','projection','beams'];
let venue,editor,waiting=false,dirty=true;
function request(){
  dirty=true;
  if(!waiting){waiting=true;requestAnimationFrame(update)}
}
function update(now){
  waiting=false;
  const dt=last?Math.min(.5,Math.max(0,(now-last)/1000)):0;
  last=now;
  if(!paused){
    if(!$('reduce').checked){
      const delta=dt*cues[key].speed;
      t+=delta; localTime+=delta;
    }
    if(!show&&['live','power','pressure'].includes(key))clock+=dt;
    if(show)total=(total+dt)%length;
    else elapsed+=dt;
  }
  render(dt);
  if(!paused&&!waiting){waiting=true;requestAnimationFrame(update)}
}
function render(dt=0,snap=false){
  const step=show?atTime(total):null;
  if(step){
    if(key!==step.key) localTime=$('reduce').checked?0:step.elapsed*cues[step.key].speed;
    key=step.key;elapsed=step.elapsed;
  }
  const hold=$('hold').checked&&!show, f=sample(key,elapsed,hold);
  if(f.key!==key)previous=key;
  key=f.key;elapsed=f.elapsed;
  const tracks=staging(f,step,previous,localTime,hold);
  Object.assign(frame,tracks,{elapsed});
  const motion=$('reduce').checked?0:1;
  f.energy=clamp(f.energy*options.intensity,0,1.35);
  f.house=clamp(f.house*options.house,0,1.45);
  f.ice=clamp(f.ice*options.ice,0,1.18);
  f.beams*=options.intensity*(motion?1:.35);
  const factor=snap||paused||frame.key===undefined?1:1-Math.exp(-6*dt);
  for(const k of fields)frame[k]=frame[k]===undefined?f[k]:frame[k]+(f[k]-frame[k])*factor;
  if(step && f.projection!==0){
    frame.projection=f.projection;frame.ice=f.ice;
  }
  // Never leave the mask on the playing surface once the live cue is active.
  if(!f.projection){frame.projection=0;frame.ice=f.ice}
  frame.wash.lerp(hue.setHex(f.hue),factor);frame.time=t;frame.motion=motion;frame.led=options.led;
  if(key!==frame.key||dirty){
    for(const [id,b] of Object.entries(buttons)) b.setAttribute('aria-pressed',String(key===id));
    frame.key=key;editor.changed(key);
    dirty=false;
  }
  score.time=key==='break'?'0:00':clockText(758-Math.floor(clock)%759);
  score.pp=key==='power';
  const stats=step?showScore(step.index):score;
  $('match').hidden=!stats.source;
  if(stats.source){
    const situation='P2  '+stats.time+'    ANA  '+stats.home+'   –   '+stats.away+'  TOR';
    const advantage=stats.pp?'TOR PP  '+stats.advantage:'Even strength';
    if($('situation').textContent!==situation){
      $('situation').textContent=situation;
      $('event').textContent=stats.label;
      $('advantage').textContent=advantage;
    }
  }
  if(show)$('seek').value=total/length;
  const duration=cues[key].seconds;
  const p=show?total/length:duration&&!hold?clamp(elapsed/duration):0;
  $('progress').style.transform='scaleX('+p+')';
  venue.render(frame,stats,$('reflect').checked);
}
function playState(){
  $('pause').querySelector('use').setAttribute('href',paused?'#i-play':'#i-pause');
  $('pause').setAttribute('aria-label',paused?'Resume animation':'Pause animation');
  $('pause').title=$('pause').getAttribute('aria-label')+' (Space)';
  $('demo').setAttribute('aria-pressed',String(show));
  $('demo').querySelector('use').setAttribute('href',show?'#i-stop':'#i-play');
  $('demo').querySelector('span').textContent=show?'Stop show':'Run show';
  $('hold').disabled=show;
  $('seek').hidden=!show;
  request();
}
function trigger(id){
  previous=key;
  if((id==='home'||id==='away') && (key!==id||show))score[id]=(score[id]+1)%100;
  key=id;show=false;last=0;
  // A paused selection should show the established effect, not its first blank frame.
  elapsed=paused ? Math.min(1.35,cues[id].duration*.42) : 0;
  localTime=elapsed;
  playState();
}
function setupButtons(){
  Object.entries(cues).forEach(([id,info],i)=>{
    const btn=document.createElement('button');buttons[id]=btn;
    btn.className='cue';btn.dataset.cue=id;
    btn.title=info.name+' ('+(i+1)+')';
    btn.innerHTML='<svg aria-hidden="true"><use href="#i-'+id+'"/></svg><span>'+info.name+'</span>';
    btn.onclick=()=>trigger(id);$('cueList').append(btn);
  });
  $('seek').oninput=()=>{
    total=Number($('seek').value)*(length-1e-7);
    paused=true;last=0;
    t=$('reduce').checked?0:total;
    const step=atTime(total);
    localTime=$('reduce').checked?0:step.elapsed*cues[step.key].speed;
    playState();
  };
  $('demo').onclick=()=>{
    $('edit').open=false;
    show=!show;paused=false;last=0;previous='';t=total=elapsed=localTime=0;key=show?'intro':'live';playState();
  };
  $('pause').onclick=()=>{paused=!paused;last=0;playState()};
  $('shot').onclick=()=>{
    render();
    const a=document.createElement('a');
    a.download='Anaheim-'+key+'-'+$('camera').value+'.png';
    a.href=canvas.toDataURL('image/png');a.click();
  };
  if(!document.fullscreenEnabled)$('full').style.display='none';
  $('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
  window.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey)return;
    if(e.key==='Escape')panel(false);
    if(e.target.matches('input,select'))return;
    if(e.key>='1'&&e.key<='7'&&e.key.length===1)trigger(Object.keys(cues)[Number(e.key)-1]);
    if(e.code==='Space'&&!e.target.matches('button')){e.preventDefault();$('pause').click()}
  });
}
function panel(open){
  $('panel').hidden=!open;$('lighting').setAttribute('aria-expanded',String(open));
}
function setupSettings(){
  $('lighting').onclick=()=>panel($('panel').hidden);
  $('close').onclick=()=>panel(false);
  for(const [key,label,min,max] of [['intensity','Color intensity',0,140],['house','House lights',35,160],
        ['led','LED brightness',25,155],['ice','Ice brightness',70,115]]){
    const group=document.createElement('label');
    group.innerHTML='<span class="row">'+label+'<output>100%</output></span>';
    const slider=document.createElement('input');
    Object.assign(slider,{type:'range',min,max,value:100,id:key});
    slider.oninput=()=>{
      group.querySelector('output').textContent=slider.value+'%';
      options[key]=Number(slider.value)/100;request();
    };
    group.append(slider);$('settings').append(group);
  }
  $('reduce').checked=reduced;
  for(const id of ['reduce','hold','reflect'])$(id).onchange=request;
  editor=setupEditor({
    current:()=>key,refresh:request,
    select:id=>{$('hold').checked=true;trigger(id)},
    loadCamera:data=>{
      venue.fitCapture(data);
      if(!$('camera').querySelector('[value=matched]'))$('camera').add(new Option('Matched view','matched'));
      $('camera').value='matched';$('tips').style.opacity=0;request();
      return 'Matched view loaded.'+(data.warnings?.length?' Check the fit warnings in CameraFit.':'');
    }
  });
  $('defaults').onclick=()=>{
    editor.reset();
    for(const [key,val] of Object.entries(defaults)){$(key).value=val*100;$(key).oninput()}
    $('edit').open=false;$('reduce').checked=reduced;$('hold').checked=false;$('reflect').checked=true;request();
  };
}
function setupCamera(){
  const pointers=new Map();
  const gap=()=>{const [a,b]=pointers.values();return Math.hypot(a.x-b.x,a.y-b.y)};
  canvas.onpointerdown=e=>{
    panel(false);canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});$('tips').style.opacity=0;
  };
  canvas.onpointermove=e=>{
    const p=pointers.get(e.pointerId);if(!p)return;
    const old=pointers.size===2?gap():0;
    pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(old>0)venue.move(0,0,gap()/old);
    else venue.move(e.clientX-p.x,e.clientY-p.y);
    request();
  };
  canvas.onlostpointercapture=canvas.onpointercancel=canvas.onpointerup=e=>pointers.delete(e.pointerId);
  canvas.onwheel=e=>{e.preventDefault();venue.move(0,0,Math.exp(-e.deltaY*.0012));request();$('tips').style.opacity=0};
  $('camera').onchange=$('resetCam').onclick=()=>{venue.preset($('camera').value);request()};
  new ResizeObserver(()=>{venue.fitSize();request()}).observe($('stage'));
}
async function start(){
  await Promise.all(['900 22px "Barlow Condensed"','800 22px "Barlow Condensed"','600 22px "Barlow Condensed"','500 16px Barlow','700 16px Barlow'].map(font=>document.fonts.load(font)));
  venue=createVenue(canvas);
  setupButtons();setupCamera();setupSettings();
  // A reproducible still for visual reviews. Normal startup plays continuously.
  if(params.has('cue')&&Object.hasOwn(cues,params.get('cue')))key=params.get('cue');
  if([...$('camera').options].some(o=>o.value===params.get('cam'))){
    $('camera').value=params.get('cam');venue.preset($('camera').value);
  }
  paused=params.get('pause')==='1';
  show=params.get('show')==='1';
  if(params.has('time'))t=elapsed=localTime=clamp(Number(params.get('time'))||0,0,show?length:100);
  else if(paused&&!show)elapsed=localTime=Math.min(1.35,cues[key].duration*.42);
  if(show)total=t%length;
  else if(key==='home'||key==='away')score[key]++;
  render(0,true);$('loading').hidden=true;playState();
  document.addEventListener('visibilitychange',()=>{last=0});
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();paused=true;$('loading').hidden=false;$('loading').textContent='Graphics paused. Reload the preview to reconnect.'});
  setTimeout(()=>$('tips').style.opacity=0,5200);
  document.body.dataset.ready='true';
}
start().catch(error=>{
  console.error(error);
  $('loading').textContent='Unable to start the arena. Use a browser with WebGL 2 and hardware acceleration enabled.';
});
