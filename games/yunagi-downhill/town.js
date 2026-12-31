// The town as it was built and lit in Blender: walls, street, glass and plants. Light is read from pictures, never worked out here.
import * as THREE from 'three';
import * as W from './world.js';
import { FIELD_V, FIELD_S, PROBE, SUN_E, U, v3 } from './light.js';
import { HAZE, NOISE } from './shaders.js';
export const frame = (sc, along, u) => { const h = W.heading(sc), y = W.roadY(sc) - W.slope(sc) * along, c = W.onRoad(sc, 0); return new THREE.Vector3(c.x + Math.cos(h) * u + Math.sin(h) * along, y, c.z + Math.sin(h) * u - Math.cos(h) * along); };
export const quayAt = (v, u, h = 0) => { const c = W.onRoad(767, 0), a = W.heading(767); return new THREE.Vector3(c.x + Math.cos(a) * u + Math.sin(a) * v, 2.6 + h, c.z + Math.sin(a) * u - Math.cos(a) * v); };
export const G = { ...U, uC: { value: null }, uN: { value: null }, uLM: { value: null }, uSH: { value: null }, uRoom: { value: null }, uLeaf: { value: null }, uS: { value: null }, uSM: { value: new THREE.Matrix4() }, uSP: { value: 1 / 2048 }, near: { value: new THREE.Vector4() }, go: { value: new THREE.Vector4(0, 0, -1, .3) }, time: { value: 0 } };
export const SUN1 = v3({ x: SUN_E.r / Math.PI, y: SUN_E.g / Math.PI, z: SUN_E.b / Math.PI }), L3 = v3(W.SUN);
// shadow of whatever moves, one small map around the rider; outside it only the baked shadows count
export const SHADOW = /* glsl */`uniform highp sampler2DShadow uS; uniform mat4 uSM; uniform float uSP;
 float moving(vec3 w){ vec4 p=uSM*vec4(w,1.); vec3 q=p.xyz; if(q.x<0.||q.x>1.||q.y<0.||q.y>1.||q.z>1.) return 1.; q.z-=.0012; float s=0.; s+=texture(uS,q+vec3(-.7,-.7,0.)*uSP)+texture(uS,q+vec3(.7,-.7,0.)*uSP)+texture(uS,q+vec3(-.7,.7,0.)*uSP)+texture(uS,q+vec3(.7,.7,0.)*uSP); vec2 e=abs(q.xy-.5); return mix(s*.25,1.,smoothstep(.42,.5,max(e.x,e.y))); }`;
export const PRE = `precision highp float; precision highp sampler2DArray; ${HAZE} vec3 hz(vec3 c,vec3 V,float D){ return applyHaze(c,D,dot(-V,${L3})); }`;
export const SPEC = /* glsl */`
 vec2 envAB(float r,float nv){ vec4 q=r*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04); float a=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y; return vec2(-1.04,1.04)*a+q.zw; }
 float ggx(vec3 n,vec3 V,vec3 L,float r,float f0){ vec3 H=normalize(L+V); float a=r*r,a2=a*a,nh=max(dot(n,H),0.),nl=max(dot(n,L),0.),nv=max(dot(n,V),.02),d=nh*nh*(a2-1.)+1.; float k=a*.5+.001; return a2/(3.1416*d*d)*(f0+(1.-f0)*pow(1.-max(dot(H,V),0.),5.))*.25/((nl*(1.-k)+k)*(nv*(1.-k)+k))*nl; }`;
const mat = (vertexShader, fragmentShader, extra = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: G, vertexShader, fragmentShader: fragmentShader.replace('void main(){', 'out vec4 O; void main(){'), ...extra });

function surfaces(HI) {
  return mat(/* glsl */`in vec4 pl,nf,lit; in vec2 tuv; in vec3 tint; out vec3 vW,vN,vT; out vec2 vU; out vec4 vL; flat out vec2 vK;
   void main(){ vec4 w=modelMatrix*vec4(pl.xyz,1.); vW=w.xyz; vN=nf.xyz; vU=tuv*32.; vT=tint*tint*1.6; vL=lit; vK=vec2(pl.w,nf.w); gl_Position=projectionMatrix*viewMatrix*w; }`,
  /* glsl */`${PRE} in vec3 vW,vN,vT; in vec2 vU; in vec4 vL; flat in vec2 vK; uniform sampler2DArray uC,uN; uniform sampler2D uLM,uSH; uniform vec4 near,go; ${FIELD_V} ${PROBE} ${SHADOW} ${SPEC} ${NOISE}
   void main(){
    vec3 N=normalize(vN),V=cameraPosition-vW,L=${L3}; float D=length(V); V/=D; vec2 ux=dFdx(vU),uy=dFdy(vU); vec3 px=dFdx(vW),py=dFdy(vW); bool at=vK.y>.995; bool gr=at&&N.y>.7;
    vec3 ind; float sun,wet=0.,ex=0.,gN=0.,pud=0.; vec2 a=vec2(0.),da=a,du=a;
    if(at){ a=vec2(vL.x*255.*256.+vL.y*255.,vL.z*255.*256.+vL.w*255.)/65535.; vec3 i=texture(uLM,a).rgb; ind=i*i; vec3 s=texture(uSH,a).rgb; sun=s.r; wet=s.g; ex=s.b; } else { ind=vL.rgb*vL.rgb; sun=vL.a; }
    // the road right under the rider streaks past, but the rider's own shadow must stay still, so the streak is made here
    if(gr){ gN=near.w*smoothstep(5.4,3.2,distance(vW.xz,near.xz)); if(gN>.01){ vec2 ax=dFdx(a),ay=dFdy(a); float E=dot(px,px),F=dot(px,py),H=dot(py,py),q=1./max(E*H-F*F,1e-14); vec2 k=vec2(dot(px,go.xyz),dot(py,go.xyz)); vec2 m=vec2(H*k.x-F*k.y,E*k.y-F*k.x)*q*go.w; du=m.x*ux+m.y*uy; da=m.x*ax+m.y*ay; } }
    float l=vK.x; vec4 c=texture(uC,vec3(vU,l)); vec3 t=texture(uN,vec3(vU,l)).rgb;
    if(gN>.01){ c=mix((textureGrad(uC,vec3(vU-du*.33,l),ux,du*.33)+textureGrad(uC,vec3(vU,l),ux,du*.33)+textureGrad(uC,vec3(vU+du*.33,l),ux,du*.33))/3.,c,1.-gN); t=textureGrad(uN,vec3(vU,l),ux,mix(uy,du*.5,gN)).rgb; vec3 s=(texture(uSH,a-da*.33).rgb+texture(uSH,a+da*.33).rgb)*.5; wet=mix(wet,s.g,gN); ex=mix(ex,s.b,gN); }
    vec3 alb=c.rgb*mix(vec3(1.),vT,c.a); float rough=t.b,f0=.04; float lum=dot(c.rgb,vec3(.333));
    vec3 A=cross(py,N),B=cross(N,px),T=A*ux.x+B*uy.x,Bt=A*ux.y+B*uy.y; float im=inversesqrt(max(max(dot(T,T),dot(Bt,Bt)),1e-20)); vec2 nm=(t.xy*2.-1.)*(1.-.5*gN); vec3 n=normalize(T*im*nm.x+Bt*im*nm.y+N);
    if(gr){
     vec2 q=vW.xz; float big=fb(q*.23),mid=${HI ? 'D<45.?mix(fb(q*1.7+9.),.5,smoothstep(30.,45.,D)):.5' : '.5'}; alb*=.66+.55*big+.22*mid; 
     if(l>9.5&&l<12.5){ float w=fwidth(ex)*.6+.02; float p=smoothstep(.5-w,.5+w,ex); p*=.30+.65*smoothstep(.30,.62,mid*.75+lum*.9); alb=mix(alb,vec3(.50,.49,.46)*(.7+.9*lum),p); rough=mix(rough,.6,p*.6); }
     float damp=smoothstep(.02,.45,wet);pud=smoothstep(.50,.82,wet+(lum-.2)*(l>10.5&&l<11.5?-.55:-.12)+(mid-.5)*.22)*(l>10.5&&l<11.5?.75:1.); alb*=mix(1.,.50,damp*.9); rough=mix(rough,.42,damp*.8); rough=mix(rough,.045,pud); n=normalize(mix(n,N,pud*.97)); f0=mix(.035,.022,pud);
    } else if(at){ float g=ex*(.75+.5*fb(vW.xz*3.+vW.y*2.)); alb*=mix(vec3(1.),vec3(.42,.38,.33),min(g*.8,.85)); alb*=.90+.2*fb(vec2(vW.x+vW.z,vW.y)*.6); }
    else { if(l>12.5&&l<13.5){ f0=.35; } }
    float gl=max(dot(N,L),0.),nl=max(dot(n,L),0.),vis=1.; if(sun>.004) vis=moving(vW); float sv=sun*vis;
    vec3 col=alb*(ind*(1.+.45*(n.y-N.y))+${SUN1}*sv*clamp(nl/max(gl,.07),0.,2.2));
    float nv=clamp(dot(n,V),.02,1.); vec2 ab=envAB(rough,nv); float sp=f0*ab.x+ab.y;
    if(gr&&rough<.5&&D<130.){ vec4 g=street(vW); vec3 R=reflect(-V,n); R.y=abs(R.y); vec3 r=probeBox(R,g,clamp(.2+rough*6.5,0.,6.)); float k=mix(clamp(dot(ind,vec3(2.2)),.2,1.),1.,smoothstep(.5,.1,rough)); r=mix(r,ind*1.25,smoothstep(.40,.5,rough)); col+=r*sp*k*mix(.5,1.,pud); }
    else col+=ind*1.25*sp;
    if(sv>.01) col+=${SUN1}*3.1416*min(ggx(n,V,L,max(rough,.09),f0),24.)*clamp(sv/max(gl,.06),0.,1.);
    if(!at) col+=alb*max(vK.y,0.)*4.2333;
    O=vec4(hz(col,V,D),1.-gN); }`);
}
// what a pane shows: a room behind it, cloth, and the street mirrored on top
const glassMat = () => mat(/* glsl */`in vec3 pl,nf; in vec2 tuv; in vec4 d; in float hh; in vec4 lit; out vec3 vW,vN; out vec2 vU; flat out vec4 vD; flat out float vH; out vec4 vL,vG; ${FIELD_V}
   void main(){ vec4 w=modelMatrix*vec4(pl,1.); vW=w.xyz; vN=nf; vU=tuv; vD=d; vH=hh; vL=lit; vG=street(w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }`,
  /* glsl */`${PRE} in vec3 vW,vN; in vec2 vU; flat in vec4 vD; flat in float vH; in vec4 vL,vG; uniform sampler2DArray uRoom; ${PROBE} ${NOISE}
   void main(){ vec3 N=normalize(vN),V=cameraPosition-vW,L=${L3}; float D=length(V); V/=D; vec3 X=vec3(N.z,0.,-N.x); vec3 d=vec3(dot(-V,X),-V.y,dot(-V,N)); d.z=min(d.z,-.02); bool shop=vD.x>.75; float sd=vD.z;
    vec3 S=shop?vec3(max(7.,vD.w+.3),3.1,5.5):vec3(4.,2.6,4.); vec3 p=vec3(vU.x+(S.x-vD.w)*(shop?.5:sd)-S.x*.5,vU.y+(shop?.42:.78),0.); p.y=min(p.y,S.y-.02);
    vec3 far=vec3(d.x>0.?S.x*.5:-S.x*.5,d.y>0.?S.y:0.,-S.z),t=(far-p)/(d+vec3(d.x==0.?1e-5:0.,d.y==0.?1e-5:0.,0.)); vec3 h=p+d*min(t.x,min(t.y,t.z))-vec3(0.,S.y*.5,-S.z*.42); h.x*=(shop?7.:4.)/S.x; vec3 q=normalize(h);
    vec3 r=textureLod(uRoom,vec3(atan(q.x,-q.z)*.15915494+.5,asin(clamp(q.y,-1.,1.))*.31830989+.5,vD.y),clamp(log2(D/7.),0.,4.)).rgb; r*=r*2.; vec3 ind=vL.rgb*vL.rgb; float on=vD.x>.25?1.:0.; r*=shop?1.05:on>.5?.62:0.02+.35*dot(ind,vec3(.33));
    if(!shop){ float k=fract(sd*7.13),w=.10+.20*fract(sd*13.7),x=vU.x/vD.w,y=vU.y/vH; vec3 cl=mix(vec3(.62,.57,.48),fract(sd*31.)>.6?vec3(.36,.20,.15):vec3(.50,.52,.50),fract(sd*5.3)); float f=.72+.28*sin((x+.02*sin(y*4.+sd*9.))*vD.w*46.+sd*30.); vec3 lt=ind*.42+vec3(.20,.125,.07)*on*.5; float e=k<.62?max(smoothstep(w+.012,w,x-.03*(1.-y)),smoothstep(1.-w-.012,1.-w,x+.03*(1.-y))):0.; if(k>.80){ e=smoothstep(.0,.006,y-(.35+.5*fract(sd*17.))); f=.95; } r=mix(r,cl*lt*f,e); if(k<.35) r=mix(r,vec3(.75,.74,.70)*(lt*.8)*(.85+.15*f),.32); }
    vec3 n=normalize(N+X*(fract(sd*91.)-.5)*.022+vec3(0.,(fract(sd*57.)-.5)*.022,0.)+X*.004*(vn(vU*2.3+sd*40.)-.5)); float nv=max(dot(n,V),0.),F=min(1.,(.04+.96*pow(1.-nv,5.))*1.75); vec3 R=reflect(-V,n); vec3 m=probeBox(R,vG,clamp(D/60.,0.,2.));
    vec3 col=r*(1.-F)*.88+m*F; float dst=smoothstep(.10,.0,min(min(vU.x,vD.w-vU.x),min(vU.y,vH-vU.y)))*.5+.25*fb(vU*3.+sd*20.); col+=ind*dst*.045; if(vL.a>.02){ vec3 H=normalize(L+V); col+=${SUN1}*vL.a*(min(60.,.6*pow(max(dot(n,H),0.),2600.)*40.)+.02*dst); }
    O=vec4(hz(col,V,D),1.); }`);
const LEAF = `vec4 q=texture(uLeaf,vec3(vU,0.)); float al=(q.a-.42)/max(fwidth(q.a),1e-3)+.5; if(al<.5) discard;`;
const plantMat = () => mat(/* glsl */`in vec3 pl,nf; in vec2 tuv; in vec3 tint; in vec4 lit; uniform float time; out vec3 vW,vN,vT; out vec2 vU; out vec4 vL; void main(){ vec4 w=modelMatrix*vec4(pl,1.); w.xz+=.012*sin(time*2.1+w.zx*3.+w.y*2.)*tuv.y; vW=w.xyz; vN=nf; vU=tuv; vT=tint*1.6; vL=lit; gl_Position=projectionMatrix*viewMatrix*w; }`,
  /* glsl */`${PRE} in vec3 vW,vN,vT; in vec2 vU; in vec4 vL; uniform sampler2DArray uLeaf; ${SHADOW}
   void main(){ ${LEAF} vec3 V=cameraPosition-vW; float D=length(V); V/=D; vec3 alb=q.rgb*vT; float s=vL.a>.02?vL.a*moving(vW):0.; O=vec4(hz(alb*(vL.rgb*vL.rgb*1.1+${SUN1}*s*.75),V,D),1.); }`, { side: THREE.DoubleSide });
export const crownMat = () => mat(/* glsl */`in vec2 tuv; in vec3 tint; uniform float time; out vec3 vW,vN,vT,vA; out vec2 vU; out float vS; ${FIELD_V} ${FIELD_S}
   void main(){ vec4 w=modelMatrix*instanceMatrix*vec4(position,1.); float h=max(0.,position.y-2.); w.xz+=.010*h*sin(time*1.3+w.zx*.35)+.018*sin(time*4.1+w.zx*2.7+position.y*3.)*step(.01,h); vN=normalize(mat3(instanceMatrix)*normal); vec4 g=street(w.xyz); vA=ambientAt(g,normalize(vN+vec3(0.,.6,0.)))*(1.+.16*clamp(g.z-3.,0.,4.)); vS=sunAt(g); vT=tint; vU=tuv; vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`,
  /* glsl */`${PRE} in vec3 vW,vN,vT,vA; in vec2 vU; in float vS; uniform sampler2DArray uLeaf;
   void main(){ ${LEAF} vec3 V=cameraPosition-vW; float D=length(V); V/=D; vec3 alb=q.rgb*vT; float f=dot(normalize(vN),${L3}); vec3 thru=vec3(.95,1.05,.42)*pow(max(dot(-V,${L3}),0.),2.)*.9; O=vec4(hz(alb*(vA*.92+${SUN1}*vS*(smoothstep(-.35,.9,f)*.8+thru*smoothstep(-.9,.3,f))),V,D),1.); }`, { side: THREE.DoubleSide });

const quadIndex = (n, big) => { const I = big ? new Uint32Array(n * 6) : new Uint16Array(n * 6); for (let i = 0; i < n; i++) { const a = i * 4; I[i * 6] = a; I[i * 6 + 1] = a + 1; I[i * 6 + 2] = a + 2; I[i * 6 + 3] = a; I[i * 6 + 4] = a + 2; I[i * 6 + 5] = a + 3; } return new THREE.BufferAttribute(I, 1); };
const zip = (list, a, b, T, pad = list.length) => { const o = new T((b - a) * pad), k = list.length; for (let c = 0; c < k; c++) { const s = list[c]; for (let i = a, j = c; i < b; i++, j += pad) o[j] = s[i]; } return o; };
const quads = (d, k, a, b, T, pad = k) => { const n = b - a, o = new T(n * 4 * pad); for (let i = 0; i < n; i++) for (let c = 0; c < 4; c++) for (let j = 0; j < k; j++) o[(i * 4 + c) * pad + j] = d[(a + i) * k + j]; return o; };
const BA = THREE.BufferAttribute;
export function buildTown(S, Gl, Pl, layout, scene, HI) {
  const list = [], m = surfaces(HI), add = (g, mt, c, kind) => { g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), Math.hypot(c.hi[0] - c.lo[0], c.hi[1] - c.lo[1], c.hi[2] - c.lo[2]) / 2 / c.k); const o = new THREE.Mesh(g, mt); o.position.set(...c.c); o.scale.setScalar(c.k); o.updateMatrixWorld(true); o.matrixAutoUpdate = false; o.userData = { ...c, kind, box: new THREE.Box3(new THREE.Vector3(...c.lo), new THREE.Vector3(...c.hi)) }; scene.add(o); list.push(o); return o; };
  for (const c of S.info.chunks) { const g = new THREE.BufferGeometry(), a = c.a * 4, b = a + c.n * 4, pl = zip([S.px, S.py, S.pz], a, b, Int16Array, 4), nf = zip([S.nx, S.ny, S.nz], a, b, Int8Array, 4), tint = new Uint8Array(c.n * 16); for (let i = 0; i < c.n; i++) for (let k = 0; k < 4; k++) { pl[(i * 4 + k) * 4 + 3] = S.la[c.a + i]; nf[(i * 4 + k) * 4 + 3] = S.fl[c.a + i]; const t = (i * 4 + k) * 4, q = c.a + i; tint[t] = S.tr[q]; tint[t + 1] = S.tg[q]; tint[t + 2] = S.tb[q]; }
    g.setAttribute('pl', new BA(pl, 4)); g.setAttribute('nf', new BA(nf, 4, true)); g.setAttribute('tuv', new BA(zip([S.u, S.v], a, b, Uint16Array), 2, true)); g.setAttribute('tint', new BA(tint, 4, true)); g.setAttribute('lit', new BA(zip([S.l0, S.l1, S.l2, S.l3], a, b, Uint8Array), 4, true)); g.setIndex(quadIndex(c.n, c.n * 4 > 65535)); add(g, m, c, 'wall'); }
  const gm = glassMat(); for (const c of Gl.info.chunks) { const g = new THREE.BufferGeometry(), a = c.a, b = a + c.n, d4 = new Float32Array(c.n * 16), h = new Float32Array(c.n * 4); for (let i = 0; i < c.n * 4; i++) { const q = (a + (i >> 2)) * 5; for (let k = 0; k < 4; k++) d4[i * 4 + k] = Gl.d[q + k]; h[i] = Gl.d[q + 4]; }
    g.setAttribute('pl', new BA(zip([Gl.px, Gl.py, Gl.pz], a * 4, b * 4, Int16Array, 4), 4)); g.setAttribute('nf', new BA(quads(Gl.n, 3, a, b, Int8Array, 4), 4, true)); g.setAttribute('tuv', new BA(Gl.uv.slice(a * 8, b * 8), 2)); g.setAttribute('d', new BA(d4, 4)); g.setAttribute('hh', new BA(h, 1)); g.setAttribute('lit', new BA(quads(Gl.l, 4, a, b, Uint8Array), 4, true)); g.setIndex(quadIndex(c.n)); add(g, gm, c, 'glass'); }
  const pm = plantMat(); for (const c of Pl.info.chunks) { const g = new THREE.BufferGeometry(), a = c.a, b = a + c.n; g.setAttribute('pl', new BA(zip([Pl.px, Pl.py, Pl.pz], a * 4, b * 4, Int16Array, 4), 4)); g.setAttribute('nf', new BA(quads(Pl.n, 3, a, b, Int8Array, 4), 4, true)); g.setAttribute('tuv', new BA(Pl.uv.slice(a * 8, b * 8), 2, true)); g.setAttribute('tint', new BA(quads(Pl.t, 3, a, b, Uint8Array, 4), 4, true)); g.setAttribute('lit', new BA(quads(Pl.l, 4, a, b, Uint8Array), 4, true)); g.setIndex(quadIndex(c.n)); add(g, pm, c, 'plant'); }
  // dark mortar behind the kerb stones, so that the joints don't show daylight
  { const P = [], I = [], KB = W.KERB, SD = W.SIDE, J = W.JUNCTIONS, strip = pts => { const o = P.length / 3; for (const [a, b, c] of pts) P.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z); for (let i = 0; i + 1 < pts.length; i++) for (const k of [0, 1]) { const q = o + i * 3 + k; I.push(q, q + 1, q + 3, q + 1, q + 4, q + 3); } };
    const cut = [-52, ...J.flatMap(j => [j - SD, j + SD]), 768]; for (const sd of [-1, 1]) { for (let i = 0; i < cut.length; i += 2) { const n = Math.ceil((cut[i + 1] - cut[i]) / 1.6), pts = []; for (let k = 0; k <= n; k++) { const s = cut[i] + (cut[i + 1] - cut[i]) * k / n; pts.push([[KB + .022, -.1], [KB + .022, .052], [KB + .18, .060]].map(([u, h]) => W.onRoad(s, sd * u, h).clone())); } strip(pts); }
      for (const j of J) for (const q of [-1, 1]) { const pts = []; for (let u = 5.4; u < 62; u += 2) pts.push([[SD + .024, -.1], [SD + .024, .050], [SD + .18, .060]].map(([a, h]) => { const p = frame(j, q * a, sd * u); p.y += h; return p; })); strip(pts); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new BA(new Float32Array(P), 3)); g.setIndex(I); const o = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: new THREE.Color(.012, .011, .010), side: THREE.DoubleSide })); o.frustumCulled = false; o.renderOrder = 1; scene.add(o); }
  const shops = layout.shops, near = HI ? 52 : 30, mid = HI ? 130 : 80, reach = HI ? 420 : 240;
  return { shops, cafes: layout.cafes.map(i => shops[i]), frame, quayAt, list, all(v) { for (const o of list) { o.visible = v; o.frustumCulled = !v; o.geometry.setDrawRange(0, Infinity); } },
    view(cam) { for (const o of list) { const c = o.userData, d = c.box.distanceToPoint(cam.position); o.visible = d < (c.kind === 'plant' ? 110 : reach); if (o.visible && c.kind !== 'glass') o.geometry.setDrawRange(0, (d < near ? c.n : d < mid || !c.mid ? c.far : c.mid) * 6); } } };
}
