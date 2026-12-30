import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const file=readFileSync(new URL('../CameraFit.html', import.meta.url),'utf8');
const {fit,dots}=runInNewContext(file.split('<script id="solver">')[1].split('</script>')[0]+';cameraFit');
const W=1920,H=1080;
const norm=v=>Math.hypot(...v), unit=v=>v.map(x=>x/norm(v));
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const diff=(a,b)=>a.map((v,i)=>v-b[i]);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function sample(position,target=[0,0,0],fov=54,up=[0,1,0]){
  const back=unit(diff(position,target)),right=unit(cross(up,back)),top=cross(back,right);
  const focal=H/2/Math.tan(fov*Math.PI/360);
  return dots.map(([x,z])=>{
    const rel=diff([x,0,z],position),k=-focal/dot(rel,back);
    return [W/2+k*dot(rel,right),H/2-k*dot(rel,top)];
  });
}
function check(position,target,fov){
  const marks=sample(position,target,fov);
  const {data,valid}=fit(W,H,marks);
  assert.ok(valid);
  assert.ok(Math.abs(data.fov-fov)<1e-6);
  assert.ok(norm(diff(data.position,position))<1e-6);
  assert.ok(data.rmsPx<1e-6 && data.checkPx<1e-6);
  const [x,y,z,w]=data.quaternion;
  assert.ok(norm(diff([2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y)],unit(diff(position,target))))<1e-6);
}
check([0,17,48],[0,3,0],55);
check([-15,28,46],[2,0,1],50);
check([38,21,8],[2,0,1],65);
check([18,39,-55],[0,4,7],61);
const pts=sample([0,17,48]),badCenter=[...pts.slice(0,4),[300,400]];
assert.equal(fit(W,H,badCenter).valid,false);
assert.ok(fit(W,H,badCenter).data.rmsPx<1e-6);
assert.equal(fit(W,H,pts.slice(0,4)).valid,false);
assert.throws(()=>fit(W,H,pts.slice(0,3)));
assert.throws(()=>fit(W,H,[pts[0],pts[0],pts[2],pts[3]]));
assert.throws(()=>fit(W,H,[pts[0],pts[1],pts[3],pts[2]]));
assert.throws(()=>fit(W,H,pts,0));
assert.throws(()=>fit(W,H,[[NaN,2],...pts.slice(1)]));
const top=sample([0,48,0],[0,0,0],54,[0,0,-1]);
assert.throws(()=>fit(W,H,top));
assert.equal(fit(W,H,top,54).valid,true);
const jitter=pts.map(([x,y],i)=>[x+Math.sin(i),y+Math.cos(i)]);
assert.ok(fit(W,H,jitter).data.rmsPx<2);
console.log('Camera fit passed exact, side, oblique, overhead, fixed lens, noisy and degenerate cases.');

// Reproduce the upper-bowl preset from coordinates alone, without the photo.
const upper=JSON.parse(readFileSync(new URL('../src/anaheim-camera.json', import.meta.url)));
const result=fit(upper.width,upper.height,upper.points);
assert.ok(result.valid);
assert.ok(result.data.rmsPx<.2 && result.data.checkPx<.4);
assert.ok(norm(diff(result.data.position,upper.position))<1e-5);
assert.ok(norm(diff(result.data.quaternion,upper.quaternion))<1e-5);
assert.ok(Math.abs(result.data.fov-upper.fov)<1e-5);
console.log('ANA_01_Bowl fitted camera reproduced.');
