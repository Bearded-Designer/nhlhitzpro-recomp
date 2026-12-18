function statFor(t,p){return t.modern?data.season[t.code].players.find(r=>r.no===p[0]):null}
function gradeTag(t,p){const r=statFor(t,p);return r?' · '+r.ovr+' OVR':''}
function teamStrip(t){
 if(!t.modern)return '<div class="scores classic">2003–04 &nbsp; / &nbsp; Original ratings</div>';
 const a=data.season[t.code];
 return '<div class="scores"><span>'+a.w+'–'+a.l+'–'+a.ot+' &nbsp; · &nbsp; '+a.pts+' PTS</span>'+['ovr','off','def','net'].map(k=>'<span>'+k+' <b>'+a[k]+'</b></span>').join('')+'</div>'
}
function teamStats(code,mode='season',sort='unit'){
 const t=clubs.get('M-'+code),a=data.season[code],order=current(t.id)?.order||index23();
 const rows=order.map((i,j)=>({...a.players[i],unit:j}));
 const pane=(headers,records)=>'<div class="scroller"><table class="stats"><thead><tr>'+headers.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+records.map(r=>'<tr>'+r.map(v=>'<td>'+(v??'—')+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 const grade=n=>'<b class="ov'+(n>=85?' high':'')+'">'+n+'</b>';
 const unit=j=>j<12?'L'+(1+Math.floor(j/3)):j<18?'D'+(1+Math.floor((j-12)/2)):j===18?'G1':j===19?'G2':'RES';
 const common=r=>[esc(r.name)+' <small>#'+r.no+'</small>',r.pos,unit(r.unit),grade(r.ovr)];
 const tabs=[['season','Season'],['skills','Ratings'],['league','32 teams']];
 const selector='<div class="switches">'+tabs.map(([id,title])=>'<button data-mode="'+id+'" aria-pressed="'+(id===mode)+'">'+title+'</button>').join('')+(mode==='league'?'':'<button id="reorder">'+(sort==='ovr'?'Line order':'Best first')+'</button>')+'</div>';
 if(sort==='ovr')rows.sort((x,y)=>y.ovr-x.ovr);
 const sk=rows.filter(r=>r.pos!=='G'),g=rows.filter(r=>r.pos==='G'),head=['Player','Pos','Unit','OVR'];
 let body='';
 if(mode==='league'){
  body=pane(['Club','GP','W','L','OTL','PTS','GF','GA','OFF','DEF','NET','OVR'],Object.entries(data.season).sort((x,y)=>y[1].ovr-x[1].ovr||y[1].pts-x[1].pts).map(([k,b])=>['<button class="link" data-team="'+k+'">'+k+' ↗</button>',b.gp,b.w,b.l,b.ot,b.pts,b.gf,b.ga,b.off,b.def,b.net,grade(b.ovr)]));
 }else if(mode==='skills'){
  body=pane([...head,'Pace','Pass','Check','Shot','Grit','Basis'],sk.map(r=>[...common(r),...r.skills,r.basis]));
  body+='<h3>Goalies</h3>'+pane([...head,'Basis'],g.map(r=>[...common(r),r.basis]));
 }else{
  body=pane([...head,'GP','G','A','PTS','+/−','SOG','HIT','BLK','PIM','TOI/G'],sk.map(r=>{
   const v=r.now,s=Math.round(v.toi);return [...common(r),v.gp,v.g,v.a,v.pts,v.pm,v.s,v.hits,v.blk,v.pim,v.gp?Math.floor(s/60)+':'+String(s%60).padStart(2,'0'):null]}));
  body+='<h3>Goalies</h3>'+pane([...head,'GP','W','L','OTL','SV%','GAA','SO'],g.map(r=>{const v=r.now;return [...common(r),v.gp,v.w,v.l,v.ot,v.sa?(v.sv/v.sa).toFixed(3):null,v.sec?(3600*v.ga/v.sec).toFixed(2):null,v.so]}));
 }
 const note='NHL regular season · Dec 16, 2026. Stats include all clubs played for this season. A dash means no matched figure. Custom ratings blend current performance, prior results and role. Speed includes estimates. Team grades use the default depth chart and season results.';
 modal('2026–27  /  '+(mode==='league'?'Club comparison':a.gp+' GP   ·   '+a.gf+' GF   ·   '+a.ga+' GA'),mode==='league'?'Team ratings':t.name,'<div class="statview">'+(mode==='league'?'':teamStrip(t))+selector+body+'<p>'+note+' '+(data.rated?'':'Stock game ratings are active for launch.')+'</p></div>');
 $('body').querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>teamStats(code,b.dataset.mode,sort));
 $('body').querySelectorAll('[data-team]').forEach(b=>b.onclick=()=>teamStats(b.dataset.team));
 if($('reorder'))$('reorder').onclick=()=>teamStats(code,mode,sort==='ovr'?'unit':'ovr');
}
