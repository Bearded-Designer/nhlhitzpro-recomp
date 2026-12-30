/*
 * Anaheim bowl study. All lengths are design estimates in metres, y-up.
 * The stepped terraces, gangways, suites and trusses use continuous geometry.
 * Spectators are baked into a small seeded atlas, with one quad per seat.
 */
import * as T from 'three';

const TAU = 2 * Math.PI;
const V = (x, y, z) => new T.Vector3(x, y, z);
const X = 4.25, Z = 20.86;
const length = w => 4*(X+Z) + TAU*(w-X);

// Uniform distance around each terrace. Start at the centre of the +z end.
function point(u, w, y) {
  const r = w-X, a = r*Math.PI*.5, edge = length(w)*.5;
  let d = ((u%1+1)%1)*edge*2;
  const s = d >= edge ? -1 : 1;
  d %= edge;
  if (d < X) return V(d*s, y, (Z+r)*s);
  if ((d -= X) < a) return V(s*(X+r*Math.sin(d/r)), y, s*(Z+r*Math.cos(d/r)));
  if ((d -= a) < 2*Z) return V(w*s, y, s*(Z-d));
  if ((d -= 2*Z) < a) return V(s*(X+r*Math.cos(d/r)), y,-s*(Z+r*Math.sin(d/r)));
  return V(s*(X-d+a), y,-s*(Z+r));
}

function atlasTexture(width,height,draw) {
  const canvas = document.createElement('canvas');
  canvas.width=width;
  canvas.height=height;
  draw(canvas.getContext('2d'));
  const tex = new T.CanvasTexture(canvas);
  tex.colorSpace = T.SRGBColorSpace;
  tex.anisotropy=4;
  return tex;
}

function stands(random) {
  const cloths = ['#4a515d','#283144','#f0762d','#203754','#fff4ea','#e95e22','#171f33','#d54807',
    '#304c62','#f47026','#edf3ff','#52485f','#24262a','#f0631f','#53515c','#2e3b44','#222c3b'];
  const hair = ['#19151a','#43302c','#271d21','#996038','#dac6a2','#594644'];
  const skin = ['#e1ac8c','#edad8d','#9f6851','#dda07d','#f7bf9e','#805242','#cd8f74'];
  const pick = list => list[Math.floor(random()*list.length)];
  return atlasTexture(1024,2048,c=>{
    for(let s=0;s<64;s++) {
      c.save();
      c.translate((s%8)*128, Math.floor(s/8)*256);
      function ellipse(x,y,w,h,col) {
        c.beginPath(); c.ellipse(x,y,w,h,0,0,TAU);
        c.fillStyle=col; c.fill();
      }
      function rect(x,y,w,h,r,col) {
        c.beginPath(); c.roundRect(x,y,w,h,r);
        c.fillStyle=col; c.fill();
      }
      rect(13,81,102,125,19,'#556070');
      rect(13,84,102,125,18,'#283246');
      rect(17,91,94,103,16,'#343a4b');
      rect(15,170,98,56,11,'#1d2632');
      rect(4,157,10,83,4,'#555767'); rect(114,157,10,83,4,'#555767');
      if(s>=6) {
        const shirt=pick(cloths), head=pick(skin), top=pick(hair);
        const badge = random()<.5 ? '#e7e5dd' : '#272228';
        const lean=3+random()*23, cx=56+random()*16;
        rect(18,169,41,83,17,'#222a35'); rect(69,169,41,83,17,'#202632');
        rect(12,68+lean,104,113-lean,30,shirt);
        rect(26,75+lean,76,103-lean,12,shirt);
        rect(15,156,98,7,1,badge);
        ellipse(cx,70+lean,18,11,'#2b252e');
        rect(cx-10,54+lean,20,20,8,head);
        ellipse(cx,42+lean,20,26,head);
        ellipse(cx,31+lean,22,19,top);
        ellipse(cx,23+lean,17,10,top);
        if(random()<.5) {
          const cap=pick(cloths);
          rect(cx-21,15+lean,42,20,12,cap);
          rect(cx-21,31+lean,51,5,3,cap);
        }
        ellipse(cx,55+lean,6,2,'#944f41');
        ellipse(cx-7,43+lean,2,2,'#463735');
        ellipse(cx+7,43+lean,2,2,'#463735');
        if(random()<.74){
          c.fillStyle=badge;
          c.font="900 28px 'Barlow Condensed', sans-serif";
          c.textAlign='center'; c.fillText(pick(['8','9','19','23','24','27','61','91']),64,119+lean);
        }
        for (const side of [-1,1]) {
          rect(side>0?94:11,102+lean,24,66-lean,10,'#0814264c');
          rect(side>0?95:10,125+lean*.4,23,7,3,badge);
          ellipse(64+side*27,163,10,9,head);
        }
      }
      const grad=c.createLinearGradient(0,20,0,250);
      grad.addColorStop(0,'#fffaf913');
      grad.addColorStop(.36,'#0113272a'); grad.addColorStop(1,'#090a17c7');
      c.globalCompositeOperation='source-atop'; c.fillStyle=grad;
      c.fillRect(0,0,128,256);
      c.restore();
    }
  });
}

function signage() {
  return atlasTexture(2048,768,c=>{
    c.textAlign='center';
    c.font='900 170px Georgia, serif'; c.fillStyle='#ff3321';
    c.fillText('HONDA',676,170);
    c.font="700 156px 'Barlow', sans-serif"; c.fillStyle='#fff9eb';
    c.fillText('Center',1375,170);
    c.font="700 58px 'Barlow Condensed', sans-serif";
    for(let i=0;i<4;i++) {
      c.save(); c.translate(512*i+256,256);
      c.beginPath(); c.moveTo(-185,3); c.lineTo(185,3); c.lineTo(185,416);
      c.lineTo(0,508); c.lineTo(-185,416); c.closePath(); c.clip();
      c.fillStyle=['#71425f','#1b3946','#262531','#1a2029'][i]; c.fillRect(-190,0,380,512);
      c.fillStyle=['#86c5c4','#86c5c4','#ee922a','#fd792e'][i];
      c.fillRect(-190,5,380,22);
      c.fillRect(-190,408,380,13);
      c.fillRect(-190,385,380,9);
      c.fillStyle='#fff6e9'; c.font="800 50px 'Barlow Condensed', sans-serif";
      c.fillText(['KARIYA','SELANNE','NIEDERMAYER','CHAMPIONS'][i],0,109,342);
      c.font="900 244px 'Barlow Condensed', sans-serif";
      c.fillText(['9','8','27','2007'][i],0,333,335);
      c.restore();
    }
  });
}

// Indexed geometry batched by response to arena lighting.
class Batch {
  constructor() {
    this.positions=[]; this.colors=[]; this.uv=[]; this.indices=[];
  }
  quad(a,b,c,d,tint,uv=[0,0,1,1],gain=1) {
    const k=this.positions.length/3;
    const color=tint.isColor ? tint : new T.Color(tint);
    for(const p of [a,b,c,d]) {
      this.positions.push(p.x,p.y,p.z);
      this.colors.push(gain*color.r,gain*color.g,gain*color.b);
    }
    this.uv.push(uv[0],uv[1],uv[2],uv[1],uv[2],uv[3],uv[0],uv[3]);
    this.indices.push(k,k+1,k+2,k,k+2,k+3);
  }
  beam(a,b,size,tint) {
    const t=b.clone().sub(a).normalize();
    const e=t.clone().cross(Math.abs(t.y)<.96 ? V(0,1,0) : V(1,0,0)).setLength(size*.5);
    const v=t.clone().cross(e);
    const offsets=[e.clone().add(v),e.clone().sub(v),e.clone().add(v).negate(),v.sub(e)];
    const aa=offsets.map(o=>a.clone().add(o)), bb=offsets.map(o=>b.clone().add(o));
    for(let i=0;i<4;i++) {
      const j=(i+1)%4;
      this.quad(aa[i],aa[j],bb[j],bb[i],tint,undefined,[.65,.83,1,.78][i]);
    }
  }
  strip(start,end,wa,ya,wb,yb,col,n=1,gain=1) {
    let a=point(start,wa,ya), b=point(start,wb,yb);
    for(let i=1;i<=n;i++) {
      const u=start+(end-start)*i/n;
      const c=point(u,wa,ya), d=point(u,wb,yb);
      this.quad(a,c,d,b,col,undefined,gain);
      a=c; b=d;
    }
  }
  ring(w,y,h,col) {this.strip(0,1,w,y,w,y+h,col,176)}
  mesh(scene,material) {
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(this.positions,3));
    geo.setAttribute('color',new T.Float32BufferAttribute(this.colors,3));
    geo.setAttribute('uv',new T.Float32BufferAttribute(this.uv,2));
    if (material.defines.FANS) {
      // Rotate each atlas panel about its own footpoint when viewed edge-on.
      // This keeps the nearest rows legible from the back of the arena.
      const pivots=new Float32Array(this.positions.length);
      for(let i=0;i<this.positions.length;i+=12) {
        const x=(this.positions[i]+this.positions[i+3])*.5;
        const z=(this.positions[i+2]+this.positions[i+5])*.5;
        const w=Math.hypot(this.positions[i]-x,this.positions[i+2]-z);
        for (let j=0;j<4;j++) {
          pivots[i+3*j]=x; pivots[i+3*j+1]=z;
          pivots[i+3*j+2]=(j===0 || j===3) ? -w : w;
        }
      }
      geo.setAttribute('seat',new T.BufferAttribute(pivots,3));
    }
    geo.setIndex(this.indices);
    scene.add(new T.Mesh(geo,material));
  }
}

function lit(uniforms,part,atlas=null) {
  // Pooled light is calculated once per vertex, including for all the crowd cards.
  return new T.ShaderMaterial({
    defines:{ [part]:1, ...(atlas?{HAS_ATLAS:1}:{}) },
    side:T.DoubleSide,
    uniforms:{ ...T.UniformsUtils.clone(T.UniformsLib.fog), ...uniforms, atlas:{value:atlas}},
    fog:true, toneMapped:false,
    vertexShader:`
      #include <fog_pars_vertex>
      uniform float house, phase, energy;
      uniform vec3 wash;
      attribute vec3 color;
      #ifdef FANS
      attribute vec3 seat;
      #endif
      varying vec3 tint;
      varying vec2 st;
      void main(){
        vec3 pt=position;
        #ifdef FANS
          vec2 view=cameraPosition.xz-seat.xy;
          vec2 edge=vec2(view.y,-view.x)/max(.01,length(view));
          pt.xz=seat.xy+edge*seat.z;
          // A little rising movement sweeps through the seats as the wash builds.
          float top=step(.5,fract(uv.y*8.));
          float cheer=smoothstep(.44,1.,energy)*(.5+.5*sin(phase*6.+dot(uv,vec2(0.,34.))+seat.x));
          pt.y+=top*cheer*.18;
        #endif
        vec4 mvPosition=modelViewMatrix*vec4(pt,1.);
        gl_Position=projectionMatrix*mvPosition;
        #include <fog_vertex>
        st=uv;
        float a=atan(position.z*.71,position.x+.0001);
        float y=position.y;
        float sec=.5+.5*cos(9.*a+.28*y+phase);
        float pool=pow(sec,6.)*(.63+.37*cos(.38*y-.2*phase));
        float near=1.-smoothstep(1.,9.,y);
        float upper=smoothstep(10.,19.,y);
        float led=exp(-.38*abs(y-9.6))+exp(-.33*abs(y-14.4));
        vec3 cold=vec3(.81,.9,1.);
        #ifdef TRUSS
          tint=color*(cold*(.24+.51*house)+wash*(.13+5.7*energy*(.43+pool)))
               +wash*energy*energy*(.19+.46*pool);
        #elif defined(LAMP)
          tint=color*(.56+.44*house+wash*energy*.72);
        #elif defined(SIGN)
          tint=color*(.73+.65*house);
        #else
          vec3 spot=vec3(.72,.84,1.)*(1.-energy)+wash*energy*2.4;
          tint=color*(cold*(.04+house*(.2+.39*near-.152*upper))+
           spot*pool*(.19+.69*energy)+wash*(.065+energy*.85)*(.11+led*.45+near*.70));
          tint+=wash*energy*(.05*pool+.008*led);
        #endif
      }`,
    fragmentShader:`
      #include <fog_pars_fragment>
      varying vec3 tint;
      varying vec2 st;
      uniform sampler2D atlas;
      void main(){
        vec4 col=vec4(tint,1.);
        #ifdef HAS_ATLAS
          vec4 pixel=texture2D(atlas,st);
          if(pixel.a<.42) discard;
          col.rgb*=pixel.rgb;
        #endif
        gl_FragColor=col;
        #include <colorspace_fragment>
        #include <fog_fragment>
      }`
  });
}

function tier(main,people,lights,random,upper) {
  const sections=upper?32:22;
  const rows=upper?17:21;
  const rise=i=>upper?15.08+.59*i:.2+.301*i+.0045*i*i;
  const run=i=>(upper?35.45:15.7)+.75*i;
  for(let i=0;i<rows;i++) {
    const y=rise(i), w=run(i), l=length(w+.36), h=rise(i+1)-y;
    const dec=.67/l;
    const shade=upper ? 0x3c4653 : 0x50586a;
    for(let j=0;j<sections;j++) {
      const u=(j-.5)/sections;
      const entry=j%2===0;
      const passage=entry && i>=4 && i<=8;
      const aisle=passage ? dec*2.2 : dec;
      const next=(entry?dec:aisle);
      const a=u+(entry?aisle:dec), b=u+1/sections-next;
      // Normal stairs, or a dark access passage beneath a short lintel.
      const gap=passage?aisle:dec;
      main.strip(u-gap,u+gap,w,y,w+.375,y,passage?0x121724:0x69727f);
      main.strip(u-gap,u+gap,w+.375,y,w+.375,y+h*.5,passage?0x121724:0x565969);
      main.strip(u-gap,u+gap,w+.375,y+h*.5,w+.75,y+h*.5,passage?0x121724:0x67717e);
      main.strip(u-gap,u+gap,w+.75,y+h*.5,w+.75,y+h,passage?0x111620:0x505461);
      if(!passage) {
        if (i%3===0) lights.strip(u-.45/l,u-.29/l,w+.748,y+h-.05,w+.748,y+h,0xffdbae);
        main.beam(point(u,w,y+.94),point(u,w+.75,y+h+.94),.046,0xa7adaf);
        if(i%3===0) main.beam(point(u,w,y),point(u,w,y+.94),.044,0x99a1ac);
      }
      if(entry && i===4) {
        const low=rise(4), high=low+2.5;
        main.strip(u-gap,u+gap,w+.4,low,w+.4,high,0x040608);
        main.strip(u-gap,u+gap,w+.36,high,w+.36,high+.39,0x313a4b);
        lights.strip(u-.001,u+.001,w+.335,high+.07,w+.335,high+.28,0x8be2b6);
        for(const sign of [-1,1]) {
          const x=u+sign*gap;
          main.quad(point(x,w+.36,low),point(x,w+.36,high+.39),
            point(x,w+3.75,high+.39),point(x,w+3.75,low),0x222836);
          main.beam(point(x,w+.36,low),point(x,w+.36,high+.39),.11,0xacb4b8);
        }
      }
      main.strip(a,b,w,y,w+.75,y,shade,4);
      main.strip(a,b,w+.75,y,w+.75,y+h,0x262d3a,4);
      const count=Math.max(1,Math.floor((b-a)*l/.53));
      for(let k=0;k<count;k++) {
        const s=Math.floor(random()*64);
        const t=a+(b-a)*(k+.5)/count, hw=.56*(b-a)/count;
        const w0=w+random()*.2+.28, top=y+1.17+random()*.18;
        const left=(s%8)/8, bot=(7-Math.floor(s/8))/8;
        people.quad(point(t-hw,w0,y+.04),point(t+hw,w0,y+.04),
          point(t+hw,w0+.16,top),point(t-hw,w0+.16,top),0xffffff,
          [left+.002,bot+.001,left+.123,bot+.124],.7+random()*.45);
      }
    }
  }
}

function suites(main,lamp,people,random) {
  main.ring(31.64,8.3,2.14,0x383f4a);
  main.strip(0,1,31.64,10.35,35.45,10.35,0x3e4955,144);
  main.ring(35.2,13.46,1.7,0x384657);
  main.strip(0,1,33.9,13.61,35.8,13.61,0x272e3e,144);
  main.ring(34.25,10.3,3.35,0x151d2b);
  main.ring(31.7,10.98,.06,0xaeb6be);
  main.ring(31.7,11.28,.08,0xb9c1ca);
  for(let i=0;i<62;i++) {
    const a=i/62, b=(i+1)/62;
    main.beam(point(a,31.7,10.35),point(a,31.7,11.28),.06,0xafafac);
    const room=random(), glow=room<.4?.24:1.;
    main.strip(a+.0006,b-.0006,34,10.91,34,13.55,0x3e4550,3,glow);
    main.strip(a+.0006,b-.0006,33.93,12.06,33.93,13.13,0x936a4a,3,glow);
    lamp.strip(a+.002,b-.002,33.86,13.11,33.86,13.2,0xffd59c,3,glow);
    if(room>.16) {
      lamp.strip(a+.001,b-.001,33.85,11.08,33.85,11.15,0xe8d1b1,3,glow*.37);
      main.strip(a+.001,b-.001,33.86,11.24,33.86,11.78,0xac8159,3,glow*.51);
    }
    for(let j=0;j<4;j++) {
      const u=a+(b-a)*j/4;
      main.beam(point(u,33.84,10.87),point(u,33.84,13.61),.103,0x1a2631);
    }
    for(let j=0;j<8;j++) {
      const u=a+(b-a)*j/8;
      const left=Math.floor(random()*8)/8, bot=Math.floor(random()*8)/8;
      people.quad(point(u,32.14,10.37),point(u+.002,32.14,10.37),
        point(u+.002,32.31,11.68),point(u,32.31,11.68),0xffffff,
        [left,bot,left+.125,bot+.125]);
    }
  }
  for (const [w,y,h] of [[31.55,9.65,1.17],[35.1,14.36,1.10]]) {
    for(const sign of [-1,1]) {
      lamp.ring(w-.02,y+sign*(h/2+.045),.035,0x768eac);
    }
  }
}

function overhead(truss,main,lamp,signs) {
  // Corrugated ceiling with suspended steel latticework and gantries.
  main.ring(48.3,24.48,6.5,0x253343);
  main.quad(V(-50,30.7,-67),V(50,30.7,-67),V(50,30.7,67),V(-50,30.7,67),0x1c2734);
  for(let x=-46;x<=46;x+=2) main.beam(V(x,30.4,-65),V(x,30.4,65),.27,0x364453);
  const teal=0x387b85, back=0x255463;
  for(let z=-56;z<=56;z+=8) {
    const half=2*Math.ceil((6+Math.sqrt(44*44-Math.max(0,Math.abs(z)-Z)**2))/2);
    for(const b of [-1,1]) {
      truss.beam(V(-half,29.96,z+b*.61),V(half,29.96,z+b*.61),.29,teal);
      truss.beam(V(-half,26.74,z+b*.61),V(half,26.74,z+b*.61),.32,teal);
      for(let x=-half;x<half;x+=4) {
        const h=(x+half)%8===0;
        truss.beam(V(x,h?26.74:29.96,z+b*.61),V(Math.min(half,x+4),h?29.96:26.74,z+b*.61),.2,b>0?teal:back);
        if (b>0) truss.beam(V(x,26.74,z+.61),V(x,26.74,z-.61),.19,teal);
      }
    }
  }
  for(const x of [-32,-16,0,16,32]) {
    truss.beam(V(x,26.42,-54),V(x,26.42,54),.32,teal);
    truss.beam(V(x,29.62,-54),V(x,29.62,54),.22,back);
    for(let z=-48;z<48;z+=8) {
      truss.beam(V(x,26.42,z),V(x,29.62,z+4),.19,teal);
      truss.beam(V(x,29.62,z+4),V(x,26.42,z+8),.19,teal);
    }
  }
  truss.ring(48,26.5,.32,teal);
  truss.ring(48,29.78,.36,teal);
  for (let i=0;i<60;i++) {
    const a=i/60, b=(i+1)/60;
    truss.beam(point(a,48,24.66),point(a,48,30.58),.28,teal);
    truss.beam(point(a,48,26.6),point(b,48,29.81),.26,back);
  }
  const sparks=[];
  for(const [w,y,n] of [[15.8,23.1,40],[27.1,25,44]]) {
    truss.ring(w,y,.28,0x375a67);
    truss.ring(w,y+.83,.1,0x467d84);
    for(let i=0;i<n;i++) {
      const u=(i+.5)/n;
      truss.beam(point(u,w,y),point(u,w,26.64),.076,0x42767c);
      const dx=.88/length(w);
      main.strip(u-dx,u+dx,w,y,w-.55,y-.82,0x293745,2);
      for(let j=0;j<3;j++) {
        const a=u+(j-1)*dx*.64;
        lamp.strip(a-dx*.24,a+dx*.24,w-.23,y-.11,w-.59,y-.63,0xe3f6ff);
      }
      sparks.push(point(u,w-.43,y-.39));
    }
  }
  // Articulated suspended speaker stacks, paired on either side of the centre display.
  for(const side of [-1,1]) for(const end of [-1,1]) {
    const x=16.65*side, z=12.45*end;
    const corner=(h,w,r)=>V(x+w*.8+r*side*.6,h,z-w*side*end*.6+r*end*.8);
    for(const k of [-1,1]) main.beam(corner(26.7,k*.5,0),corner(21.5,k*.73,0),.064,0x5a6471);
    for(let i=0;i<9;i++) {
      const h=21.6-i*.47, r=.009*i*i;
      const p=k=>corner(h,k*.84,r+.45);
      const q=k=>corner(h-.427,k*.84,r+.45);
      const a=k=>corner(h,k*.84,r-.51);
      const b=k=>corner(h-.427,k*.84,r-.51);
      main.quad(p(-1),p(1),q(1),q(-1),0x12161b);
      main.quad(a(-1),a(1),b(1),b(-1),0x252b30);
      main.quad(q(-1),q(1),b(1),b(-1),0x212733);
      for(const k of [-1,1]) main.quad(a(k),p(k),q(k),b(k),0x41495a);
    }
  }
  for(const side of [-1,1]) {
    const c=(x,y,z)=>V(-x*side,y,z*side);
    main.quad(c(-12,20.7,48.9),c(12,20.7,48.9),c(12,24.1,48.9),c(-12,24.1,48.9),0x101620);
    signs.quad(c(-11.95,20.87,48.86),c(11.95,20.87,48.86),c(11.95,23.97,48.86),c(-11.95,23.97,48.86),0xffffff,[.095,2/3,.907,1]);
    for(const x of [-10,10]) main.beam(c(x,24,48.93),c(x,26.88,48.93),.19,0x465160);
    for(let i=0;i<4;i++) {
      const x=[-19,-14.6,14.6,19][i];
      const pos=(k,y)=>c(x+k*2.7,y,46.9-.44*Math.abs(x+k*2.7));
      signs.quad(pos(-1,17.2),pos(1,17.2),pos(1,23.6),pos(-1,23.6),0xffffff,
        [i/4,0,(i+1)/4,2/3]);
      for(const k of [-.65,.65]) main.beam(pos(k,23.6),pos(k,26.8),.048,0x485462);
    }
  }
  return sparks;
}

function halos(scene,sparks,uniforms) {
  const geo=new T.BufferGeometry().setFromPoints(sparks);
  const height={value:768};
  const lights=new T.Points(geo,new T.ShaderMaterial({
    transparent:true, depthWrite:false, blending:T.AdditiveBlending,
    uniforms:{...uniforms, height},
    vertexShader:`
      uniform float height;
      void main() {
        vec4 center=modelViewMatrix*vec4(position,1.);
        gl_Position=projectionMatrix*center;
        gl_PointSize=clamp(height*projectionMatrix[1][1]*2.4/max(.1,-center.z),6.,240.);
        gl_Position.z-=.0001;
      }`,
    fragmentShader:`
      uniform float house, energy;
      uniform vec3 wash;
      void main(){
        vec2 d=gl_PointCoord*2.-1.;
        float r=length(d);
        float spread=pow(max(0.,1.-r),3.)*.44+exp(-17.*r)*1.8;
        spread+=.39*exp(-length(d*vec2(3.,59.)));
        vec3 c=mix(vec3(.58,.78,1.),wash,energy*.37);
        gl_FragColor=vec4(c,spread*(.21+.78*house));
      }`
  }));
  const size=new T.Vector2();
  lights.onBeforeRender=renderer=>{height.value=renderer.getDrawingBufferSize(size).y};
  lights.renderOrder=5;
  scene.add(lights);
}

export function createBowl(scene) {
  let seed=2007;
  const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
  const main=new Batch(), people=new Batch(), truss=new Batch(), lamp=new Batch(), signs=new Batch();
  // Walkways and arena floor below the board line.
  main.strip(0,1,12.7,-.05,15.78,-.05,0x293445,128);
  main.ring(15.7,-.09,.3,0x59606a);
  tier(main,people,lamp,random,false);
  tier(main,people,lamp,random,true);
  suites(main,lamp,people,random);
  const sparks=overhead(truss,main,lamp,signs);
  const uniforms={
    house:{value:.78},phase:{value:0},energy:{value:.24},wash:{value:new T.Color(0xff6725)}
  };
  main.mesh(scene,lit(uniforms,'STRUCTURE'));
  people.mesh(scene,lit(uniforms,'FANS',stands(random)));
  truss.mesh(scene,lit(uniforms,'TRUSS'));
  lamp.mesh(scene,lit(uniforms,'LAMP'));
  signs.mesh(scene,lit(uniforms,'SIGN',signage()));
  halos(scene,sparks,uniforms);
  const ribbons=[[31.55,9.65,1.17],[35.1,14.36,1.10]].map(([w,y,height])=>({
    points:Array.from({length:256},(_,i)=>point(i/256,w,y)),height
  }));
  return {
    ribbons,
    update({time,motion=1,energy,house,wash}) {
      uniforms.phase.value=motion*time*.83;
      uniforms.energy.value=energy;
      uniforms.house.value=house;
      uniforms.wash.value.copy(wash);
    }
  };
}
