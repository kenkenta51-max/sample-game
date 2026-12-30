import * as THREE from 'three';
import { SUN, JUNCTIONS } from './world.js';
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
   vec3 c=pow(textureLod(m,uv,0.).rgb,vec3(2.2))*4.; c*=1.7; float mu=dot(v,${v3(SUN)});
   c+=vec3(1.,.82,.55)*(900.*smoothstep(.99994,.999975,mu)+1.6*exp((mu-1.)*2600.)+.12*exp((mu-1.)*140.));
   c=mix(c,hazeCol(mu),exp(-max(v.y,0.)*26.)*.72); gl_FragColor=vec4(c,1.); }` });

export const seaMat = (ocean, env) => new THREE.ShaderMaterial({ uniforms: { n: { value: ocean }, t: { value: 0 }, sky: { value: env }, r: { value: 0 } },
  vertexShader: `varying vec3 w; void main(){ vec4 p=modelMatrix*vec4(position,1.); w=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }`,
  fragmentShader: `uniform sampler2D n,sky; uniform float t,r; varying vec3 w; ${HAZE} ${NOISE}
  vec3 skyAt(vec3 v){ float az=atan(v.z,v.x)+r, el=asin(clamp(v.y,.01,1.)); vec3 c=pow(textureLod(sky,vec2(fract(az/6.2831853+.5),1.-(.5-el/3.14159265)*(2048./1080.)),4.5).rgb,vec3(2.2))*4.; return min(c*1.5,vec3(2.2)); }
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
   c+=${v3({ x: 3.7, y: 2.96, z: 1.85 })}*min(G*spark*.55,3.2);
   gl_FragColor=vec4(applyHaze(c,D,dot(-V,L)),1.); }` });

// ---- full-screen passes ----------------------------------------------------------------
const FSV = `varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }`, pass = (uniforms, fragmentShader, defines = {}) => new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms, vertexShader: FSV, fragmentShader, defines });
// light that spills in the lens: a quarter-size copy of what is brighter than paper, softened
export const spillMat = pass({ c: { value: null }, px: { value: new THREE.Vector2() } }, `uniform sampler2D c; uniform vec2 px; varying vec2 v; vec3 g(vec2 o){ vec3 x=min(texture2D(c,v+o*px).rgb,vec3(18.)); float l=max(x.r,max(x.g,x.b)); return x*smoothstep(.9,2.6,l); } void main(){ gl_FragColor=vec4((g(vec2(-1.,-1.))+g(vec2(1.,-1.))+g(vec2(-1.,1.))+g(vec2(1.,1.)))*.25,1.); }`);
export const softMat = pass({ c: { value: null }, d: { value: new THREE.Vector2() } }, `uniform sampler2D c; uniform vec2 d; varying vec2 v; void main(){ vec3 a=texture2D(c,v).rgb*.20; a+=(texture2D(c,v+d*1.4).rgb+texture2D(c,v-d*1.4).rgb)*.17; a+=(texture2D(c,v+d*3.4).rgb+texture2D(c,v-d*3.4).rgb)*.12; a+=(texture2D(c,v+d*6.2).rgb+texture2D(c,v-d*6.2).rgb)*.075; a+=(texture2D(c,v+d*10.).rgb+texture2D(c,v-d*10.).rgb)*.035; gl_FragColor=vec4(a,1.); }`);
// shutter blur, spill, exposure, film-like response (AgX), a little falloff and grain: all in one go
export const finalMat = pass({ c: { value: null }, d: { value: null }, b: { value: null }, inv: { value: new THREE.Matrix4() }, prev: { value: new THREE.Matrix4() }, res: { value: new THREE.Vector2() }, amt: { value: 1 }, taps: { value: 8 }, t: { value: 0 }, sun: { value: new THREE.Vector3() }, exposure: { value: 1 } },
  `uniform sampler2D c,d,b; uniform mat4 inv,prev; uniform vec2 res; uniform float amt,t,exposure; uniform int taps; uniform vec3 sun; varying vec2 v;
  float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
  vec3 agx(vec3 x){ x=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104)*x; x=clamp((log2(max(x,1e-10))+12.47393)/(4.026069+12.47393),0.,1.); vec3 y=x*x,z=y*y; x=15.5*z*y-40.14*z*x+31.96*z-6.868*y*x+.4298*y+.1191*x-.00232;
   float l=dot(x,vec3(.2126,.7152,.0722)); x=max(vec3(0.),x); x=pow(x,vec3(1.22)); l=pow(max(l,0.),1.22); x=l+1.16*(x-l);
   return mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116)*x; }
  void main(){ vec4 o=texture2D(c,v); vec3 x=min(o.rgb,vec3(24.));
   if(amt>0.&&o.a>.02){ float z=texture2D(d,v).x; vec4 w=inv*vec4(vec3(v,z)*2.-1.,1.); w/=w.w; vec4 p=prev*w; vec2 vel=(v-(p.xy/p.w*.5+.5))*amt; float L=length(vel*vec2(res.x/res.y,1.)); vel*=min(1.,.14/max(L,1e-5));
    if(L*res.y>1.2){ float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); vec4 a=vec4(0.); float n=float(taps); for(int i=0;i<12;i++){ if(i>=taps) break; vec4 s=texture2D(c,clamp(v+vel*((float(i)+j)/n-.5),vec2(.001),vec2(.999))); float k=smoothstep(.02,.9,s.a); a+=vec4(min(s.rgb,vec3(24.))*k,k); } if(a.a>.01) x=mix(x,a.rgb/a.a,o.a); } }
   x+=texture2D(b,v).rgb*.085; vec2 q=v-.5; float r2=dot(q,q); vec2 ds=(v-sun.xy)*vec2(res.x/res.y,1.); x+=sun.z*(vec3(1.,.72,.42)*.030*exp(-length(ds)*2.6));
   x*=exposure*(1.-.55*r2*(1.+.6*r2)); x=clamp(agx(x),0.,1.); x+=(h(gl_FragCoord.xy+fract(t)*91.7)-.5)*.022; gl_FragColor=vec4(x,1.); }`);
