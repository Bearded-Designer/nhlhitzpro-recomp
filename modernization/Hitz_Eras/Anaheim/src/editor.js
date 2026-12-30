import {cues,profile,applyProfile} from './cues.js';
const $=id=>document.getElementById(id);
export function saveFile(name,url){
  const a=document.createElement('a');a.download=name;a.href=url;a.click();
}
export function setupEditor({current,select,refresh,loadCamera}){
  const cue=$('editCue'),msg=$('message'),color=$('washColor');
  const inputs={};
  function sync(){
    const row=profile().cues[cue.value];
    color.value=row.color;
    for(const [k,field] of Object.entries(inputs)){
      field.value=row[k];
      field.nextElementSibling.textContent=row[k].toFixed(k==='duration'?1:2)+(k==='duration'?' s':'');
    }
  }
  function adjust(k,v){
    const pack=profile();pack.cues[cue.value][k]=v;
    applyProfile(pack);sync();refresh();
  }
  for(const [id,c] of Object.entries(cues))cue.add(new Option(c.name,id));
  for(const [k,title,min,max,step] of [['duration','Duration (s)',1,60,.1],
    ['energy','Wash',0,1,.01],['house','House',.08,1,.01],['beams','Beams',0,1,.01],['speed','Motion',0,2,.01]]){
    const label=document.createElement('label');label.className='adjust';
    const text=document.createElement('span');text.textContent=title;
    const el=document.createElement('input');inputs[k]=el;
    Object.assign(el,{id:'edit-'+k,type:'range',min,max,step});
    el.oninput=()=>adjust(k,Number(el.value));
    label.append(text,el,document.createElement('output'));
    $('tuning').append(label);
  }
  cue.onchange=()=>{select(cue.value);sync()};
  color.oninput=()=>adjust('color',color.value);
  $('edit').ontoggle=()=>{
    if($('edit').open){
      cue.value=current();select(cue.value);sync();
      $('edit').scrollIntoView({block:'nearest'});
    }
  };
  $('saveLights').onclick=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(profile(),null,2)+'\n'],{type:'application/json'}));
    saveFile('Anaheim-lights.json',url);setTimeout(()=>URL.revokeObjectURL(url),2000);
  };
  for(const [id,read] of [['readLights',values=>{applyProfile(values);sync();select(cue.value);return 'Loaded all seven cues.'}],
    ['readCamera',loadCamera]]){
    const input=$(id);
    input.onchange=async()=>{
      const file=input.files[0];if(!file)return;
      try{
        if(file.size>64000)throw Error('Select a small settings JSON file.');
        msg.textContent=read(JSON.parse(await file.text()));
      }catch(err){
        msg.textContent=err instanceof SyntaxError?'This file is not valid JSON.':err.message;
      }
      input.value='';
    };
    $(id+'Btn').onclick=()=>input.click();
  }
  sync();
  return {
    reset(){applyProfile();sync();msg.textContent=''},
    changed(key){if($('edit').open&&cue.value!==key){cue.value=key;sync()}}
  };
}
