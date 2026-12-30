import * as T from 'three';
import photoCamera from './anaheim-camera.json';
import {clamp} from './cues.js';
import {createRink} from './rink.js';
import {createBowl} from './bowl.js';
import {createDisplay} from './display.js';

// Triangular shafts of haze with a view-dependent cross-section. A handful of
// overlapping beams can fill the air without a full-screen raymarch.
function createSpots(scene){
  const positions=[],sides=[],indices=[];
  for(const side of [-1,1]) for(const z of [-23,-8,8,23]){
    for(let j=0;j<3;j++){
      const ix=positions.length/3;
      for(const v of [0,1])for(const u of [-1,1]){
        positions.push(side*16,26.5,z);
        sides.push(u,v,j-1);
      }
      indices.push(ix,ix+1,ix+2,ix+1,ix+3,ix+2);
    }
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  g.setAttribute('fan',new T.Float32BufferAttribute(sides,3));g.setIndex(indices);
  const uniforms={phase:{value:0},hue:{value:new T.Color()},strength:{value:0}};
  const mat=new T.ShaderMaterial({
    transparent:true,depthWrite:false,side:T.DoubleSide,blending:T.AdditiveBlending,
    uniforms,
    vertexShader:`
    attribute vec3 fan;
    uniform float phase;
    varying vec3 st;
    void main(){
      st=fan;
      float side=sign(position.x);
      float a=position.z*.17 + phase*1.08;
      vec3 end=vec3(side*(6.+6.*sin(a)+fan.z*3.),.08,
                    position.z*.72+8.*cos(a)+fan.z*5.);
      vec3 ray=mix(position,end,fan.y);
      vec3 tangent=normalize(cross(end-position,cameraPosition-position));
      ray+=tangent*fan.x*(.14+fan.y*2.7);
      gl_Position=projectionMatrix*viewMatrix*vec4(ray,1.);
    }`,
    fragmentShader:`
      varying vec3 st;
      uniform vec3 hue;
      uniform float strength;
      void main(){
        float width=pow(max(0.,1.-abs(st.x)),1.65);
        float fade=1.-smoothstep(.78,1.,st.y);
        float haze=width*fade*(.176+.39*pow(1.-st.y,5.));
        vec3 c=mix(hue,vec3(.85,.91,1.),abs(st.z)*.57);
        gl_FragColor=vec4(c,haze*strength);
      }`
  });
  mat.forceSinglePass=true;
  const mesh=new T.Mesh(g,mat);mesh.frustumCulled=false;mesh.renderOrder=4;scene.add(mesh);
  return f=>{
    mesh.visible=f.beams>.025;
    uniforms.phase.value=f.time;
    uniforms.hue.value.copy(f.wash);
    uniforms.strength.value=f.beams;
  };
}
// angle, horizontal radius, eye level, aim height, vertical field of view
const presets={end:[0,49,18,4.4,57],corner:[39,41,16,5.4,57],
  broadcast:[90,29.4,15,4.85,64],ice:[4,26,1.73,8.6,62],center:[37,30,14.2,13.4,38]};
export function createVenue(canvas){
  const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'});
  const scene=new T.Scene(),cam=new T.PerspectiveCamera(55,1,.08,240);
  scene.background=new T.Color(0x070c17);scene.fog=new T.Fog(0x101a2c,45,167);
  const sky=new T.HemisphereLight(0xd1e2ff,0x656280,1.05);
  const key=new T.DirectionalLight(0xffffff,.9);key.position.set(5,25,12);
  scene.add(sky,key);
  const bowl=createBowl(scene),rink=createRink(scene);
  const display=createDisplay(scene,bowl.ribbons),spots=createSpots(scene);
  // One auxiliary view serves all four screens, avoiding recursive filming.
  const boardCam=new T.PerspectiveCamera(39,16/9,.1,180);
  const mirror=new T.PerspectiveCamera(), vp=new T.Matrix4(),target=new T.WebGLRenderTarget(640,360);
  let width=0,height=0,view,angle,pitch,zoom,fit,matched;
  function fitCapture(data){
    const valid=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(Number.isFinite);
    if(data?.schema!=='anaheim.camera.v1'|| !valid(data.position,3)||!valid(data.quaternion,4)||
      data.position[1]<=0||Math.hypot(...data.position)>350||
      Math.abs(Math.hypot(...data.quaternion)-1)>.002||!Number.isFinite(data.aspect)||
      data.aspect<.25||data.aspect>5||!Number.isFinite(data.fov)||data.fov<1||data.fov>155)
      throw Error('Choose a valid Anaheim camera fit JSON.');
    matched=data;preset('matched');
  }
  function fitSize(){
    canvas.style.width=canvas.style.height='';
    if(!view){
      const parent=canvas.parentElement;
      const w=Math.min(parent.clientWidth,parent.clientHeight*fit.aspect);
      canvas.style.width=w+'px';
      canvas.style.height=(w/fit.aspect)+'px';
    }
  }
  function preset(id){
    view=presets[id];fit=id==='photo'?photoCamera:matched;
    angle=view?view[0]*Math.PI/180:0;pitch=0;zoom=1;
    fitSize();
  }
  preset('end');
  function move(dx=0,dy=0,mag=1){
    if(!view)return;
    angle-=dx*.005; pitch=clamp(pitch+dy*.003,-.33,.42);
    zoom=clamp(zoom*mag,.62,2.7);
  }
  const look=new T.Vector3();
  function project(){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(w!==width||h!==height){
      width=w;height=h;
      const s=Math.min(1.8,window.devicePixelRatio,Math.sqrt(3100000/(w*h)));
      renderer.setSize(w*s,h*s,false);
      target.setSize(Math.min(800,Math.ceil(w*.55)),Math.min(480,Math.ceil(h*.55)));
      cam.aspect=w/h;
    }
    // The estimated seat lies inside the simplified seating mesh. Clip just
    // the foreground rows for this upper-bowl view, never for rinkside.
    cam.near=!view && fit.position[1]>15 && Math.abs(fit.position[2])>53 ? 9 : .08;
    if(!view){
      cam.position.fromArray(fit.position);
      cam.quaternion.fromArray(fit.quaternion).normalize();
      cam.fov=fit.fov;cam.zoom=1;cam.updateProjectionMatrix();return;
    }
    const [,radius,eye,aim,fov]=view;
    const x=Math.sin(angle),z=Math.cos(angle);
    // Inscribe the orbit inside the lower bowl even when orbiting from behind a goal.
    const rx=Math.min(radius,eye<4?11.5:eye<16?29.8:31.5);
    const distance=1/Math.hypot(x/rx,z/radius);
    cam.position.set(x*distance,eye,z*distance);
    look.set(0,aim+Math.tan(pitch)*distance,0);
    cam.fov=clamp(fov+Math.max(0,1.22-cam.aspect)*32,32,88);
    cam.zoom=zoom;
    cam.lookAt(look);cam.updateProjectionMatrix();
  }
  function render(f,score,reflect){
    project();
    bowl.update(f);display.update(f,score);spots(f);
    sky.intensity=1.05*f.house;key.intensity=.9*f.house;
    if(f.main==='power'){
      boardCam.position.set(18,10,15);
      boardCam.lookAt(0,1,20+4*Math.sin(.4*f.time));
      f.reflection=null;f.reflectionVP=vp;
      rink.update(f);
      display.group.visible=false;
      renderer.setRenderTarget(display.feed);renderer.render(scene,boardCam);
      renderer.setRenderTarget(null);display.group.visible=true;
    }
    if(reflect){
      mirror.copy(cam);
      mirror.position.y*=-1;
      const forward=cam.getWorldDirection(new T.Vector3());forward.y*=-1;
      mirror.up.set(0,1,0).applyQuaternion(cam.quaternion);mirror.up.y*=-1;
      mirror.lookAt(forward.add(mirror.position));mirror.updateMatrixWorld();
      vp.multiplyMatrices(mirror.projectionMatrix,mirror.matrixWorldInverse);
      rink.ice.visible=false;
      renderer.setRenderTarget(target);renderer.render(scene,mirror);
      renderer.setRenderTarget(null);
      rink.ice.visible=true;
    }
    f.reflection=reflect?target.texture:null;f.reflectionVP=vp;
    rink.update(f);
    renderer.render(scene,cam);
  }
  if(location.search.includes('verify')){
    scene.traverse(o=>{
      if(!o.geometry)return;
      for(const [name,attr] of Object.entries(o.geometry.attributes)){
        let i=attr.array.findIndex(v=>!Number.isFinite(v));
        if(i>=0)throw Error('Bad geometry '+[o.name,name,i,attr.count,JSON.stringify(o.material.defines),o.geometry.id].join(','));
      }
    });
  }
  return {render,move,preset,fitCapture,fitSize, stats:()=>({...renderer.info.render})};
}
