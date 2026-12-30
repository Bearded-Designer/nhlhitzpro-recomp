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
  const cloths = ['#4a515d','#283144','#c9d6e7','#203754','#fff4ea','#3a3131','#171f33','#d54807',
    '#304c62','#f47026','#edf3ff','#52485f','#24262a','#f0631f','#53515c','#2e3b44','#222c3b'];
  const hair = ['#19151a','#43302c','#271d21','#996038','#dac6a2','#594644'];
  const skin = ['#e1ac8c','#edad8d','#9f6851','#dda07d','#f7bf9e','#805242','#cd8f74'];
  const pick = list => list[Math.floor(random()*list.length)];
  // Seated and cheering poses share the same uniform and face. Leave headroom
  // above both poses so the arms can change without moving the rest of the seat.
  return atlasTexture(2048,2048,c=>{
    for(let s=0;s<64;s++) {
      c.save();
      const x0=(s%8)*128, y0=Math.floor(s/8)*256;
      c.translate(x0, y0+64);
      c.scale(1,.75);
      let jersey, hand;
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
        jersey=shirt; hand=head;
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
      c.drawImage(c.canvas,x0,y0,128,256,x0+1024,y0,128,256);
      if(jersey){
        c.save(); c.translate(x0+1024,y0);
        for(const side of [-1,1]) {
          if(s%3 && side!==(s%2 ? 1 : -1)) continue;
          const ax=64+side*(40+s%10), ay=47+7*((s+side)%4);
          c.strokeStyle=jersey; c.lineWidth=20; c.lineCap='round';
          c.beginPath(); c.moveTo(64+side*36,139);
          c.lineTo(64+side*50,91); c.lineTo(ax,ay+9); c.stroke();
          rect(ax-10,ay+20,20,6,1,'#efe3c9');
          ellipse(ax,ay,10,10,hand);
        }
        c.restore();
      }
    }
  });
}

function signage() {
  return atlasTexture(2048,768,c=>{
    c.textAlign='center';
    c.shadowColor='#ed2632'; c.shadowBlur=19;
    c.font='900 170px Georgia, serif'; c.fillStyle='#ff1d35';
    c.fillText('HONDA',680,178,805);
    c.shadowColor='#ffffff'; c.shadowBlur=7;
    c.font="700 156px 'Barlow', sans-serif"; c.fillStyle='#fff9eb';
    c.fillText('Center',1380,178,540);
    c.shadowBlur=0;
    // Original type and trim, grouped as in ANA_01_Bowl and ANA_04_Rafters.
    for(let i=0;i<4;i++) {
      c.save(); c.translate(512*i+256,256);
      const text=i===0?'#29212b':'#e7deca', trim=i===0?'#755660':'#635643';
      c.fillStyle=trim; c.fillRect(-203,3,406,505);
      c.fillStyle=i===0?'#d9cebd':'#201f23'; c.fillRect(-194,10,388,490);
      c.strokeStyle=trim;c.lineWidth=4;c.strokeRect(-179,24,358,462);
      c.fillStyle=text; c.font="800 52px 'Barlow Condensed', sans-serif";
      c.fillText(['KARIYA','SELANNE','NIEDERMAYER','CHAMPIONS'][i],0,106,322);
      c.font="900 302px 'Barlow Condensed', sans-serif";
      c.fillText(['9','8','27','2007'][i],0,375,314);
      c.font="800 35px 'Barlow Condensed', sans-serif"; c.fillText('ANAHEIM',0,448);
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
      uniform float reaction, goalTime;
      #endif
      varying vec3 tint;
      varying vec2 st;
      void main(){
        vec3 pt=position;
        st=uv;
        #ifdef FANS
          vec2 view=cameraPosition.xz-seat.xy;
          vec2 edge=vec2(view.y,-view.x)/max(.01,length(view));
          pt.xz=seat.xy+edge*seat.z;
          // ANA-01 at 06:04 vs 06:36. Different seats take different times
          // to stand. These delays are for the demo, not broadcast timings.
          float top=step(.5,fract(uv.y*8.));
          float selection=fract(sin(dot(seat.xy,vec2(6.71,4.11)))*1478.);
          float delay=.08+.78*fract(selection*12.13);
          float lift=smoothstep(delay,delay+.42,goalTime)*reaction*step(selection,.72);
          if(uv.y>.875 && uv.x<.75) lift=0.;
          float arm=step(selection,.36)*step(.53,lift);
          float sway=.052*sin(phase*6.+selection*50.);
          pt.y+=top*(.40+lift*(.37+sway));
          if(position.y<9.6) pt.y=min(pt.y,9.26);
          st.x=(uv.x+arm)*.5;
        #endif
        vec4 mvPosition=modelViewMatrix*vec4(pt,1.);
        gl_Position=projectionMatrix*mvPosition;
        #include <fog_vertex>
        float a=atan(position.z*.71,position.x+.0001);
        float y=position.y;
        float sec=.5+.5*cos(9.*a+.28*y+phase);
        float pool=pow(sec,6.)*(.63+.37*cos(.38*y-.2*phase));
        float near=1.-smoothstep(1.,9.,y);
        float upper=smoothstep(10.,19.,y);
        float led=exp(-.38*abs(y-9.6))+exp(-.33*abs(y-14.4));
        vec3 cold=vec3(.81,.9,1.);
        #ifdef TRUSS
          // Keep the depth of the roof visible through the coloured light.
          float topShade=1.-.68*smoothstep(28.,34.,y);
          float accent=energy*energy*(.16+pool);
          tint=topShade*(color*(vec3(.75,.98,.94)*(.12+.54*house)+wash*accent*2.4)
                   +wash*accent*.093);
        #elif defined(LAMP)
          tint=color*(.13+.91*house+wash*energy*.39);
        #elif defined(SIGN)
          tint=color*(.73+.65*house);
          if(st.y>.666 && position.y<28.2 && abs(position.z)>60.) tint*=2.1;
        #else
          // Small white spotlights against a dim upper bowl, with most of
          // the warm spill in the lower seats (ANA_04_Rafters, ANA_06_Crowd).
          float beam=pow(.5+.5*cos(12.*a-.19*y-.7*phase),16.);
          beam*=pow(.5+.5*cos(.5*y+5.*a+.56*phase),3.);
          float falloff=1.-smoothstep(24.,31.,y);
          vec3 spot=vec3(.72,.84,1.)*(1.-min(1.,energy))+wash*energy*1.75;
          tint=color*(cold*(.015+house*(.25+.49*near-.21*upper))+
            spot*pool*(.09+.61*energy)+wash*energy*(.03+.32*led+.59*near))+
            wash*energy*(.019*pool+.005*led);
          tint+=vec3(.79,.94,1.)*beam*(.18+energy*1.16)*(color+.08);
          tint*=falloff*.94+.06;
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
          vec2 uv=st;
          #ifdef SIGN
            // The two printed faces of a banner both read from left to right.
            if(!gl_FrontFacing)uv.x=(floor(st.x*4.)+.5)*.5-st.x;
          #endif
          vec4 pixel=texture2D(atlas,uv);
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
        [left+.002,bot+.001,left+.123,bot+.124]);
    }
  }
  for (const [w,y,h] of [[31.55,9.65,.84],[35.1,14.36,.78]]) {
    for(const sign of [-1,1]) {
      lamp.ring(w-.02,y+sign*(h/2+.045),.035,0x768eac);
    }
  }
}

function overhead(truss,main,lamp,signs) {
  // ANA_01_Bowl, ANA_04_Rafters. A light rear parapet sits below a
  // recessed, nearly black gallery. The roof deck is higher again.
  lamp.ring(48.4,24.66,3.43,0x958a86);
  main.ring(48.6,28.02,8.8,0x0d1822);
  main.quad(V(-50,36,-67),V(50,36,-67),V(50,36,67),V(-50,36,67),0x1c2734);
  for(let x=-46;x<=46;x+=2) main.beam(V(x,35.8,-65),V(x,35.8,65),.27,0x364453);
  const teal=0x367775, back=0x173c40, silver=0x9cabae;
  // The principal box trusses run from end to end along the central catwalk.
  for(const x of [-32,-16,-5,5,16,32]) {
    const span=Math.abs(x)>20?52:60;
    truss.beam(V(x,30.6,-span),V(x,30.6,span),.32,teal);
    truss.beam(V(x,35.4,-span),V(x,35.4,span),.34,back);
    truss.beam(V(x+.24,30.37,-span),V(x+.24,30.37,span),.07,silver);
    for(let z=-span;z<span;z+=8) {
      truss.beam(V(x,30.6,z),V(x,35.4,z+4),.19,teal);
      truss.beam(V(x,35.4,z+4),V(x,30.6,z+8),.19,back);
      truss.beam(V(x,30.6,z+4),V(x,35.4,z+4),.12,silver);
    }
  }
  for(let z=-56;z<=56;z+=8) {
    const half=2*Math.ceil((6+Math.sqrt(44*44-Math.max(0,Math.abs(z)-Z)**2))/2);
    truss.beam(V(-half,35.14,z),V(half,35.14,z),.28,back);
    truss.beam(V(-half,31.66,z),V(half,31.66,z),.25,teal);
    for(let x=-half;x<half;x+=4) {
      const h=(x+half)%8===0;
      truss.beam(V(x,h?31.66:35.14,z),V(Math.min(half,x+4),h?35.14:31.66,z),.2,back);
    }
    for(const side of [-1,1]) {
      truss.beam(V(-5*side,30.6,z),V(5*side,30.6,z+8),.106,silver);
      truss.beam(V(5*side,30.6,z),V(half*side,30.6,z+4),.218,teal);
      truss.beam(V(5*side,30.6,z),V(half*side,30.6,z-4),.13,teal);
      truss.beam(V(2.5*side,30.9,z),V(2.5*side,30.9,z+8),.097,back);
    }
  }
  truss.ring(48,28.03,.29,teal);
  truss.ring(48,31.47,.36,teal);
  for(let i=0;i<60;i++) {
    const a=i/60, b=(i+1)/60;
    truss.beam(point(a,48,25.48),point(a,48,35.8),.19,back);
    truss.beam(point(a,48,31.6),point(b,48,35.77),.23,back);
    lamp.strip(a-.0005,a+.0005,47.9,27.55,47.9,27.69,0xffdbb0);
    if(i%2===0) main.strip(a+.001,b-.001,48.04,28.56,48.04,30.45,0x294153);
  }

  const sparks=[];
  for(const [w,y,n] of [[16,26.52,36],[27.1,29.11,40]]) {
    truss.ring(w,y,.21,0x335b60);
    truss.ring(w,y+.83,.1,0x467d84);
    for(let i=0;i<n;i++) {
      const u=(i+.5)/n;
      truss.beam(point(u,w,y),point(u,w,31.66),.068,0x738683);
      // Leave the end-zone banner sightline clear.
      if (Math.abs(point(u,w,y).x)<8.1) continue;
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
    const x=11.4*side, z=12.45*end;
    const corner=(h,w,r)=>V(x+w*.8+r*side*.6,h,z-w*side*end*.6+r*end*.8);
    for(const k of [-1,1]) main.beam(corner(30.66,k*.5,0),corner(24.77,k*.73,0),.064,0x5a6471);
    for(let i=0;i<12;i++) {
      const h=24.77-i*.47, r=-.008*i*i;
      const p=k=>corner(h,k*.84,r+.45);
      const q=k=>corner(h-.427,k*.84,r+.45);
      const a=k=>corner(h,k*.84,r-.51);
      const b=k=>corner(h-.427,k*.84,r-.51);
      main.quad(p(-1),p(1),q(1),q(-1),0x12161b);
      main.beam(p(-1),p(1),.031,0x76808a);
      main.quad(a(-1),a(1),b(1),b(-1),0x252b30);
      main.quad(q(-1),q(1),b(1),b(-1),0x212733);
      for(const k of [-1,1]) main.quad(a(k),p(k),q(k),b(k),0x41495a);
    }
  }
  for(const side of [-1,1]) {
    const c=(x,y,z)=>V(-x*side,y,z*side);
    // The wall sign sits below the retired numbers and beyond the speakers.
    main.quad(c(-12,24.9,61.4),c(12,24.9,61.4),c(12,28.2,61.4),c(-12,28.2,61.4),0x101620);
    signs.quad(c(-11.95,25,61.36),c(11.95,25,61.36),c(11.95,28.1,61.36),c(-11.95,28.1,61.36),0xffffff,[.095,2/3,.907,1]);
    for(const x of [-10,10]) main.beam(c(x,28,61.43),c(x,31.68,61.43),.16,0x465160);
    const championship=side===1;
    for(let i=0;i<3;i++) {
      // Three rectangular banners, left to right 9, 8, 27. Use the opposite
      // end for a single championship banner.
      if(championship && i!==1) continue;
      const j=championship?3:i;
      const pos=(k,y)=>c((i-1)*3.55+k*2.08,y,championship?44.7:29.35);
      signs.quad(pos(-1,25.72),pos(1,25.72),pos(1,30.11),pos(-1,30.11),0xffffff,
        [j/4,0,(j+1)/4,2/3]);
      for(const k of [-.65,.65]) main.beam(pos(k,30.1),pos(k,31.69),.048,0x485462);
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
    reaction:{value:0},goalTime:{value:0},
    house:{value:.78},phase:{value:0},energy:{value:.24},wash:{value:new T.Color(0xff6725)}
  };
  main.mesh(scene,lit(uniforms,'STRUCTURE'));
  people.mesh(scene,lit(uniforms,'FANS',stands(random)));
  truss.mesh(scene,lit(uniforms,'TRUSS'));
  lamp.mesh(scene,lit(uniforms,'LAMP'));
  signs.mesh(scene,lit(uniforms,'SIGN',signage()));
  halos(scene,sparks,uniforms);
  const ribbons=[[31.55,9.65,.84],[35.1,14.36,.78]].map(([w,y,height])=>({
    points:Array.from({length:256},(_,i)=>point(i/256,w,y)),height
  }));
  return {
    ribbons,
    update({time,motion=1,energy,house,wash,key,elapsed=0,spot=1}) {
      // Use the tail of the presentation cue to settle the section. The
      // lamp intensity slider should not decide whether fans celebrate.
      uniforms.reaction.value=key==='home' ? (motion && elapsed>1.2 ? spot : 1) : 0;
      uniforms.goalTime.value=motion?elapsed:2;
      uniforms.phase.value=motion*time*.83;
      uniforms.energy.value=energy;
      uniforms.house.value=house;
      uniforms.wash.value.copy(wash);
    }
  };
}
