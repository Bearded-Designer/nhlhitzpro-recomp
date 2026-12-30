import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// Dimensions in metres. The rink is independent of the game’s unknown camera and collision data.
const FT = 0.3048, X = 42.5 * FT, Z = 100 * FT, R = 28 * FT;
const GOAL = 89 * FT, DOT = 22 * FT, CIRCLE = 15 * FT;
const RED = '#ce4054', BLUE = '#2362a6', ORANGE = '#ff590e', INK = '#131922';
const TAU = Math.PI * 2;

function canvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c.getContext('2d');
}
function texture(c) {
  const t = new THREE.CanvasTexture(c.canvas);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}
function path(c, fill, d, stroke, width = 0) {
  const p = new Path2D(d);
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = width; c.stroke(p); }
  if (fill) { c.fillStyle = fill; c.fill(p); }
}
function circle(c, x, y, r, fill, width, stroke) {
  c.beginPath(); c.arc(x, y, r, 0, TAU);
  if (fill) { c.fillStyle = fill; c.fill(); }
  if (width) { c.strokeStyle = stroke; c.lineWidth = width; c.stroke(); }
}
function rect(c, x, y, w, h, color) {
  c.fillStyle = color; c.fillRect(x, y, w, h);
}
function type(c, value, x, y, w, h, color, weight = 900) {
  c.save(); c.translate(x, y);
  c.font = weight + ' 100px "Barlow Condensed",Arial,sans-serif';
  c.textAlign = 'center'; c.textBaseline = 'alphabetic';
  const m = c.measureText(value);
  const ascent = m.actualBoundingBoxAscent || 74;
  const descent = m.actualBoundingBoxDescent || 0;
  c.scale(w / m.width, h / (ascent + descent));
  c.fillStyle = color;
  c.fillText(value, 0, (ascent - descent) / 2);
  c.restore();
}

// Both emblems are original artwork in local coordinates -1…1.
export function drawA(c, x=0, y=0, size=1.9) {
  c.save(); c.translate(x,y); c.scale(size/1.9, size/1.9);
  c.lineJoin = 'round';
  path(c, INK, 'M-1 -.38 L-.19 -.38 L.13 -.68 L.63 -.68 L.9 .59 L.27 .59 L.23 .4 L-.21 .4 L-.38 .59 L-.98 .59 L-.51 .09 L-.69 .09 Z', '#fff', .07);
  path(c, ORANGE, 'M-.83 .52 L.17 -.61 L.57 -.61 L.8 .52 L.34 .52 L.29 .31 L-.24 .31 L-.42 .52 Z');
  path(c, INK, 'M-.04 .105 L.21 -.23 L.257 .105 Z');
  path(c, '#ffeac0', 'M-.43 .18 L.19 -.55 L.51 -.55 L.211 -.48 Z');
  path(c, ORANGE, 'M-.91 -.325 L-.29 -.325 L-.45 -.17 L-.77 -.17 Z M-.75 -.107 L-.5 -.107 L-.63 .028 Z');
  c.restore();
}

export function drawMask(c, x=0, y=0, size=1.5) {
  c.save(); c.translate(x,y); c.scale(size/1.5, size/1.5);
  c.lineJoin = 'round';
  // Faceted goalie mask with an angular crown and paired ventilation slots.
  path(c, '#151820', 'M0 -1 Q.7 -.97 .74 -.4 L.7 .01 L.51 .44 L.24 .91 L0 .99 L-.24 .91 L-.51 .44 L-.7 .01 L-.74 -.4 Q-.7 -.97 0 -1Z', '#fffaf0', .045);
  for (const sign of [-1, 1]) {
    c.save(); c.scale(sign, 1);
    path(c, '#fff4dc', 'M0 -.935 C.36 -.94 .655 -.732 .683 -.36 L.64 -.096 L.425 .458 L.205 .858 L0 .924 Z');
    path(c, ORANGE, 'M0 -.942 L.045 -.942 L.165 -.612 L.415 -.805 L.31 -.48 L.518 -.562 L.29 -.28 L0 -.4 Z');
    path(c, INK, 'M0 -.767 L.084 -.49 L.207 -.573 L.088 -.32 L0 -.299 Z');
    path(c, INK, 'M.055 -.169 Q.289 -.304 .626 -.324 L.561 -.1 Q.415 .04 .198 .058 Z');
    path(c, ORANGE, 'M.177 -.156 L.526 -.238 L.451 -.138 L.252 -.081 Z');
    path(c, INK, 'M.568 .049 L.411 .456 L.303 .535 L.465 .103 Z');
    path(c, ORANGE, 'M.142 .156 L.234 .394 L.391 .206 L.235 .579 Z');
    for (let j = 0; j < 3; j++) {
      circle(c, .112 + .09 * j, -.82 + j * .061, .025, INK);
      circle(c, .096 + .104 * j, .525 + j * .013, .031, INK);
    }
    circle(c, .085, .665, .033, INK);
    circle(c, .181, .666, .032, INK);
    circle(c, .083, .787, .028, INK);
    c.restore();
  }
  path(c, INK, 'M0 -.033 L.074 .208 L0 .161 L-.074 .208 Z');
  c.restore();
}

function makeProjection() {
  const c = canvas(1024, 1024);
  c.translate(512, 512); c.scale(487, 487);
  drawMask(c);
  return texture(c);
}
function introWordmark() {
  // A single small alpha map. The two ends of the ice read from opposite seats.
  const c = canvas(1024, 160);
  type(c, 'A N A H E I M', 512, 80, 876, 135, '#fff');
  return texture(c);
}
function dot(c, x, z) {
  circle(c, x, z, FT, null, .05, RED);
  c.save(); c.beginPath(); c.arc(x, z, FT - .03, 0, TAU); c.clip();
  rect(c, x - .202, z - .31, .404, .62, RED); c.restore();
}
function goalZone(c) {
  for (const i of [-1, 1]) {
    const x = DOT * i, z = 69 * FT;
    circle(c, x, z, CIRCLE, null, .063, RED);
    dot(c, x, z);
    for (const j of [-1, 1]) {
      for (const k of [-1, 1]) {
        rect(c, x + k * .61, z + j * .45, k * .88, .059 * j, RED);
        rect(c, x + k * .61, z + j * .45, k * .059, j * 1.13, RED);
        rect(c, x + k * (CIRCLE - .055), z + j * .88, k * .59, .057, RED);
      }
    }
    dot(c, x, 20 * FT);
    c.beginPath(); c.moveTo(i * 11 * FT, GOAL); c.lineTo(i * 14 * FT, Z);
    c.strokeStyle = RED; c.lineWidth = .066; c.stroke();
  }
  c.save(); c.translate(0, GOAL);
  path(c, '#8bc9ec', 'M-1.219 0 V-1.363 A1.829 1.829 0 0 1 1.219 -1.363 V0Z', RED, .065);
  rect(c, -X, -.031, 2 * X, .062, RED);
  // Short, soft contact shadows keep the posts grounded even in unlit mode.
  c.save(); c.scale(1.23, .99);
  const shadow = c.createRadialGradient(0,.55,.21,0,.55,1.17);
  shadow.addColorStop(0,'#1923354d'); shadow.addColorStop(1,'#19233500');
  rect(c,-1.3,-.7,2.6,2.6,shadow); c.restore();
  c.restore();
  rect(c, -X, 25 * FT - .1524, 2 * X, FT, BLUE);
  type(c, 'HONDA', -1.21, 11, 4.17, .97, '#b43943');
  type(c, 'CENTER', 2.2, 11.1, 2.36, .72, '#445466', 700);
}

function icePaint() {
  const c = canvas(2048, 4096);
  rect(c, 0, 0, 2048, 4096, '#eaf3fc');
  c.translate(1024, 2048); c.scale(64, 64);
  for (let i = 0; i < 2; i++) { goalZone(c); c.rotate(Math.PI); }
  rect(c, -X, -.1524, 2 * X, FT, RED);
  for (let i = -36; i < 36; i++) rect(c, i * .36, -.045, .21, .09, '#f4faff');
  circle(c, 0, 0, CIRCLE, '#dfebf5', .072, BLUE);
  circle(c, 0, 0, 4.24, null, .052, '#879bab');
  circle(c, 0, 0, 4.05, null, .04, ORANGE);
  c.save(); c.scale(3.82, 3.68); drawA(c); c.restore();
  type(c, 'A N A H E I M', 0, 2.874, 3.98, .571, INK);
  // Four low-contrast sponsors on the neutral zone.
  for (let i = 0; i < 2; i++) {
    type(c, 'PACIFIC', -6.97, 3.35, 3.38, .96, '#486887');
    type(c, 'C O A S T', -6.97, 4.23, 2.75, .39, '#738da6');
    type(c, 'SOCAL', 6.97, 3.62, 3.64, 1.08, '#46728a');
    c.rotate(Math.PI);
  }
  // Seeded skate marks. Vary radius, pressure and direction to avoid a repeating tile.
  let seed = 884;
  const rand = () => ((seed = Math.imul(1664525, seed) + 1013904223 >>> 0) / 4294967296);
  for (let i = 0; i < 14300; i++) {
    const x = rand() * X * 2 - X, z = rand() * Z * 2 - Z;
    const a = rand() * TAU, r = 1.2 + rand() * 7;
    const b = a + (.17 + rand() * 2.4) / r;
    c.beginPath(); c.arc(x - Math.cos(a) * r, z - Math.sin(a) * r, r, a, b);
    c.lineWidth = .009 + rand() * .02;
    c.strokeStyle = rand() < .36 ? 'rgba(63,104,145,.115)' : 'rgba(255,255,255,.74)';
    c.stroke();
  }
  return texture(c);
}

function iceSurface(outline) {
  const vertices = [0,0,0], idx = [];
  for (const {x,z} of outline) vertices.push(x,0,z);
  for (let i = 0; i < outline.length; i++) idx.push(0, (i+1) % outline.length + 1, i+1);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(vertices,3));
  geo.setIndex(idx);
  const mat = new THREE.ShaderMaterial({
    uniforms: {
      uPaint:{value:icePaint()}, uMask:{value:makeProjection()},
      uScreen:{value:null}, uVP:{value:new THREE.Matrix4()}, uMirror:{value:0},
      uTime:{value:0}, uWash:{value:new THREE.Color()}, uEnergy:{value:.24},
      uIce:{value:1}, uProjection:{value:0}, uIntroType:{value:introWordmark()},
      uIntro:{value:false}, uLocalTime:{value:0}, uSpot:{value:0}
    },
    vertexShader:`
      varying vec3 vWorld;
      void main() {
        vWorld = (modelMatrix * vec4(position,1.)).xyz;
        gl_Position = projectionMatrix * viewMatrix * vec4(vWorld,1.);
      }`,
    fragmentShader:`
      uniform sampler2D uPaint, uMask, uScreen, uIntroType;
      uniform mat4 uVP;
      uniform float uTime, uEnergy, uIce, uProjection, uMirror, uLocalTime, uSpot;
      uniform bool uIntro;
      uniform vec3 uWash;
      varying vec3 vWorld;

      float grain(vec2 p) {
        vec3 p3 = fract(vec3(p.xyx) * .1031);
        p3 += dot(p3, p3.yzx + 33.33);
        return fract((p3.x + p3.y)*p3.z);
      }

      float stripe(float distanceToLine, float width, float feather) {
        return 1.-smoothstep(width, width+feather, abs(distanceToLine));
      }

      // ANA-CLIP-02, 7.10 s and ANA_08. Anchor each rotating pool to a real
      // dot. The caller fades the four rings independently of the ribbon LEDs.
      vec3 introLight(vec2 p) {
        vec2 end = vec2(p.x*sign(p.y),abs(p.y));
        vec2 delta = abs(end)-vec2(6.7056,21.0312);
        float radius = length(delta);
        float t = uLocalTime;
        float theta = atan(delta.y,delta.x+1.e-5);
        float phase = theta + 1.05*t + .08*radius;
        vec3 spectrum = .5+.5*cos(phase+vec3(.1,-2.1,2.1));
        vec3 prism = spectrum*spectrum;
        float fill = 1.-smoothstep(2.75,3.2,radius);
        float lamp = smoothstep(.32,.95,cos(phase*3.+radius*.36));
        float ring = stripe(radius-4.572,.1,.15) + stripe(radius-3.95,.035,.13);
        float arcs = stripe(radius-3.45,.11,.12)*smoothstep(-.54,.1,cos(2.*phase));
        vec3 light = (.24+prism*.64)*fill*(.46+.62*lamp);
        light += vec3(.96,.9,.88)*(.56*ring+.72*arcs);
        light += (.13+.36*prism)*stripe(radius-4.22,.12,.68);
        // The lines connecting the four circles travel across the ice, while
        // the rings and city lettering remain fixed to the playing surface.
        float sweep = end.y + .51*abs(end.x) - 2.6*sin(t*.74+end.x*.14);
        float bands = stripe(sweep-18.,.24,.29)+stripe(sweep-28.,.68,.57);
        light += (1.-fill)*bands*mix(vec3(.76,.12,.02),prism,.69)*.78;
        float center = length(p);
        light += vec3(.96,.21,.02) * stripe(center-4.54,.2,.42);
        light += vec3(.33,.19,.09)*(1.-smoothstep(4.,6.5,center));
        vec2 uv = vec2(end.x,10.8-end.y)/vec2(20.,3.45)+.5;
        float letters = texture2D(uIntroType,clamp(uv,0.,1.)).a;
        float orange = smoothstep(.5,.9,cos(.47*end.x-1.6*t));
        light += letters*mix(vec3(.91,.82,.68),vec3(1.,.16,.01),orange);
        return light + uWash*.08;
      }

      // ANA-CLIP-01, 9.00–9.50 s and ANA_07. A soft diagonal color change
      // crosses the end lines behind our original, stationary mask.
      vec3 breakLight(vec2 p) {
        float t = uLocalTime;
        // Hold each palette for two seconds. The half-second sweep echoes
        // the two observed phone frames without assuming a game-clock cue.
        float phase = mod(t,5.);
        float wipe = mix(1.32,-1.32,smoothstep(2.,2.5,phase)-smoothstep(4.5,5.,phase));
        float cold = smoothstep(-.24,.24,p.y*.029+p.x*.017-wipe);
        vec3 base = mix(vec3(.88,.025,.034),vec3(.032,.14,.93),cold);
        vec3 trim = mix(vec3(1.,.35,.025),vec3(.67,.89,1.),cold);
        float lane = abs(p.y)-abs(p.x)*.66;
        float slide = lane+1.26*sin(t*1.26);
        float wing = stripe(slide-15.,1.82,.27)+stripe(slide-21.5,1.2,.25);
        float accent = stripe(slide-18.55,.22,.22)+stripe(slide-23.96,.42,.24);
        float edge = stripe(abs(p.x)-11.8,.24,.17);
        float glow = 1.-smoothstep(.03,.45,abs(p.y*.029+p.x*.017-wipe));
        vec3 light = base*(.51+.26*wing) + trim*(.57*accent+.18*edge+.26*glow);
        vec2 uv = vec2(p.x,-p.y)/vec2(28.,33.)+.5;
        vec4 mask = texture2D(uMask,clamp(uv,0.,1.));
        float ink = 1.-smoothstep(.03,.36,mask.r);
        vec3 art = mask.rgb*mix(vec3(1.,.91,.82),vec3(.77,.94,1.),cold);
        art += ink*base*.033;
        return mix(light,art,mask.a);
      }

      void main() {
        vec2 p = vWorld.xz;
        vec3 albedo = texture2D(uPaint, vec2(.5)+p*vec2(1./32.,-1./64.)).rgb;
        float noise = grain(floor(p*105.))-.5;
        vec2 d = abs(p) - vec2(4.4196,21.9456);
        float edge = 8.5344 - (length(max(d,0.)) + min(max(d.x,d.y),0.));
        float ao = .67 + .21*smoothstep(.0,.54,edge) + .12*smoothstep(.0,3.2,edge);
        float pools = .5 + .5*cos(p.x*.54)*cos(p.y*.35);
        float angle = abs(normalize(cameraPosition-vWorld).y);
        vec3 color = albedo*ao*(.92+.08*pools+.038*noise)*uIce;
        float rim = 1. - smoothstep(0.,4.,edge);
        float sweep = pow(.5+.5*sin(.29*p.y + uTime*1.45 + p.x*.24),3.);
        // Keep live ice neutral, with any moving color spill close to the boards.
        color += uWash*uEnergy*(.003+.082*rim)*(.36+.64*sweep);
        if (uProjection > .001) {
          vec3 light = uIntro ? introLight(p) : breakLight(p);
          // Keep the ice paint and skate wear visible through the projection.
          vec3 projected = color*.21 + light*(.6+.38*albedo)*ao*(1.+.046*noise);
          color = mix(color,projected,uProjection);
        }
        // ANA-01, 06:06 elapsed. Preview a soft, warm oval by the glass.
        // This is a lighting path, independent of any skater positions.
        if (uSpot > .001) {
          vec2 delta = (p-vec2(-9.45,13.+3.25*sin(uTime*.57)))/vec2(1.8,2.8);
          float r = length(delta);
          float pool = (1.-smoothstep(.37,1.08,r))+.22*(1.-smoothstep(.3,1.65,r));
          color *= 1.-uSpot*.073;
          color += uSpot*pool*vec3(.34,.24,.125)*(.33+.67*albedo);
        }
        // Reflections follow the viewing angle independently of light painted
        // on the ice. Draw them last so they remain visible across the mask.
        if (uMirror > .5) {
          vec4 h = uVP*vec4(vWorld,1.);
          vec2 uv = .5+.5*h.xy/h.w;
          vec2 smear = vec2(.0017,.008)*(1.+abs(noise));
          uv += vec2(grain(floor(p*16.))-.5,noise)*smear*1.18;
          vec3 reflectance = .30*texture2D(uScreen,uv).rgb;
          reflectance += .175*texture2D(uScreen,uv+smear).rgb;
          reflectance += .175*texture2D(uScreen,uv-smear).rgb;
          reflectance += .175*texture2D(uScreen,uv+vec2(-smear.x,smear.y)).rgb;
          reflectance += .175*texture2D(uScreen,uv-vec2(-smear.x,smear.y)).rgb;
          // The low Fresnel term leaves the markings visible throughout play.
          float fresnel = pow(1.-angle,2.);
          float k = (.067+.23*fresnel+.13*(1.-uIce)) * (.87+.24*noise);
          color = color * (1.-.42*k) + min(reflectance,vec3(2.)) * k * 1.45;
        }
        gl_FragColor = vec4(color,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  });
  const ice = new THREE.Mesh(geo,mat);
  ice.name = 'Ice | painted surface and display reflections';
  return ice;
}

function outlinePoints() {
  const points = [];
  for (let i = 0; i < 4; i++) {
    const sx = [1,1,-1,-1][i], sz = [-1,1,1,-1][i];
    for (let j = 0; j <= 28; j++) {
      const angle = (i - 1 + j/28)*Math.PI/2;
      points.push({x:sx*(X-R)+R*Math.cos(angle), z:sz*(Z-R)+R*Math.sin(angle),
                   nx:Math.cos(angle), nz:Math.sin(angle)});
    }
  }
  return points;
}

function adsTexture() {
  const c = canvas(4096,128);
  rect(c,0,0,4096,128,'#e8eff8');
  const signs = [
    ['ANAHEIM', ORANGE], ['HONDA', '#b62b37'], ['PACIFIC COAST', '#256cad'],
    ['SOCAL', '#284357'], ['THE POND', '#167d78'], ['ORANGE COUNTY', '#232937']
  ];
  for (let i = 0; i < 6; i++) {
    const x = 4096*(i+.5)/6;
    type(c, signs[i][0], x+37, 64, 422, 76, signs[i][1]);
    c.save(); c.translate(x-232,64);
    if (i===0) drawA(c, 0, 0, 121);
    else {
      c.transform(1,0,-.32,1,0,0);
      rect(c,-40,-38,23,76,signs[i][1]); rect(c,-9,-25,23,63,signs[i][1]);
      rect(c,22,-11,23,49,signs[i][1]);
    }
    c.restore();
  }
  for (let i=0; i<20; i++) rect(c,i*4096/20,0,1,128,'#aeb6c1');
  const t = texture(c);
  t.wrapS = THREE.RepeatWrapping;
  return t;
}

function boardStrip(points,profile,repeats,skipBench=false) {
  const v = [], uv = [], index = [];
  const len = points.map((p,i) => {
    const q = points[(i+1)%points.length];
    return Math.hypot(p.x-q.x,p.z-q.z);
  });
  const total = len.reduce((a,b)=>a+b,0);
  let s=0;
  for (let i=0;i<=points.length;i++) {
    const p=points[i%points.length];
    for (const [off,y,t] of profile) {
      v.push(p.x+p.nx*off,y,p.z+p.nz*off);
      uv.push(s*repeats/total,t);
    }
    if (i===points.length) break;
    s+=len[i];
    if (skipBench && Math.abs(p.x)>X-.001 && Math.abs(p.z)<11.75 &&
        Math.abs(points[i+1].z)<11.75) continue;
    for (let j=0;j<profile.length-1;j++) {
      const k=i*profile.length+j, n=k+profile.length;
      index.push(k,n,n+1,k,n+1,k+1);
    }
  }
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(v,3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  g.setIndex(index); g.computeVertexNormals();
  return g;
}

function structures(scene, points) {
  const bits=[];
  const add=(geo,mat)=>{
    const m=new THREE.Mesh(geo,mat);
    scene.add(m);
    return m;
  };
  const part=(geo,color)=>{
    const g=geo.index?geo.toNonIndexed():geo;
    const col = new THREE.Color(color);
    const colors = new Float32Array(g.attributes.position.count*3);
    for(let k=0;k<colors.length;k+=3) col.toArray(colors,k);
    g.setAttribute('color',new THREE.BufferAttribute(colors,3));
    bits.push(g);
  };
  const box=(w,h,d,x,y,z,col)=>part(new THREE.BoxGeometry(w,h,d).translate(x,y,z),col);
  const bar=(a,b,r,col)=>{
    const va=new THREE.Vector3(...a), vb=new THREE.Vector3(...b);
    const dir=vb.clone().sub(va), center=va.add(vb).multiplyScalar(.5);
    const geo=new THREE.CylinderGeometry(r,r,dir.length(),8);
    geo.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),dir.normalize()));
    part(geo.translate(center.x,center.y,center.z),col);
  };
  const basic = new THREE.MeshBasicMaterial({map:adsTexture()});
  add(boardStrip(points,[[0,.158,0],[0,1.056,1]],5),basic);
  part(boardStrip(points,[[0,0,0],[0,.158,1]],1),'#ffbc13');
  part(boardStrip(points,[[0,1.056,0],[0,1.12,1],[.18,1.12,0],[.18,1.052,1]],1),'#d32332');
  part(boardStrip(points,[[.18,1.052,0],[.18,0,1]],1),'#41546a');
  const glassPoints=[];
  for(let i=0;i<points.length;i++){
    const p=points[i], q=points[(i+1)%points.length];
    glassPoints.push(p);
    if(Math.abs(p.z-q.z)>35){
      for(const z of [-11.65,11.65]) glassPoints.push({...p,z:Math.sign(p.x)*z});
    }
  }
  const glassGeo=boardStrip(glassPoints,[[.093,1.12,0],[.093,3.25,1]],1,true);
  const glass = new THREE.MeshBasicMaterial({
    color:0xa9d9fc, transparent:true, opacity:.085, side:THREE.DoubleSide, depthWrite:false
  });
  glass.forceSinglePass=true;
  add(glassGeo,glass);
  part(boardStrip(glassPoints,[[.092,3.233,0],[.092,3.25,1],[.124,3.25,0]],1,true),'#9bb3bf');
  // Keep glass joins narrow enough that they don't block the near end camera.
  let s=0;
  for(let i=0;i<points.length;i++){
    const p=points[i],q=points[(i+1)%points.length];
    const len=Math.hypot(q.x-p.x,q.z-p.z);
    while(s<len){
      const f=s/len;
      const x=p.x+(q.x-p.x)*f+p.nx*.093,z=p.z+(q.z-p.z)*f+p.nz*.093;
      if(Math.abs(z)>11.65){
        box(.022,2.13,.022,x,2.185,z,0x668898);
        box(.072,.21,.072,x,1.225,z,0x344552);
        box(.061,.059,.061,x,3.23,z,0x37444c);
      }
      s+=1.68;
    }
    s-=len;
  }
  for(const side of [-1,1]){
    const x=side*(X+2.15);
    const breaks=side<0?[-11.65,0,11.65]:[-11.65,-3.5,3.5,11.65];
    box(.133,1.4,23.38,x,.7,0,0x293749);
    box(.191,.094,23.42,x,1.43,0,ORANGE);
    box(1.95,.162,23.3,side*(X+1.17),.075,0,0x15202b);
    for(let i=1;i<breaks.length;i++){
      const length=breaks[i]-breaks[i-1]-.33, z=(breaks[i]+breaks[i-1])*.5;
      box(.5,.16,length,side*(X+1.66),.64,z,0x92614a);
      box(.154,.49,length,side*(X+1.64),.388,z,0x27303f);
      for(let j=0;j<length;j+=1.1){
        box(.077,.19,.077,side*(X+1.95),1.44,z+j-length*.5,0xfd7319);
      }
    }
    for(const z of breaks){
      box(2.06,1.15,.088,side*(X+1.146),.57,z,0x909dab);
      box(.074,2.16,.074,side*(X+.092),2.2,z,0x374650);
      box(.072,1.87,.072,x,2.4,z,0x374650);
      box(2.19,.05,.054,side*(X+1.146),3.266,z,0x708799);
    }
  }

  // Regulation opening with a curved foot, shorter roof and white cord mesh.
  const net=canvas(256,256);
  rect(net,0,0,256,256,'#f9ffff33');
  for(let i=0;i<12;i++){
    rect(net,i*256/12,0,2.75,256,'white');
    rect(net,0,i*256/12,256,2.75,'white');
  }
  const map=texture(net);
  map.wrapS=map.wrapT=THREE.RepeatWrapping;
  const netMat=new THREE.MeshBasicMaterial({map,side:THREE.DoubleSide,transparent:true,opacity:.74,depthWrite:false});
  netMat.forceSinglePass=true;
  for(const side of [-1,1]){
    const at=(x,y,z=0)=>[x,y,side*(GOAL+z)];
    const post=0xed122a, border=0xf3fbff;
    for(const sx of [-1,1]) bar(at(sx*.93,0),at(sx*.93,1.24),.038,post);
    bar(at(-.95,1.24),at(.95,1.24),.038,post);
    bar(at(0,.05,1.22),at(0,1.22,.62),.028,border);
    const v=[],uv=[],indices=[];
    for(let j=0;j<=12;j++){
      const a=Math.PI*j/12;
      const top=at(.93*Math.cos(a),1.216,.62*Math.sin(a));
      const base=at(.93*Math.cos(a),.05,1.22*Math.sin(a));
      if(j){
        const k=v.length/3;
        bar(v.slice(-6,-3),base,.05,post);
        bar(v.slice(-3),top,.026,border);
        indices.push(k-2,k-1,k,k-1,k+1,k,1,k-1,k+1);
      }
      v.push(...base,...top);
      uv.push(j*.5,0,j*.5,2);
    }
    const g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.Float32BufferAttribute(v,3));
    g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2)); g.setIndex(indices);
    add(g,netMat);
  }
  const trim = new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide});
  add(mergeGeometries(bits),trim);
  return {basic,trim,glass,netMat};
}

export function createRink(scene) {
  const outline=outlinePoints();
  const ice=iceSurface(outline), u=ice.material.uniforms;
  scene.add(ice);
  const {basic,trim,glass,netMat}=structures(scene,outline);
  function update(f){
    u.uTime.value=f.motion ? f.time : 0;
    u.uWash.value.copy(f.wash);
    u.uIce.value=f.ice;
    u.uEnergy.value=f.energy;
    u.uIntro.value=f.projectionMode==='intro';
    u.uProjection.value=u.uIntro.value || f.projectionMode==='break' ? f.projection : 0;
    u.uLocalTime.value=f.motion ? f.projectionTime ?? 0 : 0;
    u.uSpot.value=f.spot ?? 0;
    u.uMirror.value=f.reflection && f.reflectionVP ? 1 : 0;
    if (u.uMirror.value) {
      u.uScreen.value=f.reflection;
      u.uVP.value.copy(f.reflectionVP);
    }
    basic.color.setScalar(.21+.7*f.ice);
    basic.color.lerp(f.wash,.14*f.energy);
    trim.color.setScalar(.26+.74*f.ice);
    netMat.color.copy(trim.color);
    glass.opacity=.049+.028*f.ice;
    glass.color.setHex(0xa9d9fc).lerp(f.wash,.41*f.energy);
  }
  return {ice,update};
}
