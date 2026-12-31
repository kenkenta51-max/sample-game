// Cars: six bodies made in sources/.../cars.py. A light mesh carries the shape; pictures from the side, above, ahead and behind carry
// shut lines, lamps, trims and dirt. Paint, chrome, lamp housings and the cabin behind the glass are worked out per pixel.
import * as THREE from 'three';
import { FIELD_V, FIELD_S, PROBE } from './light.js';
import { G, PRE, SPEC, SHADOW, SUN1, L3 } from './town.js';
import { NOISE } from './shaders.js';
// L length, W width, H height, wh axles from the nose, wr wheel radius, belt height of the window line, cab front and back of the cabin
export const TYPES = [
  { n: 'hatch', L: 4.0, W: 1.76, H: 1.48, wh: [.78, 3.24], wr: .315, belt: .92, cab: [1.10, 3.72], roof: 1.44 },
  { n: 'sedan', L: 4.7, W: 1.82, H: 1.455, wh: [.86, 3.72], wr: .33, belt: .95, cab: [1.38, 3.80], roof: 1.41 },
  { n: 'small', L: 3.45, W: 1.60, H: 1.495, wh: [.62, 2.80], wr: .285, belt: .93, cab: [.95, 3.12], roof: 1.45 },
  { n: 'suv', L: 4.5, W: 1.86, H: 1.68, wh: [.86, 3.58], wr: .36, belt: 1.08, cab: [1.30, 4.20], roof: 1.63 },
  { n: 'van', L: 5.1, W: 1.96, H: 1.985, wh: [.9, 4.1], wr: .34, belt: 1.18, cab: [.92, 4.96], roof: 1.93 },
  { n: 'bus', L: 10.6, W: 2.5, H: 3.05, wh: [2.4, 8.1], wr: .48, belt: 1.12, cab: [.12, 10.4], roof: 2.90 },
];
export const PAINTS = [0xa4a7a9, 0x1d2126, 0x7c1f1e, 0x20364f, 0xc2bfb4, 0x4f5a4c, 0x8f9aa3, 0x2f5f6b, 0xb5863a, 0x5b6268].map(c => new THREE.Color(c));
const FLAKE = [1, .5, .35, .8, .1, .7, 1, .8, .55, .9], RIMS = [0, 1, 2, 0, 1, 1];   // how metallic each paint is; which wheel each type wears
const BA = THREE.BufferAttribute, f = x => x.toFixed(4);

export function buildCars(D, texs, scene, max) {
  const uniforms = { ...G, tC: { value: texs[0] }, tM: { value: texs[1] }, tD: { value: texs[2] } };
  const VS = wheel => `${wheel ? 'in vec4 ck; out vec4 vC;' : 'in vec2 tuv; in vec4 paint; flat out vec4 vP; flat out vec3 vE; flat out mat3 vR;'} out vec3 vW,vN,vA,vL; out vec2 vU; out vec4 vG; out float vS; ${FIELD_V} ${FIELD_S}
   void main(){ vec4 w=modelMatrix*instanceMatrix*vec4(position,1.); vW=w.xyz; mat3 m=mat3(instanceMatrix); vN=normalize(m*(normal/vec3(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2])))); vL=position; vec4 o=instanceMatrix*vec4(0.,.6,0.,1.); vG=street(o.xyz); vA=ambientAt(vec4(vG.xy,street(w.xyz).z,vG.w),vN); vG=street(w.xyz); vS=sunAt(vec4(vG.xyz,vG.w)); ${wheel ? 'vC=vec4(ck.rgb*ck.rgb,ck.a*ck.a); vU=vec2(0.);' : 'vU=tuv; vP=paint; vR=m; vE=transpose(m)*(cameraPosition-instanceMatrix[3].xyz);'} gl_Position=projectionMatrix*viewMatrix*w; }`;
  const COMMON = `${PRE} in vec3 vW,vN,vA,vL; in vec2 vU; in vec4 vG; in float vS; ${PROBE} ${SHADOW} ${SPEC} ${NOISE} out vec4 O;`;
  // what a ray meets inside: seats, dashboard, somebody at the wheel, or the way out through another window
  const CABIN = (T, i) => { const h = T.L / 2, z0 = T.cab[0] - h, z1 = T.cab[1] - h, w = T.W / 2 - (i > 3 ? .07 : .13), B = T.belt, bus = i === 5, van = i === 4, fs = bus ? -4.3 : z0 + (van ? .98 : 1.10), rs = z1 - (i === 1 ? .52 : i === 2 ? .34 : .46), H = T.H + .10, Wt = T.W + .10;
    return /* glsl */`
    float boxT(vec3 o,vec3 k,vec3 c,vec3 b,out vec3 n){ vec3 m=k*(o-c),q=abs(k)*b,a=-m-q,e=-m+q; float t=max(max(a.x,a.y),a.z),u=min(min(e.x,e.y),e.z); if(t>u||u<0.) return 1e3; n=-sign(k)*step(vec3(t-1e-4),a); return max(t,0.); }
    float ballT(vec3 o,vec3 d,vec3 c,vec3 r,out vec3 n){ vec3 p=(o-c)/r,q=d/r; float a=dot(q,q),b=dot(p,q),e=b*b-a*(dot(p,p)-1.); if(e<0.) return 1e3; float t=(-b-sqrt(e))/a; if(t<0.) return 1e3; n=normalize((p+q*t)/r); return t; }
    vec3 cabin(vec3 o,vec3 d,float lit,vec3 amb){
     vec3 k=1./(d+vec3(1e-5)),lo=vec3(${f(-w)},.42,${f(z0)}),hi=vec3(${f(w)},${f(T.roof)},${f(z1)}); vec3 e=max((lo-o)*k,(hi-o)*k); float t=min(e.x,min(e.y,e.z)); vec3 q=o+d*t,n=vec3(0.),m; vec3 c=vec3(.10,.098,.094); float open=0.; vec2 uv; 
     if(t==e.x) uv=vec2(.004+.992*(q.z/${f(T.L)}+.5),.664+.332*q.y/${f(H)}); else if(t==e.z) uv=d.z<0.?vec2(.25-q.x/${f(Wt)}*.488,.004+.452*q.y/${f(H)}):vec2(.75+q.x/${f(Wt)}*.488,.004+.452*q.y/${f(H)});
     if(t!=e.y){ open=smoothstep(.70,.85,textureLod(tM,vec3(uv,${i}.),1.).r); n=t==e.x?vec3(-sign(d.x),0.,0.):vec3(0.,0.,-sign(d.z)); } else { n=vec3(0.,-sign(d.y),0.); c=d.y>0.?vec3(${bus ? '.42,.42,.40' : '.30,.29,.27'}):vec3(.03); }
     float s,ph=0.;
     ${bus ? `float g=floor(o.z/.86),sg=sign(d.z); for(int j=1;j<9;j++){ float zz=(g+(sg>0.?float(j):1.-float(j)))*.86; float u=(zz-o.z)*k.z; if(u>t) break; if(u<0.||zz<-3.9) continue; vec3 p=o+d*u; float sd=abs(p.x)-.74; vec2 b=max(abs(vec2(abs(sd)-.215,p.y-1.18))-vec2(.17,.40),0.); if(length(b)<.05){ t=u; c=mix(vec3(.05,.07,.13),vec3(.16,.04,.04),step(.5,fract(p.y*7.+p.x*7.))*.5); n=vec3(0.,0.,-sg); open=0.; break; } float id=floor(p.x/.43)+zz*3.1; float hh=fract(sin(id*12.9898)*43758.5); vec2 hp=vec2(abs(sd)-.215,(p.y-1.74-.05*hh)*.80); if(hh>.52&&length(hp)<.105){ t=u; c=mix(vec3(.035,.022,.016),vec3(.20,.14,.10),step(.8,hh)); n=normalize(vec3(hp,-sg*.09)); open=0.; break; } }`
      : `s=boxT(o,k,vec3(0.,${f(B - .16)},${f(z0 + .32)}),vec3(${f(w)},.16,.30),m); if(s<t){ t=s; n=m; c=vec3(.028); open=0.; }
     for(int j=0;j<2;j++){ float x=j==0?-.37:.37; s=boxT(o,k,vec3(x,${f(B - .16)},${f(fs)}),vec3(.235,.33,.065),m); if(s<t){ t=s; n=m; vec3 p=o+d*t; c=vec3(.050,.049,.050)*(1.-.45*smoothstep(.012,.0,abs(abs(p.x-x)-.14))); open=0.; } s=boxT(o,k,vec3(x,${f(B + .235)},${f(fs + .015)}),vec3(.125,.070,.042),m); if(s<t){ t=s; n=m; c=vec3(.050); open=0.; } }
     ${van ? '' : `s=boxT(o,k,vec3(0.,${f(B - .19)},${f(rs)}),vec3(${f(w - .06)},.30,.07),m); if(s<t){ t=s; n=m; c=vec3(.050,.049,.050); open=0.; } for(int j=0;j<2;j++){ s=boxT(o,k,vec3(j==0?-.40:.40,${f(B + .145)},${f(rs + .01)}),vec3(.12,.055,.04),m); if(s<t){ t=s; n=m; c=vec3(.050); open=0.; } }`}
     if(lit>.5){ float a=fract(vP.r*91.7+vP.g*37.3); s=ballT(o,d,vec3(-.37,${f(B + .235)},${f(fs - .15)}),vec3(.080,.118,.098),m); if(s<t){ t=s; n=m; vec3 p=o+d*t; c=mix(vec3(.05,.033,.022),vec3(.50,.32,.23),smoothstep(.012,-.012,(p.y-${f(B + .27)})*.9+(p.z-(${f(fs - .17)})))); open=0.; } s=ballT(o,d,vec3(-.37,${f(B - .14)},${f(fs - .13)}),vec3(.235,.285,.135),m); if(s<t){ t=s; n=m; c=mix(vec3(.08,.10,.15),vec3(.26,.24,.21),step(.5,a)); open=0.; } s=ballT(o,d,vec3(-.37,${f(B - .06)},${f(fs - .52)}),vec3(.18,.17,.035),m); if(s<t&&length(((o+d*s).xy-vec2(-.37,${f(B - .06)}))/vec2(.18,.17))>.72){ t=s; n=m; c=vec3(.02); open=0.; } }`}
     vec3 p=o+d*t; float depth=smoothstep(.42,${f(B + .25)},p.y); vec3 l=amb*(.16+.75*depth)*(.72+.28*n.y+.15*abs(n.x)); ${bus ? 'l+=vec3(1.,.86,.66)*.34*(.6+.4*abs(n.y))*step(.5,lit);' : ''}
     vec3 col=c*l; if(open>.01){ vec3 r=vR*d; col=mix(col,probeBox(r,vG,1.2)*.62,open); } return col; }`; };
  const FSB = (T, i) => { const H = T.H + .10, Wt = T.W + .10; return `${COMMON} flat in vec4 vP; flat in vec3 vE; flat in mat3 vR; uniform sampler2DArray tC,tM,tD; ${CABIN(T, i)}
   void main(){ vec3 V=cameraPosition-vW,L=${L3}; float D=length(V); V/=D; vec3 n=normalize(vN),em=vec3(0.),alb,dl=normalize(vL-vE); float gl=0.,pt=0.,chr=0.,lens=0.,rough=.4,ao=1.,dirt=0.,low=vG.z,lampOn=mod(vP.a,4.),flake=floor(vP.a/4.)/16.;
    if(vU.x<-.5){ if(vU.x>-1.5){ alb=vP.rgb; pt=1.; } else if(vU.x>-2.5){ alb=vec3(.016); rough=.42; } else if(vU.x>-3.5){ alb=vec3(.005); rough=1.; ao=.4; } else { alb=vec3(.6); chr=1.; rough=.03; } }
    else { vec3 u=vec3(vU,${i}.); vec4 c=texture(tC,u),m=texture(tM,u),d=texture(tD,u); bool ends=vU.y<.46; float sx=sign(vL.x); vec3 e=(d.xyz*255.-127.5)/127.5; e*=step(vec3(.012),abs(e))*.72; if(!ends) e.x*=sx; n=normalize(n+vR*e); ao=d.a; dirt=m.a;
     gl=smoothstep(.62,.88,m.r); lens=smoothstep(.22,.42,m.r)*(1.-gl);
     if(lens>.3&&D<30.){       // the reflectors sit a hand's breadth behind the lens
      vec2 o=ends?vec2((vU.x<.5?-1.:1.)*dl.x/${f(Wt)}*.488,dl.y/${f(H)}*.452)/max(abs(dl.z),.35):vU.y>.66?vec2(dl.z/${f(T.L)}*.992,dl.y/${f(H)}*.332)/max(abs(dl.x),.35):vec2(0.);
      vec3 w=vec3(vU+o*.030,${i}.); vec4 c2=textureLod(tC,w,D*.10),m2=textureLod(tM,w,D*.06); float in_=smoothstep(.2,.42,m2.r)*step(m2.r,.7); c.rgb=mix(c.rgb,mix(vec3(.02),c2.rgb,in_)*(.55+.45*in_),lens); m.b=mix(m.b,m2.b*in_,lens); }
     alb=c.rgb*mix(vec3(1.),vP.rgb,c.a); pt=c.a*(1.-gl); rough=m.g; chr=(1.-c.a)*(1.-gl)*(1.-lens)*smoothstep(.30,.22,rough)*smoothstep(.22,.4,c.g);
     float b=m.b; ${i === 5 ? 'if(b>.15&&b<.38&&c.r>.4&&c.b<.3) em=vec3(1.,.42,.06)*2.2; else' : ''} if(c.r-c.b<.16) em=vec3(1.,.92,.78)*(lampOn>.5?5.:.0)*smoothstep(.12,.45,b); else if(c.r>c.g*2.4) em=vec3(1.,.040,.018)*(lampOn>1.5?2.4:lampOn>.5?.8:.0)*smoothstep(.25,.85,b); em*=lens+${i === 5 ? '1.' : '0.'}*(1.-lens); }
    // road film, thicker low down and behind the wheels, and what the rain left standing
    float nz=fb(vL.zy*4.+vL.x*3.); if(vU.x<-.5) dirt=smoothstep(.7,.1,low)*.5; dirt*=.75+.5*nz; alb=mix(alb,vec3(.090,.078,.064),min(dirt*.62,.75)*(1.-gl*.6)); float cl=1.-min(dirt*1.1,.85); chr*=cl;
    float gao=ao*(smoothstep(-.05,.55,low)*.70+.30),nl=max(dot(n,L),0.),nv=clamp(dot(n,V),.02,1.),sv=vS>.01&&nl>0.?vS*moving(vW+n*.03):0.; vec3 R=reflect(-V,n); float F=.04+.96*pow(1.-nv,5.),down=smoothstep(-.42,.10,R.y),so=mix(1.,smoothstep(.0,.55,gao+R.y*.25),.85);
    vec3 dif=vA*gao+${SUN1}*sv*nl,col;
    if(gl>.5){ vec3 r=probeBox(R,vG,.2); r=mix(vA*.30,r,down); vec3 in_=cabin(vL+dl*.01,dl,lampOn,vA+${SUN1}*vS*.25); col=in_*(1.-F)*${i > 3 ? '.86' : '.80'}+r*min(1.,F*1.55)*so; col=mix(col,vec3(.10,.09,.075)*dif,min(dirt*.35,.3)); if(sv>0.) col+=${SUN1}*3.1416*sv*min(ggx(n,V,L,.09,.05),26.); }
    else {
     float k=flake*pt*cl; col=alb*dif*(1.-.62*k)*(1.-F*pt);
     if(k>.02){ vec3 r=probeBox(R,vG,4.2); r=mix(vA*.5,r,down); col+=alb*r*k*.80*so; if(sv>0.) col+=alb*${SUN1}*3.1416*sv*k*min(ggx(n,V,L,.42,.9),5.); }
     float co=max(pt*cl,lens); if(co>.02){ vec3 r=probeBox(R,vG,.5+dirt*5.); r=mix(vA*.32,r,down); col+=r*F*co*so; if(sv>0.) col+=${SUN1}*3.1416*sv*co*min(ggx(n,V,L,.10,.04),26.); }
     if(chr>.02){ vec3 r=probeBox(R,vG,.6+rough*6.); r=mix(vA*.35,r,down); col=mix(col,(alb+.10)*r*so+alb*${SUN1}*3.1416*sv*min(ggx(n,V,L,.16,.8),12.),chr); }
     if(co+chr<.5){ col+=vA*gao*envAB(rough,nv).x*.04*(1.-co-chr); if(sv>0.) col+=${SUN1}*3.1416*sv*min(ggx(n,V,L,max(rough,.2),.04),6.)*(1.-co); } }
    O=vec4(hz(col+em,V,D),1.); }`; };
  const FSW = `${COMMON} in vec4 vC; void main(){ vec3 n=normalize(vN),V=cameraPosition-vW,L=${L3}; float D=length(V); V/=D; vec3 alb=vC.rgb; float rough=vC.a,m=smoothstep(.5,.4,rough)*step(.05,alb.g),low=vG.z,r2=length(vL.yz),dust=(.35+.4*fb(vL.yz*4.))*smoothstep(.2,.7,r2+.25); alb=mix(alb,vec3(.085,.075,.062),dust*(m>.5?.40:.34)*(1.-smoothstep(.0,.02,.0)));
    float in_=smoothstep(-.05,.10,vL.x),ao=(smoothstep(-.10,.45,low)*.6+.4)*mix(.25,1.,in_),nl=max(dot(n,L),0.),nv=clamp(dot(n,V),.02,1.),sv=vS>.01&&nl>0.?vS*moving(vW+n*.03):0.; vec3 dif=vA*ao+${SUN1}*sv*nl,col=alb*dif*(1.-.6*m); vec3 R=reflect(-V,n);
    if(m>.02){ vec3 r=mix(vA*.35,probeBox(R,vG,1.+rough*7.),smoothstep(-.42,.10,R.y)); col+=alb*r*m*.95*ao*(1.-dust*.5); } else col+=vA*ao*envAB(rough,nv).x*.04; if(sv>0.) col+=${SUN1}*3.1416*sv*min(ggx(n,V,L,max(rough,.18),mix(.04,.5,m)),8.)*(1.-dust*.5);
    O=vec4(hz(col,V,D),1.); }`;
  const mat = (v, fr) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, vertexShader: v, fragmentShader: fr });
  const scaled = (a, k) => { const o = new Float32Array(a.length); for (let i = 0; i < a.length; i++) o[i] = a[i] / k; return o; };
  const kinds = TYPES.map((T, i) => {
    const g = new THREE.BufferGeometry(), [a, b] = D.info.tris[i]; g.setAttribute('position', new BA(scaled(D['P' + i], 4000), 3)); g.setAttribute('normal', new BA(D['N' + i], 3, true)); g.setAttribute('tuv', new BA(scaled(D['U' + i], 8000), 2)); g.setIndex(new BA(D['I' + i], 1)); const m = mat(VS(false), FSB(T, i));
    const mk = (start, count) => { const q = new THREE.BufferGeometry(); for (const n in g.attributes) q.setAttribute(n, g.attributes[n]); q.setIndex(g.index); q.setDrawRange(start, count); const p = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); p.setUsage(THREE.DynamicDrawUsage); q.setAttribute('paint', p); const o = new THREE.InstancedMesh(q, m, max); o.instanceMatrix.setUsage(THREE.DynamicDrawUsage); o.frustumCulled = false; o.count = 0; o.castShadow = start === 0; if (o.castShadow) { o.onBeforeShadow = () => q.setDrawRange(a * 3, b * 3); o.onAfterShadow = () => q.setDrawRange(start, count); } scene.add(o); return { o, p }; };
    return { T, lod: [mk(0, a * 3), mk(a * 3, b * 3)], tris: [a, b] };
  });
  const wm = mat(VS(true), FSW); wm.side = THREE.DoubleSide;
  const wheel = ['0', '1', '2', 'F'].map(k => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new BA(scaled(D['WP' + k], 16000), 3)); g.setAttribute('normal', new BA(D['WN' + k], 3, true)); g.setAttribute('ck', new BA(D['WK' + k], 4, true)); g.setIndex(new BA(D['WI' + k], 1)); const o = new THREE.InstancedMesh(g, wm, max * 4); o.instanceMatrix.setUsage(THREE.DynamicDrawUsage); o.frustumCulled = false; o.count = 0; o.castShadow = k !== 'F'; scene.add(o); return o; });
  const o = new THREE.Object3D(), w = new THREE.Object3D(), mx = new THREE.Matrix4(); o.rotation.order = w.rotation.order = 'YXZ';
  return { kinds, reset() { for (const k of kinds) for (const l of k.lod) l.o.count = 0; for (const h of wheel) h.count = 0; },
    put(type, pos, yaw, pitch, col, lamp, dist, steer = 0, far = 0) { const K = kinds[type], T = K.T, l = K.lod[far], i = l.o.count; if (i >= max) return; l.o.count++; o.position.copy(pos); o.rotation.set(pitch, yaw, 0); o.updateMatrix(); l.o.setMatrixAt(i, o.matrix); l.p.setXYZW(i, col.r, col.g, col.b, lamp + 4 * Math.round((FLAKE[PAINTS.indexOf(col)] ?? .5) * 16)); const h = wheel[far ? 3 : RIMS[type]], in_ = type === 5 ? .20 : .155;
      for (let k = 0; k < 2; k++) for (let s = -1; s < 2; s += 2) { if (h.count >= max * 4) return; w.position.set(s * (T.W / 2 - in_), T.wr, T.wh[k] - T.L / 2); w.rotation.set((s < 0 ? 1 : -1) * dist / T.wr, (s < 0 ? Math.PI : 0) + (k ? 0 : steer), 0); w.scale.set(1, T.wr, T.wr); w.updateMatrix(); h.setMatrixAt(h.count++, mx.multiplyMatrices(o.matrix, w.matrix)); } },
    flush() { for (const k of kinds) for (const l of k.lod) if (l.o.count) { l.o.instanceMatrix.needsUpdate = l.p.needsUpdate = true; } for (const h of wheel) h.instanceMatrix.needsUpdate = true; } };
}
