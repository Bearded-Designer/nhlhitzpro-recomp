const index23=()=>Array.from({length:23},(_,i)=>i);
const slots=['1','2','3'],copy=obj=>JSON.parse(JSON.stringify(obj));
const storeKey='Hitz.Eras.Lineups.Preview.05';
let book=copy(data.book),revision=data.rev,draft=null,saving=false;
const role=p=>p[3]==='G'?'G':p[3]==='D'?'D':'F';
function verifyBook(obj){
 const record=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
 const fields=(x,names)=>record(x)&&Object.keys(x).length===names.length&&names.every(n=>Object.hasOwn(x,n));
 const bad=()=>{throw Error('Choose a valid Test 05 or 06 export. No lineups were changed.')};
 if(!fields(obj,['format','match','teams'])||obj.format!==data.book.format||!record(obj.teams))bad();
 const m=obj.match;
 if(!Array.isArray(m)||m.length!==3||!clubs.has(m[0])||!clubs.has(m[1])||m[0]===m[1]||!['classic','modern'].includes(m[2]))bad();
 for(const [k,v] of Object.entries(obj.teams)){
  if(!clubs.has(k)||!fields(v,['active','slots'])||!record(v.slots)||typeof v.active!=='string'||(v.active!=='0'&&!Object.hasOwn(v.slots,v.active)))bad();
  const roster=clubs.get(k).people;
  for(const [key,r] of Object.entries(v.slots)){
   if(!slots.includes(key)||!fields(r,['name','order'])||typeof r.name!=='string'||!r.name.trim()||r.name.trim()!==r.name||r.name.length>30||/[\p{C}\p{Zl}\p{Zp}\ud800-\udfff]/u.test(r.name))bad();
   if(!Array.isArray(r.order)||r.order.length!==23||new Set(r.order).size!==23||r.order.some((n,i)=>!Number.isInteger(n)||n<0||n>22||role(roster[i])!==role(roster[n])))bad();
  }
 }
 return obj;
}
function profile(key){return book.teams[key]||{active:'0',slots:{}}}
function current(key){const p=profile(key);return p.slots[p.active]}
function onIce(team){const order=current(team.id)?.order;return order?{...team,people:order.map(i=>team.people[i])}:team}
function pickOptions(team){
 const v=profile(team.id);
 return ['0',...slots.filter(s=>v.slots[s])].map(s=>'<option value="'+s+'" '+(v.active===s?'selected':'')+'>'+(s==='0'?'Default':s+' · '+esc(v.slots[s].name))+'</option>').join('');
}
function memoryNote(msg){$('libraryNote').textContent=msg}
function chosenMatch(){return pair[0]===pair[1]?book.match.slice():[...pair,$('base').value]}
function setLocked(){
 const block=busy||pending||saving||ended;
 for(const el of document.querySelectorAll('.team button,.team select,#swap,#fx,#base,#random,#rival,#importLines'))el.disabled=block;
 $('exportLines').disabled=saving;
 $('play').disabled=block||pair[0]===pair[1];
 $('quit').disabled=block;
}
function startLibrary(){
 if(data.preview){
  try{const cached=localStorage.getItem(storeKey);if(cached)book=verifyBook(JSON.parse(cached))}
  catch{memoryNote('Use Export to keep a portable copy.')}
 }
 pair=book.match.slice(0,2);$('base').value=book.match[2];
}
async function persist(next,notice,keepMatch=false){
 if(saving||busy||pending||ended)throw Error('Close the game before making changes.');
 if(!keepMatch)next.match=chosenMatch();
 verifyBook(next);saving=true;setLocked();
 try{
  if(data.preview){
   try{localStorage.setItem(storeKey,JSON.stringify(next))}
   catch{notice='Kept for this tab only. Export before closing.'}
  }else{
   const result=await post('lines',{book:next,rev:revision});revision=result.rev;
  }
  book=next;
  if(keepMatch){pair=book.match.slice(0,2);$('base').value=book.match[2]}
  memoryNote(notice);
 }finally{saving=false;render()}
}
async function choosePreset(t,id){
 const next=copy(book),v=next.teams[t.id];
 if(!v||v.active===id)return;
 v.active=id;
 try{await persist(next,t.code+' · '+era(t)+' · '+(id==='0'?'Default restored':v.slots[id].name+' active'))}
 catch(e){failure(e.message);renderSide(pair.indexOf(t.id)<0?0:pair.indexOf(t.id))}
}
function exportLines(){
 const file=copy(book);file.match=chosenMatch();
 const raw=JSON.stringify(verifyBook(file),null,2)+'\n';
 const anchor=document.createElement('a');anchor.href=URL.createObjectURL(new Blob([raw],{type:'application/json'}));anchor.download='Hitz_Lineups.json';
 document.body.append(anchor);anchor.click();anchor.remove();
 setTimeout(()=>URL.revokeObjectURL(anchor.href),30000);
 memoryNote('Exported the matchup and every saved lineup.');
}
async function importLines(file){
 if(!file)return;
 try{
  if(file.size>131072)throw Error('Choose a Test 05 or 06 lineup export under 128 KB.');
  const obj=verifyBook(JSON.parse((await file.text()).replace(/^\uFEFF/,'')));
  const n=Object.values(obj.teams).reduce((a,t)=>a+Object.keys(t.slots).length,0);
  if(!confirm('Import '+n+' saved lineup(s) and the matchup? This replaces your current lineup library. Export your current lineups first if you want both copies.'))return;
  await persist(obj,'Imported '+n+' saved lineup(s).',true);
 }catch(e){failure(e.message)}
}
function editLines(key){
 if(saving||busy||pending||ended)return;
 const t=clubs.get(key),v=profile(key),orig=current(key)?.order||index23();
 const target=v.active!=='0'?v.active:slots.find(s=>!v.slots[s])||'1';
 draft={key,t,order:orig.slice(),base:orig.slice(),history:[],pick:-1,target};
 const choices=slots.map(s=>'<option value="'+s+'" '+(s===target?'selected':'')+'>'+s+' · '+(v.slots[s]?esc(v.slots[s].name):'New lineup')+'</option>').join('');
 const markup='<div class="pad"><div id="pickhint" role="status" aria-live="polite"></div>'+
  '<div class="row"><button class="minor" id="goal">Swap goalies</button><button class="minor" id="undoLine">Undo</button><button class="minor" id="resetLine">Reset to default</button>'+
  (v.active!=='0'?'<button class="minor danger" id="discard">Delete active preset</button>':'')+'</div>'+
  '<div class="chart" id="chart"></div></div>'+
  '<div class="savebox"><div class="row"><label>Save to<select id="saveTo">'+choices+'</select></label>'+
  '<label>Lineup name<input id="saveName" maxlength="30" autocomplete="off" placeholder="e.g. Home opener"></label>'+
  '<button class="primary" id="saveUse">Save &amp; use</button></div><p id="saveNote" role="status"></p></div>';
 $('dialog').classList.add('iceEdit');
 $('dialog').style.setProperty('--color','#'+palette(t)[1]);
 modal(era(t)+'  ·  '+(current(key)?.name||'Default')+'  /  19 dressed + 4 reserves',t.name,markup);
 $('saveName').value=current(key)?.name||'Lineup '+target;
 $('saveTo').onchange=()=>{
  const old=draft.target;draft.target=$('saveTo').value;
  if($('saveName').value==='Lineup '+old)$('saveName').value='Lineup '+draft.target;
  noteTarget();
 };
 $('goal').onclick=()=>mutate([18],[19]);
 $('undoLine').onclick=()=>{if(draft.history.length){draft.order=draft.history.pop();draft.pick=-1;drawLines()}};
 $('resetLine').onclick=()=>{if(!sameOrder(draft.order,index23()))draft.history.push(draft.order.slice());draft.order=index23();draft.pick=-1;drawLines()};
 $('saveUse').onclick=()=>saveLines(false);
 if(v.active!=='0')$('discard').onclick=()=>saveLines(true);
 noteTarget();drawLines();
}
const sameOrder=(a,b)=>a.every((v,i)=>v===b[i]);
function noteTarget(){
 const v=profile(draft.key),entry=v.slots[draft.target];$('saveNote').className='';
 $('saveNote').textContent=entry?'Saving replaces “'+entry.name+'”. Choose a different slot to keep both.':'The default lineup always stays available.';
}
function mutate(a,b){
 const p=draft.order,base=draft.t.people;
 if(a.length!==b.length||a.some((j,i)=>role(base[p[j]])!==role(base[p[b[i]]])))throw Error('Position mismatch');
 draft.history.push(p.slice());if(draft.history.length>60)draft.history.shift();
 for(let i=0;i<a.length;i++)[p[a[i]],p[b[i]]]=[p[b[i]],p[a[i]]];
 draft.pick=-1;drawLines();
}
function selectPlayer(i){
 const j=draft.pick;
 if(j===i||j<0){draft.pick=j===i?-1:i;drawLines()}
 else mutate([j],[i]);
 const fresh=$('chart').querySelector('[data-seat="'+i+'"]');if(fresh)fresh.focus({preventScroll:true});
}
function drawLines(){
 const {order,t,pick}=draft,p=t.people;
 const unit=(title,arr,canPromote=false,extra=false)=>{
  const labels=arr.map(i=>{
   const [n,f,l,pos]=p[order[i]],eligible=pick<0||role(p[order[pick]])===role(p[order[i]]),starter=[0,1,2,12,13,18].includes(i);
   const tag=i===18?'STARTER':i===19?'BACKUP':pos;
   return '<button type="button" class="ply'+(starter?' start':'')+(i!==order[i]?' moved':'')+'" data-seat="'+i+'" '+(!eligible?'disabled':'')+' aria-pressed="'+(pick===i)+'" aria-label="'+esc(title+' '+tag+' #'+n+' '+f+' '+l)+'"><span class="badge">'+tag+' &nbsp; #'+n+gradeTag(t,p[order[i]])+'</span><span class="who">'+esc(f+' '+l)+'</span></button>';
  }).join('');
  const more=canPromote?'<button data-up="'+arr[0]+'">Move to first ↑</button>':([0,12].includes(arr[0])?'<small>Starting unit</small>':'');
  return '<div class="unit'+(extra?' shift':'')+'"><div class="unitname">'+title+more+'</div><div class="seats" style="--n:'+arr.length+'">'+labels+'</div></div>';
 };
 $('pickhint').textContent=pick<0?'Pick two forwards, two defensemen or two goalies to swap them. Reserves can dress too.':
   'Selected '+p[order[pick]][1]+' '+p[order[pick]][2]+'. Pick a highlighted teammate to swap, or pick again to cancel.';
 $('chart').innerHTML=unit('Goalies',[18,19])+
  [0,3,6,9].map((i,j)=>unit('Line '+(j+1),[i,i+1,i+2],i>0,i===0)).join('')+
  [12,14,16].map((i,j)=>unit('Pair '+(j+1),[i,i+1],i>12,i===12)).join('')+unit('Reserves',[20,21,22],false,true);
 $('chart').querySelectorAll('[data-seat]').forEach(b=>b.onclick=()=>selectPlayer(Number(b.dataset.seat)));
 $('chart').querySelectorAll('[data-up]').forEach(b=>b.onclick=()=>{
  const i=Number(b.dataset.up);
  if(i<12)mutate([0,1,2],[i,i+1,i+2]);else mutate([12,13],[i,i+1]);
 });
 $('undoLine').disabled=!draft.history.length;
 $('resetLine').disabled=sameOrder(order,index23())&&pick<0;
}
async function saveLines(remove){
 if(!draft||saving)return;
 const next=copy(book),{key,order,target,t}=draft;
 const v=next.teams[key]||{active:'0',slots:{}};
 next.teams[key]=v;
 if(remove){
  if(v.active==='0'||!confirm('Delete “'+v.slots[v.active].name+'” and restore the default?'))return;
  delete v.slots[v.active];v.active='0';
 }else{
  const label=$('saveName').value.trim();
  if(!label){$('saveNote').textContent='Give your lineup a name.';$('saveName').focus();return}
  const old=v.slots[target];
  if(old&&target!==v.active&&!confirm('Replace “'+old.name+'” in slot '+target+'?'))return;
  v.slots[target]={name:label,order:order.slice()};v.active=target;
 }
 const dialog=$('dialog');dialog.querySelectorAll('button,input,select').forEach(b=>b.disabled=true);
 try{
  await persist(next,t.code+' · '+era(t)+(remove?' · Default restored':' · Lineup saved and active'));
  closeLines(true);
 }catch(e){
  dialog.querySelectorAll('button,input,select').forEach(b=>b.disabled=false);
  drawLines();$('saveNote').className='error';$('saveNote').textContent=e.message;
 }
}
function closeLines(force=false){
 if(saving)return;
 if(draft&&!force&&!sameOrder(draft.order,draft.base)&&!confirm('Discard these unsaved swaps?'))return;
 $('dialog').close();$('dialog').classList.remove('iceEdit');$('close').disabled=false;draft=null;
}
$('dialog').addEventListener('cancel',e=>{e.preventDefault();closeLines()});
$('exportLines').onclick=exportLines;
$('importLines').onclick=()=>$('inbox').click();
$('inbox').onchange=()=>{const f=$('inbox').files[0];$('inbox').value='';importLines(f)};
startLibrary();
