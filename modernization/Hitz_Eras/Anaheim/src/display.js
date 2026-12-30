import * as T from 'three';
import {ledHue} from './cues.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {drawA,drawMask} from './rink.js';

const BLACK='#090e17', PALE='#fff6e9';
const themes={
  live:    ['#ff590b','#fc8526','ANAHEIM','DUCKS HOCKEY'],
  pressure:['#ff8114','#ffcb49','GET LOUD','MAKE SOME NOISE'],
  power:   ['#e3172c','#ff544b','POWER PLAY','TORONTO'],
  home:    ['#ff5602','#ffb01c','GOAL!','ANAHEIM DUCKS'],
  away:    ['#183351','#426c90','TORONTO','SCORE UPDATE'],
  break:   ['#d02059','#fb8065','INTERMISSION','HONDA CENTER'],
  intro:   ['#ff5b11','#ff902b','ANAHEIM','WELCOME HOME']
};
function palette(key){
  const color=ledHue(key);
  if(color===null)return themes[key];
  const base=new T.Color(color);
  return ['#'+base.getHexString(),'#'+base.lerp(new T.Color(0xffffff),.22).getHexString(),...themes[key].slice(2)];
}
function led(w,h){
  const c=document.createElement('canvas');c.width=w;c.height=h;
  const ctx=c.getContext('2d',{alpha:false}),tex=new T.CanvasTexture(c);
  tex.colorSpace=T.SRGBColorSpace;tex.wrapS=T.RepeatWrapping;tex.anisotropy=4;
  const mat=new T.MeshBasicMaterial({map:tex,side:T.DoubleSide, fog:false});
  return {ctx,tex,mat};
}
function fill(c,x,y,w,h,color){c.fillStyle=color;c.fillRect(x,y,w,h)}
function txt(c,str,x,y,w,h,color,weight=900,tilt=.1){
  c.save();c.fillStyle=color;
  c.font=weight+' 180px "Barlow Condensed",sans-serif';
  c.translate(x,y);c.transform(1,0,-tilt,1,0,0);
  const m=c.measureText(str), a=m.actualBoundingBoxAscent||125, b=m.actualBoundingBoxDescent||0;
  c.scale(w/m.width,h/(a+b));c.fillText(str,-m.width/2,(a-b)/2);c.restore();
}
function bars(c,x,y,w,h,col,num,step=1){
  c.save();c.translate(x,y);c.transform(1,0,-.48,1,0,0);
  for(let i=0;i<num;i++)fill(c,i*w*step,0,w*.6,h,col);
  c.restore();
}
function paintBand(target,key,level,routine=false){
  // Both physical ribbon textures are separate from the display header.
  // level 0 is the lower strip. The crown uses level 2.
  const [a,b,title,sub]=palette(key), c=target.ctx;
  const {width:w,height:h}=c.canvas;
  c.save();c.scale(w/2048,h/112);
  if(routine){
    fill(c,0,0,2048,112,BLACK);
    fill(c,0,0,2048,5,a);fill(c,0,107,2048,5,a);
    bars(c,2,0,790,112,a,1);
    bars(c,477,0,31,112,a,4);
    bars(c,622,0,11,112,PALE,3);
    drawA(c,236,56,125);
    txt(c,level?'ANAHEIM':'DUCKS HOCKEY',1278,58,887,74,PALE);
    bars(c,1930,0,27,112,a,3);
    c.restore();target.tex.needsUpdate=true;return;
  }
  if(level!==2 && (key==='home'||key==='live')){
    // Solid bands in ANA-01 at 06:04. Preserve selected custom colors.
    fill(c,0,0,2048,112,a);
    fill(c,0,0,2048,5,b);
    fill(c,0,102,2048,10,'#76200340');
    c.restore();target.tex.needsUpdate=true;return;
  }
  if(level!==2 && key==='power'){
    // Red and blue sections with staggered lengths on the two levels.
    const edge=level===0?960:544;
    fill(c,0,0,2048,112,'#134999');
    fill(c,0,0,edge,112,a);
    bars(c,edge-9,0,19,112,PALE,3);
    txt(c,'ANAHEIM',edge*.5-6,56,edge*.58,75,PALE);
    txt(c,'TORONTO',1024+edge*.5,56,(2048-edge)*.51,73,PALE);
    c.restore();target.tex.needsUpdate=true;return;
  }
  const dark=level===0;
  fill(c,0,0,2048,112,dark?BLACK:a);
  for(let i=0;i<2;i++){
    c.save();c.translate(i*1024,0);
    bars(c,50,0,46,114,dark?a:BLACK,3);
    bars(c,196,0,14,114,PALE,2);
    const label=i===1&&key!=='home'&&key!=='power'?sub:title;
    txt(c,label,556,57,580,74,key==='live'&&!dark?BLACK:PALE);
    drawA(c,925,55,130);c.restore();
  }
  fill(c,0,0,2048,4,b);fill(c,0,109,2048,3,b);c.restore();
  target.tex.needsUpdate=true;
}
function mainPicture(target,key){
  const c=target.ctx,[a,b,title,sub]=palette(key);
  const grad=c.createLinearGradient(0,0,1200,640);
  grad.addColorStop(0,a);grad.addColorStop(.48,b);grad.addColorStop(1,a);
  fill(c,0,0,1280,640,grad);
  c.save(); c.translate(640,320);
  for(let i=0;i<44;i++){
    c.rotate(Math.PI/22);
    c.beginPath();c.moveTo(0,0);c.lineTo(900,0);c.lineTo(900,45);
    c.closePath();c.fillStyle='rgba(25,5,5,.075)';c.fill();
  }
  c.restore();
  bars(c,290,0,65,640,BLACK,2);
  bars(c,1240,0,65,640,BLACK,2);
  bars(c,225,0,17,640,PALE,2);
  bars(c,1200,0,17,640,PALE,2);
  if(key==='live'||key==='intro'){
    // The circular motif is on the screen, independent of the projected rings.
    c.save();c.translate(640,320);c.scale(1.56,1);
    for(const [r,col] of [[303,BLACK],[293,PALE],[282,a],[272,'#351911'],[234,b],[228,BLACK]]){
      c.beginPath();c.arc(0,0,r,0,Math.PI*2);c.fillStyle=col;c.fill();
    }
    for(let i=0;i<60;i++){
      c.rotate(Math.PI/30);fill(c,-3,243,6,i%5?8:21,PALE);
    }
    drawA(c,4,-22,378);
    txt(c,'ANAHEIM',0,146,221,38,PALE);
    c.restore();
  } else if(key==='power'){
    txt(c,'TORONTO',640,67,575,81,PALE);
    txt(c,'POWER PLAY',640,560,878,106,PALE);
  } else if(key==='break'){
    c.save();c.translate(640,244);c.scale(1.5,1);drawMask(c,0,0,304);c.restore();
    txt(c,title,640,524,758,93,BLACK);
  } else {
    fill(c,265,110,750,408,BLACK);
    txt(c,sub,640,191,446,58,b,800);
    txt(c,title,640,361,672,191,PALE);
  }
  target.tex.needsUpdate=true;
}
function clockPicture(target,key,score){
  const c=target.ctx;
  fill(c,0,0,1280,160,BLACK);
  fill(c,0,0,420,160,'#ff5b0c');fill(c,860,0,420,160,'#114cae');
  txt(c,'ANA',144,79,198,84,BLACK,800);
  txt(c,String(score.home),345,79,score.home>9?113:75,110,BLACK);
  txt(c,String(score.away),933,79,score.away>9?113:75,110,'white');
  txt(c,'TOR',1133,79,192,84,'white',800);
  txt(c,key==='break'?'INT':score.pp?'PP':'P2',501,80,101,66,'#ffb639',800,0);
  txt(c,score.time,711,79,231,89,'white',800,0);
  target.tex.needsUpdate=true;
}
// UVs are based on metres travelled. The repeat is integral so seams stay closed.
function strip(scene,points,h,material,repeat,radius=1){
  const positions=[],uv=[],idx=[];
  let total=0;
  const distances=points.map((p,i)=>{
    const start=total;
    total+=p.distanceTo(points[(i+1)%points.length]);
    return start;
  });
  for(let i=0;i<=points.length;i++){
    const p=points[i%points.length],u=(distances[i]??total)/total*repeat;
    for(const j of [0,1]){
      positions.push(p.x*radius,p.y+(j-.5)*h,p.z*radius);
      uv.push(u,j);
    }
    if(i){const a=i*2; idx.push(a-2,a,a+1,a-2,a+1,a-1)}
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
  geo.setIndex(idx);
  const mesh=new T.Mesh(geo,material);scene.add(mesh);return mesh;
}
function octagon(y,r,corner){
  const points=[];
  for(let i=0;i<4;i++){
    for(const x of [-r+corner,r-corner])points.push(new T.Vector3(x,y,r).applyAxisAngle(new T.Vector3(0,1,0),i*Math.PI/2));
  }
  return points;
}
export function createDisplay(scene,ribbons){
  const screen=led(1280,640),score=led(1280,160),bands=[led(2048,112),led(2048,112)],crown=led(2048,112);
  const rim=new T.MeshBasicMaterial({side:T.DoubleSide});
  const bandRim=rim.clone();
  const feed=new T.WebGLRenderTarget(512,288);
  const feedMat=new T.MeshBasicMaterial({map:feed.texture,fog:false});
  const feedPlanes=[];
  const steel=new T.MeshStandardMaterial({color:0x12161b,roughness:.5,metalness:.25,side:T.DoubleSide});
  const group=new T.Group();scene.add(group);group.name='Center display';group.position.y=2.85;
  // ANA_01_Bowl places the crown about eight metres across in the end view.
  // Its long axis is an estimate pending a side-on reference.
  group.scale.set(.58,1,.93);
  ribbons.forEach(({points,height},i)=>{
    strip(scene,points,height+.22,steel,1,1.0016);
    strip(scene,points.slice().reverse(),height,bands[i].mat,i?12:11);
    strip(scene,points.map(p=>new T.Vector3(p.x,p.y-height*.5-.065,p.z)),.034,bandRim,1,.9998);
  });
  const hardware=[];
  function box(w,h,d,y,x=0,z=0,angle=0){
    hardware.push(new T.BoxGeometry(w,h,d).translate(x,y,z).rotateY(angle));
  }
  // Two end faces and two wider side faces, with continuous tickers around their chamfered corners.
  const boardBase=9.3;
  strip(group,octagon(13.45,6.69,1.24),8.24,steel,1);
  for(let i=0;i<4;i++){
    const a=Math.PI/2*i;
    for(const [face,h,y] of [[screen,5.44,13.66],[score,1.28,10.17]]){
      const quad=new T.Mesh(new T.PlaneGeometry(10.83,h),face.mat);
      quad.rotation.y=a;quad.position.set(6.72*Math.sin(a),y,6.72*Math.cos(a));
      group.add(quad);
    }
    const inset=new T.Mesh(new T.PlaneGeometry(10.42,3.08),feedMat);
    inset.rotation.y=a;inset.position.set(6.74*Math.sin(a),13.73,6.74*Math.cos(a));
    group.add(inset);feedPlanes.push(inset);
    for(const x of [-5.49,5.49]){
      box(.12,7,.18,13,x,6.73,a);
      box(.095,10.75,.095,22.425,x*.75,4.2,a);
      box(.44,.65,.44,17.86,x*.75,4.2,a);
    }
    box(10.96,.13,.16,10.88,0,6.73,a);
    for(let k=0;k<7;k++)box(.61,.45,.63,9.09,(k-3)*1.32,4.87,a);
  }
  const back=new T.Mesh(mergeGeometries(hardware),steel);group.add(back);
  const underside=new T.Mesh(new T.CylinderGeometry(7.43,6.96,.58,8,1,Math.PI/8),steel);
  underside.position.y=boardBase; group.add(underside);
  strip(group,octagon(17.08,6.79,1.32),1.07,crown.mat,2);
  for(const [y,h,r] of [[17.78,.17,6.83],[16.47,.065,6.78],[9.44,.075,6.73],[9,.1,6.37]])
    strip(group,octagon(y,r,1.3),h,rim,1);
  let prev='',prevScore='';
  function update(f,stats){
    const design=[f.main,f.crown,f.bands].map(k=>k+ledHue(k)).join('.')+f.routine;
    if(prev!==design){
      mainPicture(screen,f.main);paintBand(crown,f.crown,2);
      bands.forEach((b,i)=>paintBand(b,f.bands,i,f.routine));
      prev=design;
    }
    for(const plane of feedPlanes)plane.visible=f.main==='power';
    const stamp=[f.key,stats.time,stats.home,stats.away,stats.pp].join('.');
    if(stamp!==prevScore){clockPicture(score,f.key,stats);prevScore=stamp}
    const light=f.led*(1.02+.12*f.energy);
    bands.forEach((b,i)=>{
      b.mat.color.setScalar(light*f.bandLight);
      b.tex.offset.x=f.time*(i?-.052:.038)+(i ? .27 : 0);
    });
    crown.tex.offset.x=-f.time*.036;
    for(const b of [crown,score,screen])b.mat.color.setScalar(light);
    rim.color.set(palette(f.crown)[0]).multiplyScalar(light);
    bandRim.color.set(palette(f.bands)[0]).multiplyScalar(light*f.bandLight);
    feedMat.color.setScalar(f.led*.82);
  }
  return {update,feed,group};
}
