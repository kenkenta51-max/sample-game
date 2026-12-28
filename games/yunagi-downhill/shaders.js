import * as THREE from 'three';
import { SUN } from './world.js';
const f = x => x.toFixed(5), v3 = v => `vec3(${f(v.x)},${f(v.y)},${f(v.z)})`;
export const SUN_COL = new THREE.Color(4.15, 3.55, 2.30);

// Aerial haze, shared by everything: cool away from the sun, gold towards it.
export const HAZE = /* glsl */`
vec3 hazeCol(float mu){ mu=max(mu,0.); return vec3(.235,.295,.365)+vec3(.36,.27,.15)*pow(mu,5.)+vec3(.40,.29,.15)*pow(mu,40.); }
vec3 applyHaze(vec3 c, float d, float mu){ float a=1.-exp(-d*.00030-pow(d*.00016,2.)); return mix(c,hazeCol(mu),a); }`;
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG\n varying vec3 vFogP;\n${HAZE}\n#endif`;
THREE.ShaderChunk.fog_pars_vertex = `#ifdef USE_FOG\n varying vec3 vFogP;\n#endif`;
THREE.ShaderChunk.fog_vertex = `#ifdef USE_FOG\n vFogP = mvPosition.xyz;\n#endif`;
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG\n { float fd=length(vFogP); gl_FragColor.rgb=applyHaze(gl_FragColor.rgb,fd,dot(vFogP/fd,(viewMatrix*vec4(${v3(SUN)},0.)).xyz)); }\n#endif`;

export const NOISE = /* glsl */`
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float vn(vec2 p){ vec2 i=floor(p),g=fract(p); g=g*g*(3.-2.*g); return mix(mix(h21(i),h21(i+vec2(1,0)),g.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),g.x),g.y); }
float fb(vec2 p){ return .5*vn(p)+.25*vn(p*2.03+7.)+.125*vn(p*4.1+3.)+.0625*vn(p*8.3+1.); }`;

// Light leaking through thin things (cloth, grass): lit from behind, seen from the front.
export function translucent(sh, amount, tint = 'vec3(1.)') {
  sh.fragmentShader = sh.fragmentShader.replace('#include <lights_physical_pars_fragment>', THREE.ShaderChunk.lights_physical_pars_fragment.replace(
    /(void RE_Direct_Physical\([^)]*\)\s*\{)/, `$1\n reflectedLight.directDiffuse += saturate(-dot(geometryNormal,directLight.direction)*.8+.2)*directLight.color*BRDF_Lambert(material.diffuseColor)*${tint}*${f(amount)};\n`));
}
// The rider travels with the camera, so motion blur must leave these pixels alone: alpha carries the mask.
export const keepSharp = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', '#include <dithering_fragment>\n gl_FragColor.a=0.;'); };

export const skyMat = (tex, rot) => new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { m: { value: tex }, r: { value: rot } },
  vertexShader: `varying vec3 d; void main(){ d=position; vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.); gl_Position=p.xyww; }`,
  fragmentShader: `uniform sampler2D m; uniform float r; varying vec3 d; ${HAZE}
  void main(){ vec3 v=normalize(d); float az=atan(v.z,v.x)+r, el=asin(clamp(v.y,-.03,1.)); vec2 uv=vec2(fract(az/6.2831853+.5),1.-(.5-el/3.14159265)*(2048./1080.));
   vec3 c=pow(textureLod(m,uv,0.).rgb,vec3(2.2))*4.; c*=.80; c=mix(c,1.15*c/(1.+.42*max(c.r,max(c.g,c.b))),.8); float mu=dot(v,${v3(SUN)});
   c+=vec3(1.,.82,.55)*(900.*smoothstep(.99994,.999975,mu)+1.6*exp((mu-1.)*2600.)+.12*exp((mu-1.)*140.));
   c=mix(c,hazeCol(mu),exp(-max(v.y,0.)*26.)*.72); gl_FragColor=vec4(c,1.); }` });

export const seaMat = (ocean, env) => new THREE.ShaderMaterial({ uniforms: { n: { value: ocean }, t: { value: 0 }, sky: { value: env }, r: { value: 0 } },
  vertexShader: `varying vec3 w; void main(){ vec4 p=modelMatrix*vec4(position,1.); w=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }`,
  fragmentShader: `uniform sampler2D n,sky; uniform float t,r; varying vec3 w; ${HAZE} ${NOISE}
  vec3 skyAt(vec3 v){ float az=atan(v.z,v.x)+r, el=asin(clamp(v.y,.01,1.)); vec3 c=pow(textureLod(sky,vec2(fract(az/6.2831853+.5),1.-(.5-el/3.14159265)*(2048./1080.)),4.5).rgb,vec3(2.2))*4.; return min(c,vec3(1.6)); }
  void main(){ vec3 V=cameraPosition-w; float D=length(V); V/=D; vec2 p=w.xz;
   vec2 s=(texture2D(n,p/173.+t*vec2(.006,.003)).rg-.5)*.16+(texture2D(n,(p.yx+p)*.7/61.+t*vec2(-.013,.011)).rg-.5)*.30+(texture2D(n,p/23.+t*vec2(.03,-.022)).rg-.5)*.46+(texture2D(n,(p.yx-p)*.7/8.7+t*vec2(.05,.06)).rg-.5)*.50;
   float gust=fb(p/420.+t*.01), far=smoothstep(120.,2600.,D); s*=mix(.55,1.15,gust)*mix(1.,.45,far);
   vec3 N=normalize(vec3(-s.x,1.,-s.y)); float nv=max(dot(N,V),.02); vec3 R=reflect(-V,N); R.y=abs(R.y)+.02*far;
   float F=.02+.98*pow(1.-nv,5.); F*=mix(.80,.55,far);
   vec3 deep=mix(vec3(.010,.040,.055),vec3(.016,.066,.074),gust); vec3 c=mix(deep*1.35,skyAt(normalize(R)),F);
   // sun glitter: slope variance grows with the area a pixel covers
   vec3 L=${v3(SUN)},H=normalize(L+V); float a2=mix(.0035,.026,smoothstep(20.,900.,D)); float nh=max(dot(N,H),1e-3),tn=(1.-nh*nh)/(nh*nh);
   float Ds=exp(-tn/a2)/(3.1416*a2*nh*nh*nh*nh); float G=Ds*(.02+.98*pow(1.-max(dot(H,V),0.),5.))/(4.*max(nv,.09));
   float spark=mix(1.,.35+1.9*pow(texture2D(n,p.yx/31.+t*vec2(.04,.05)).b,2.),.8);
   c+=${v3({ x: 4.15, y: 3.4, z: 2.1 })}*min(G*spark*.55,3.2);
   gl_FragColor=vec4(applyHaze(c,D,dot(-V,L)),1.); }` });

// ---- road surface: photo asphalt, then age, wear, cracks and paint in metres -------
// Near the rider the surface is smeared along the direction of travel inside the shader instead of in the
// post blur, so the rider's own shadow, which moves with the camera, stays crisp on a streaking road.
export const smear = { near: { value: new THREE.Vector4() }, len: { value: .3 } };
export function roadShader(sh, T) {
  Object.assign(sh.uniforms, { rNear: smear.near, rLen: smear.len, tC: { value: T.cracks }, tD: { value: T.dry } });
  sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n attribute vec2 su; varying vec2 vSU; varying vec3 vRW;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vSU=su; vRW=(modelMatrix*vec4(position,1.)).xyz;');
  sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', '#include <dithering_fragment>\n gl_FragColor.a=1.-gNear;').replace('#include <common>', `#include <common>\n varying vec2 vSU; uniform sampler2D tC,tD; uniform vec4 rNear; uniform float rLen; varying vec3 vRW; float gRough,gNear; ${NOISE}
 vec4 sm(sampler2D t,vec2 uv,vec2 sc,vec2 dir){ vec2 dx=dFdx(uv),dy=dFdy(uv); vec2 L=dir*rLen*sc; vec4 far=textureGrad(t,uv,dx,dy); if(gNear<.01) return far; vec2 X=vec2(dir.y,dir.x)*sc*max(rLen/15.,length(dx/sc)); vec4 a=.34*textureGrad(t,uv,X,L)+.33*textureGrad(t,uv+L*.5,X,L)+.33*textureGrad(t,uv-L*.5,X,L); return mix(far,a,gNear); }`)
    .replace('#include <map_fragment>', /* glsl */`
    vec2 q=vSU.yx; float s=vSU.x,u=vSU.y; gNear=rNear.w*smoothstep(5.2,3.4,distance(vRW.xz,rNear.xz));
    vec3 a=sm(map,q/2.6,vec2(1./2.6),vec2(0.,1.)).rgb, b=sm(map,q.yx/7.3+.37,vec2(1./7.3),vec2(1.,0.)).rgb; float ag=dot(a,vec3(.333)),bg=dot(b,vec3(.333));
    vec3 col=vec3(.205,.198,.190)*pow(ag/.24,1.5)*mix(.75,1.2,smoothstep(.12,.4,bg));
    float big=fb(vec2(s*.05,u*.35)), pat=fb(vec2(s*.35,u*1.1)+20.); col*=.72+.55*big; col*=.86+.3*pat;
    float lane=abs(abs(u)-1.85); float wear=exp(-pow((lane-.78)/.30,2.)); col*=1.+.13*wear; float oil=exp(-pow(lane/.32,2.))*(.4+.6*big); col*=1.-.30*oil;
    // tar-sealed cracks and a few patches
    float cr=sm(tC,vec2(u,s)/vec2(4.1,5.2)+vec2(.2,0.),1./vec2(4.1,5.2),vec2(0.,1.)).r; float cz=smoothstep(.40,.62,fb(vec2(s*.06+4.,u*.2))); float crack=(1.-smoothstep(.055,.13,cr))*cz; col*=1.-.72*crack;
    float seam=smoothstep(.018,.006,abs(u-.02+.04*sin(s*.4)+.03*vn(vec2(s*2.,1.)))); col*=1.-.55*seam;
    float ps=floor(s/17.); float pr=h21(vec2(ps,3.)); vec2 pc=vec2((ps+.5)*17.,(pr-.5)*4.2),pd=abs(vec2(s,u)-pc)-vec2(1.6+2.*pr,.8); float pb=max(pd.x,pd.y)+.03*vn(vec2(s,u)*6.); float patchM=smoothstep(.02,-.02,pb)*step(.45,h21(vec2(ps,9.)))*(1.-gNear); col=mix(col,vec3(.062,.063,.066)*(ag/.24),patchM*.5);
    col*=1.-.45*smoothstep(.035,.0,abs(pb))*step(.45,h21(vec2(ps,9.)))*(1.-gNear);
    // paint: double yellow, white edges, both scuffed down to the stone
    float w1=.052; float ye=max(smoothstep(w1+.006,w1-.006,abs(u-.125)),smoothstep(w1+.006,w1-.006,abs(u+.125))); float wh=smoothstep(w1+.006,w1-.006,abs(abs(u)-3.42));
    float chip=smoothstep(.30,.62,ag*1.35+.42*fb(vec2(s,u)*vec2(1.2,5.))+.10*vn(vec2(s,u)*40.)); ye*=mix(.45,1.,chip); wh*=mix(.35,.95,chip);
    col=mix(col,vec3(.56,.33,.045)*(.75+.5*ag),ye*.92); col=mix(col,vec3(.50,.49,.46)*(.75+.5*ag),wh*.85);
    // grit blown in from the verge
    float dust=smoothstep(3.05,4.1,abs(u)+.55*fb(vec2(s*.8,u*2.))-.25); vec3 dc=texture2D(tD,q/1.7).rgb; col=mix(col,dc*vec3(.62,.55,.46),dust*.8);
    gRough=mix(.74,.86,ag)-.10*oil-.06*wear+.12*patchM*0.-.16*ye-.12*wh+.25*dust-.12*crack; diffuseColor.rgb=col;`)
    .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=clamp(gRough,.3,1.);')
    .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n material.specularColor*=.55;')
    .replace('#include <normal_fragment_maps>', `vec3 mapN=sm(normalMap,vSU.yx/2.6,vec2(1./2.6),vec2(0.,1.)).xyz*2.-1.; mapN.xy*=.9*(1.-.6*smoothstep(12.,60.,length(vViewPosition))); normal=normalize(tbn*mapN);`);
}
// ---- verge and hillside -------------------------------------------------------------
export function groundShader(sh, T) {
  Object.assign(sh.uniforms, { tN2: { value: T.dryN }, tR: { value: T.cliff } });
  sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n attribute vec2 su; varying vec2 vSU; varying vec3 vW,vWN;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vSU=su; vW=(modelMatrix*vec4(position,1.)).xyz; vWN=normal;');
  sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec2 vSU; varying vec3 vW,vWN; uniform sampler2D tN2,tR; ${NOISE}`)
    .replace('#include <map_fragment>', /* glsl */`
    vec3 g1=texture2D(map,vW.xz/1.9).rgb, g2=texture2D(map,vW.zx/6.7+.3).rgb; float m=fb(vW.xz*.11), m2=fb(vW.xz*.9);
    vec3 dry=g1*mix(.55,1.15,g2.r)*mix(vec3(.62,.50,.30),vec3(.50,.47,.25),smoothstep(.35,.6,m)); vec3 dirt=g1*vec3(.42,.34,.27);
    float st=smoothstep(.80,.52,normalize(vWN).y+.12*(m2-.45)); vec3 rock=mix(vec3(.22,.17,.135),vec3(.38,.30,.235),fb(vec2(vW.x+vW.z,vW.y*2.6)*.7))*(.6+.8*fb(vW.xy*3.));
    float edge=smoothstep(5.3,4.1,abs(vSU.y)+.9*(m2-.5)); vec3 col=mix(dry,dirt,max(edge,.35*smoothstep(.5,.62,m2))); col=mix(col,rock,st); diffuseColor.rgb=col;`)
    .replace('#include <normal_fragment_maps>', `{ vec3 k=texture2D(tN2,vW.xz/1.9).xyz*2.-1.; vec3 wn=normalize(vWN); wn=normalize(wn+vec3(k.x,0.,-k.y)*.7); normal=normalize((viewMatrix*vec4(wn,0.)).xyz); }`);
}

// ---- full-screen passes ----------------------------------------------------------------
const FSV = `varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }`;
export const blurMat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { c: { value: null }, d: { value: null }, inv: { value: new THREE.Matrix4() }, prev: { value: new THREE.Matrix4() }, res: { value: new THREE.Vector2() }, amt: { value: 1 } }, vertexShader: FSV,
  fragmentShader: `uniform sampler2D c,d; uniform mat4 inv,prev; uniform vec2 res; uniform float amt; varying vec2 v;
  void main(){ vec4 o=texture2D(c,v); float z=texture2D(d,v).x; vec4 w=inv*vec4(vec3(v,z)*2.-1.,1.); w/=w.w; vec4 p=prev*w; vec2 vel=(v-(p.xy/p.w*.5+.5))*amt; float L=length(vel*vec2(res.x/res.y,1.)); vel*=min(1.,.16/max(L,1e-5));
   float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); vec4 a=vec4(0.); float n=0.;
   const int N=18; for(int i=0;i<N;i++){ float t=(float(i)+j)/float(N)-.5; vec4 s=texture2D(c,clamp(v+vel*t,vec2(.001),vec2(.999))); float k=smoothstep(.02,.9,s.a); s.rgb=min(s.rgb,vec3(24.)); a+=vec4(s.rgb*k,k); }
   vec3 bg=a.a>.01?a.rgb/a.a:o.rgb; gl_FragColor=vec4(mix(min(o.rgb,vec3(24.)),bg,o.a),1.); }` });
export const finalMat = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { c: { value: null }, res: { value: new THREE.Vector2() }, t: { value: 0 }, fade: { value: 0 }, sun: { value: new THREE.Vector3() }, exposure: { value: 1 } }, vertexShader: FSV,
  fragmentShader: `uniform sampler2D c; uniform vec2 res; uniform float t,fade,exposure; uniform vec3 sun; varying vec2 v;
  float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
  vec3 fit(vec3 x){ x=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777)*x; vec3 a=x*(x+.0245786)-.000090537,b=x*(.983729*x+.4329510)+.238081; x=a/b; return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*x,0.,1.); }
  void main(){ vec2 q=v-.5; float r2=dot(q,q); vec2 ca=q*r2*.0045; vec3 x=vec3(texture2D(c,v-ca).r,texture2D(c,v).g,texture2D(c,v+ca).b);
   // veiling glare when the lens looks near the sun
   float asp=res.x/res.y; vec2 ds=(v-sun.xy)*vec2(asp,1.); float g=sun.z; x+=g*(vec3(1.,.72,.40)*.034*exp(-length(ds)*2.8)+vec3(.9,.75,.55)*.004);
   x*=1.06*exposure*(1.-.62*r2*(1.+.6*r2)); x=fit(x);
   float l=dot(x,vec3(.2126,.7152,.0722)); x=mix(vec3(l),x,.90); x*=mix(vec3(.93,.99,1.06),vec3(1.05,1.0,.93),smoothstep(.02,.65,l)); x=pow(max(x,0.),vec3(1./2.2)); x=mix(x,x*x*(3.-2.*x),.22);
   x+=(h(gl_FragCoord.xy+fract(t)*91.7)-.5)*.030*(1.-.6*l); gl_FragColor=vec4(x*(1.-fade),1.); }` });
