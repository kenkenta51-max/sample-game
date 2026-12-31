// Light worked out beforehand in Cycles and only looked up here: a lattice along the street for things that move,
// panoramas for reflections, and the patch that makes three's materials use them.
import * as THREE from 'three';
import { SUN, onRoad } from './world.js';
export const SUN_E = new THREE.Color(3.7, 2.96, 1.85);          // the same sun as in the bake
const f = x => x.toFixed(5); export const v3 = v => `vec3(${f(v.x)},${f(v.y)},${f(v.z)})`;
const TY = { int8: Int8Array, uint8: Uint8Array, int16: Int16Array, uint16: Uint16Array, float16: Uint16Array, int32: Int32Array, uint32: Uint32Array, float32: Float32Array };
export async function pack(name) {
  const [j, b] = await Promise.all([fetch(`assets/${name}.json`).then(r => r.json()), fetch(`assets/${name}.bin`).then(r => new Response(r.body.pipeThrough(new DecompressionStream('deflate'))).arrayBuffer())]), raw = new Uint8Array(b), out = { info: j.info, meta: j.a };
  for (const k in j.a) { const { o, n, t, d } = j.a[k], T = TY[t], w = T.BYTES_PER_ELEMENT, a = new T(n), u = new Uint8Array(a.buffer); if (w === 1) u.set(raw.subarray(o, o + n)); else for (let c = 0; c < w; c++) { const q = o + c * n; for (let i = 0; i < n; i++) u[i * w + c] = raw[q + i]; } if (d) for (let i = d; i < n; i++) a[i] += a[i - d]; out[k] = a; }
  return out;
}
// the same, with the helpers the rider and the passers-by expect
export async function bag(name) { const p = await pack(name); return { info: p.info, has: k => k in p, get: k => p[k], pos: k => { const a = p[k], { lo, sc } = p.meta[k], f = new Float32Array(a.length); for (let i = 0; i < a.length; i++) f[i] = lo[i % 3] + a[i] / 65535 * sc[i % 3]; return f; } }; }
const pic = async src => { const r = await fetch('assets/' + src); return createImageBitmap(await r.blob()); };
let cv, cx;
const pixels = (im, w, h) => { if (!cv) { cv = document.createElement('canvas'); cx = cv.getContext('2d', { willReadFrequently: true }); } cv.width = w; cv.height = h; cx.setTransform(1, 0, 0, -1, 0, h); cx.imageSmoothingQuality = 'high'; cx.drawImage(im, 0, 0, w, h); return cx.getImageData(0, 0, w, h).data; };
// several pictures as one layered texture; `alpha` names a second picture whose red goes into alpha
export async function layers(list, w, h, { srgb = false, aniso = 1, wrap = true, alpha = {} } = {}) {
  const d = new Uint8Array(w * h * 4 * list.length), ims = await Promise.all(list.map(n => n ? pic(n) : null)), al = await Promise.all(list.map(n => alpha[n] ? pic(alpha[n]) : null));
  ims.forEach((im, i) => { if (!im) return; const o = i * w * h * 4; d.set(pixels(im, w, h), o); im.close(); if (al[i]) { const q = pixels(al[i], w, h); for (let k = 0; k < w * h; k++) d[o + k * 4 + 3] = q[k * 4]; } });
  const t = new THREE.DataArrayTexture(d, w, h, list.length); t.format = THREE.RGBAFormat; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.wrapT = wrap ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true; t.onUpdate = () => { t.image.data = null; t.onUpdate = null; }; return t;
}
// panoramas cut from one sheet, four across
export async function sheet(name, w, h, n, W2 = w, H2 = h) { const im = await pic(name), d = new Uint8Array(W2 * H2 * 4 * n), c = document.createElement('canvas'), g = c.getContext('2d', { willReadFrequently: true }); c.width = W2; c.height = H2; g.setTransform(1, 0, 0, -1, 0, H2); for (let i = 0; i < n; i++) { g.drawImage(im, (i % 4) * w, (i >> 2) * h, w, h, 0, 0, W2, H2); d.set(g.getImageData(0, 0, W2, H2).data, i * W2 * H2 * 4); } im.close(); const t = new THREE.DataArrayTexture(d, W2, H2, n); t.format = THREE.RGBAFormat; t.wrapS = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t; }
export async function flat(name, { srgb = false, mip = true, aniso = 1, rep = true, max = 0 } = {}) {
  let im = await pic(name); if (max && im.width > max) { const q = await createImageBitmap(im, { resizeWidth: max, resizeHeight: Math.round(im.height * max / im.width), resizeQuality: 'high' }); im.close(); im = q; }
  const flip = await createImageBitmap(im, { imageOrientation: 'flipY' }); im.close(); const t = new THREE.Texture(flip); t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = rep ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.generateMipmaps = mip; t.minFilter = mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.anisotropy = aniso; t.needsUpdate = true; return t;
}
export const PROBES = { n: 32, s0: -20, step: 25 };
export const U = { fMap: { value: null }, fCube: { value: null }, fSun: { value: null }, fProbe: { value: null }, fOrg: { value: new THREE.Vector4() }, fDim: { value: new THREE.Vector4() } };
export function setField(F, probe) {
  const I = F.info, tex = (d, w, h, n, fmt) => { const t = n ? new THREE.DataArrayTexture(d, w, h, n) : new THREE.DataTexture(d, w, h); t.format = fmt; t.needsUpdate = true; return t; };
  const m = tex(F.map, I.nx, I.nz, 0, THREE.RGBAFormat); m.type = THREE.FloatType; m.minFilter = m.magFilter = THREE.NearestFilter; U.fMap.value = m; const n = F.cube.length / 3, c = new Uint8Array(n * 4); for (let i = 0; i < n; i++) { c[i * 4] = F.cube[i * 3]; c[i * 4 + 1] = F.cube[i * 3 + 1]; c[i * 4 + 2] = F.cube[i * 3 + 2]; }
  const q = tex(c, I.ns, 5, 18, THREE.RGBAFormat); q.minFilter = q.magFilter = THREE.LinearFilter; U.fCube.value = q; const s = tex(F.sun, I.sunw, I.sunh, 5, THREE.RedFormat); s.minFilter = s.magFilter = THREE.LinearFilter; s.unpackAlignment = 1; U.fSun.value = s; U.fProbe.value = probe; U.fOrg.value.set(I.lo[0], I.lo[1], I.step, 0); U.fDim.value.set(I.ns, I.sunw, I.sunh, 0);
}
// g = (metres down the street, metres to the right, height above the road), w = heading
export const FIELD_V = /* glsl */`
 uniform sampler2D fMap; uniform highp sampler2DArray fCube; uniform vec4 fOrg,fDim;
 vec4 street(vec3 w){ vec2 p=(w.xz-fOrg.xy)/fOrg.z; vec2 m=vec2(textureSize(fMap,0))-2.; p=clamp(p,vec2(0.),m); ivec2 i=ivec2(p); vec2 q=p-vec2(i); vec4 a=mix(mix(texelFetch(fMap,i,0),texelFetch(fMap,i+ivec2(1,0),0),q.x),mix(texelFetch(fMap,i+ivec2(0,1),0),texelFetch(fMap,i+ivec2(1,1),0),q.x),q.y); return vec4(a.x,a.y,w.y-a.z,a.w); }
 vec3 cubeL(vec2 uv,float l,vec3 n){ vec3 k=n*n; vec3 a=textureLod(fCube,vec3(uv,l*6.+(n.x>0.?0.:1.)),0.).rgb,b=textureLod(fCube,vec3(uv,l*6.+(n.y>0.?2.:3.)),0.).rgb,c=textureLod(fCube,vec3(uv,l*6.+(n.z>0.?4.:5.)),0.).rgb; return a*a*k.x+b*b*k.y+c*c*k.z; }
 vec3 ambientAt(vec4 g,vec3 n){ float c=cos(g.w),s=sin(g.w); vec3 q=normalize(vec3(n.x*c+n.z*s,n.y,n.x*s-n.z*c)); vec2 uv=vec2(((g.x+60.)/4.+.5)/fDim.x,(clamp(g.y,-7.6,7.6)/3.8+2.5)/5.); float h=g.z<1.4?clamp((g.z-.35)/1.05,0.,1.):1.+clamp((g.z-1.4)/2.2,0.,1.); float l=min(floor(h),1.); return mix(cubeL(uv,l,q),cubeL(uv,l+1.,q),h-l); }`;
export const FIELD_S = /* glsl */`
 uniform highp sampler2DArray fSun;
 float sunAt(vec4 g){ vec2 uv=vec2(((g.x+60.)*2.+.5)/fDim.y,((clamp(g.y,-8.2,8.2)+8.25)*2.+.5)/fDim.z); float h=g.z<.9?clamp((g.z-.15)/.75,0.,1.):g.z<1.7?1.+(g.z-.9)/.8:g.z<3.2?2.+(g.z-1.7)/1.5:3.+clamp((g.z-3.2)/2.,0.,1.); float l=min(floor(h),3.); return mix(textureLod(fSun,vec3(uv,l),0.).r,textureLod(fSun,vec3(uv,l+1.),0.).r,h-l); }`;
export const PROBE = /* glsl */`
 uniform highp sampler2DArray fProbe;
 vec3 probeL(vec3 r,float i,float lod){ vec3 c=textureLod(fProbe,vec3(atan(r.z,r.x)*.15915494+.5,asin(clamp(r.y,-1.,1.))*.31830989+.5,i),lod).rgb; return c*c*3.; }
 vec3 probe(vec3 r,float s,float lod){ float x=clamp((s-(${f(PROBES.s0)}))/${f(PROBES.step)},0.,${f(PROBES.n - 1)}),i=floor(x),k=x-i; vec3 a=probeL(r,i,lod); return k<.02?a:mix(a,probeL(r,min(i+1.,${f(PROBES.n - 1)}),lod),k); }
 // seen from where the surface is, not from where the panorama was taken: slide the ray to the house fronts
 vec3 probeBox(vec3 r,vec4 g,float lod){ float c=cos(g.w),sn=sin(g.w); vec3 F=vec3(sn,0.,-c),X=vec3(c,0.,sn); vec3 q=vec3(dot(r,X),r.y,dot(r,F)); float t=((q.x>0.?8.6:-8.6)-clamp(g.y,-8.3,8.3))/(abs(q.x)<1e-3?1e-3:q.x); float hh=g.z+q.y*t; float w=(1.-smoothstep(9.,17.,hh))*step(0.,t); t=min(t,60.);
  float x=clamp((g.x-(${f(PROBES.s0)}))/${f(PROBES.step)},0.,${f(PROBES.n - 1)}),i=floor(x),k=x-i; vec3 a=vec3(0.); for(int j=0;j<2;j++){ float ii=min(i+float(j),${f(PROBES.n - 1)}); float wt=j==0?1.-k:k; if(wt<.02) continue; vec3 h=vec3(g.y+q.x*t,g.z+q.y*t-1.7,g.x+q.z*t-(${f(PROBES.s0)}+ii*${f(PROBES.step)})); vec3 d=normalize(mix(q,normalize(h),w)); a+=wt*probeL(X*d.x+vec3(0.,d.y,0.)+F*d.z,ii,lod); } return a; }`;
export const lodOf = 'clamp(.3+roughQ*7.,0.,7.)';
// Make a standard/physical material take its light from the lattice. `open` things (headlands) stand in full sun.
export function setup(m, ext, open = false) {
  const id = Math.random().toString(36); m.customProgramCacheKey = () => id;
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, U); ext && ext(sh);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\n varying vec4 vG; varying vec3 vAmb; varying vec3 vWN; ${open ? '' : FIELD_V}`).replace('#include <fog_vertex>', `#include <fog_vertex>\n { vec4 gw=vec4(transformed,1.);
 #ifdef USE_INSTANCING
  gw=instanceMatrix*gw;
 #endif
  gw=modelMatrix*gw; vWN=inverseTransformDirection(transformedNormal,viewMatrix); ${open ? 'vG=vec4(0.); vAmb=mix(vec3(.10,.095,.09),vec3(.20,.225,.26),vWN.y*.5+.5);' : 'vG=street(gw.xyz); vAmb=ambientAt(vG,vWN);'} }`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec4 vG; varying vec3 vAmb,vWN; ${open ? '' : `uniform vec4 fDim; ${FIELD_S} ${PROBE}`}`)
      .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', `getDirectionalLightInfo( directionalLight, directLight ); directLight.color*=${open ? '1.' : 'sunAt(vG)'};`))
      .replace('#include <lights_fragment_maps>', `{ vec3 wn=inverseTransformDirection(normal,viewMatrix); float up=clamp(1.+.55*(wn.y-normalize(vWN).y),.5,1.5); iblIrradiance+=vAmb*PI*up; ${open ? '' : `vec3 rv=inverseTransformDirection(reflect(-geometryViewDir,normal),viewMatrix); float roughQ=material.roughness; float occ=clamp(dot(vAmb,vec3(4.)),.15,1.); radiance+=${m.userData.shiny ? `probe(rv,vG.x,${lodOf})*(roughQ>.5?occ:1.)` : 'vAmb'};
 #ifdef USE_CLEARCOAT
  { vec3 rc=inverseTransformDirection(reflect(-geometryViewDir,geometryClearcoatNormal),viewMatrix); roughQ=material.clearcoatRoughness; clearcoatRadiance+=probe(rc,vG.x,${lodOf}); }
 #endif
`} }`);
  };
  return m;
}
