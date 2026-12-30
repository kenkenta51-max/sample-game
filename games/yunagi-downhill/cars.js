// Cars: six bodies modelled in Blender with painted-on detail; metallic paint, glass and lamps are worked out per pixel.
import * as THREE from 'three';
import { FIELD_V, FIELD_S, PROBE } from './light.js';
import { G, PRE, SPEC, SHADOW, SUN1, L3 } from './town.js';
import { NOISE } from './shaders.js';
import { coarseIndex } from './lod.js';
// L length, W width, wh axles from the nose, wr wheel radius
export const TYPES = [
  { n: 'hatch', L: 4.0, W: 1.76, wh: [.78, 3.24], wr: .315 },
  { n: 'sedan', L: 4.7, W: 1.82, wh: [.86, 3.72], wr: .33 },
  { n: 'small', L: 3.45, W: 1.60, wh: [.62, 2.80], wr: .285 },
  { n: 'suv', L: 4.5, W: 1.86, wh: [.86, 3.58], wr: .36 },
  { n: 'van', L: 5.1, W: 1.96, wh: [.9, 4.1], wr: .34 },
  { n: 'bus', L: 10.6, W: 2.5, wh: [2.4, 8.1], wr: .48 },
];
export const PAINTS = [0xa4a7a9, 0x1d2126, 0x7c1f1e, 0x20364f, 0xc2bfb4, 0x4f5a4c, 0x8f9aa3, 0x2f5f6b, 0xb5863a, 0x5b6268].map(c => new THREE.Color(c));

const BA = THREE.BufferAttribute;
const quadsToIndex = n => { const I = new Uint16Array(n * 6); for (let i = 0; i < n; i++) I.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3], i * 6); return I; };
export function buildCars(D, texs, scene, max) {
  const uniforms = { ...G, tC: { value: texs[0] }, tM: { value: texs[1] } };
  const VS = wheel => `${wheel ? 'in vec3 ck;' : 'in vec2 tuv; in vec4 paint; flat out vec4 vP;'} out vec3 vW,vN,vA,vC,vL; out vec2 vU; out vec4 vG; out float vS; ${FIELD_V} ${FIELD_S}
   void main(){ vec4 w=modelMatrix*instanceMatrix*vec4(position,1.); vW=w.xyz; mat3 m=mat3(instanceMatrix); vN=normalize(m*(normal/vec3(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2])))); vL=position; vec4 o=instanceMatrix*vec4(0.,.6,0.,1.); vG=street(o.xyz); vA=ambientAt(vec4(vG.xy,street(w.xyz).z,vG.w),vN); vG=street(w.xyz); vS=sunAt(vec4(vG.xyz,vG.w)); ${wheel ? 'vC=ck; vU=vec2(0.);' : 'vC=vec3(1.); vU=tuv; vP=paint;'} gl_Position=projectionMatrix*viewMatrix*w; }`;
  const FS = (wheel, layer) => `${PRE} in vec3 vW,vN,vA,vC,vL; in vec2 vU; in vec4 vG; in float vS; ${wheel ? '' : 'flat in vec4 vP;'} uniform sampler2DArray tC,tM; ${PROBE} ${SHADOW} ${SPEC} ${NOISE} out vec4 O;
   void main(){ vec3 n=normalize(vN),V=cameraPosition-vW,L=${L3}; float D=length(V); V/=D; vec3 alb,em=vec3(0.); float gl=0.,coat=0.,rough=.5,lampOn=0.; float low=vG.z;
    ${wheel ? 'alb=vC*vC; rough=.45; coat=.25*step(.08,alb.g);' : `lampOn=vP.a;
    if(vU.x<-.5){ if(vU.x>-1.5){ alb=vP.rgb; coat=1.; } else if(vU.x>-2.5){ alb=vec3(.02); rough=.3; coat=.6; } else { alb=vec3(.004); rough=1.; } }
    else { vec4 c=texture(tC,vec3(vU,${layer}.)); if(c.a<.5) discard; vec3 m=texture(tM,vec3(vU,${layer}.)).rgb; gl=smoothstep(.62,.9,m.r); float pm=clamp(m.r*2.,0.,1.)*(1.-gl); alb=c.rgb*mix(vec3(1.),vP.rgb,pm); coat=pm; rough=m.g; float b=m.b;
     if(${layer}==5&&b>.15&&b<.38) em=vec3(1.,.42,.06)*2.2; else if(b>.38&&b<.7) em=vec3(1.,.90,.74)*(lampOn>.5?5.5:.0)*smoothstep(.1,.6,dot(c.rgb,vec3(.33))); else if(b>=.7) em=vec3(1.,.045,.02)*(lampOn>1.5?2.6:lampOn>.5?.75:.03); }`}
    float dust=smoothstep(.85,.1,low)*(.35+.65*fb(vL.zy*5.+vL.x*3.)); alb=mix(alb,vec3(.115,.10,.082),dust*.42*(1.-gl)); coat*=1.-.55*dust; float ao=smoothstep(-.05,.55,low)*.75+.25;
    float nl=max(dot(n,L),0.),nv=clamp(dot(n,V),.02,1.),sv=vS>.01&&nl>0.?vS*moving(vW+n*.03):0.; vec3 dif=vA*ao*(1.+.0*nv);
    vec3 col=alb*(dif*(1.-.4*coat)+${SUN1}*sv*nl); float F=.04+.96*pow(1.-nv,5.); vec3 R=reflect(-V,n);
    if(coat+gl>.02){ vec3 r=probeBox(R,vG,gl>.5?.2:.7); float down=smoothstep(-.35,.05,R.y); r=mix(vA*.35,r,down); col=mix(col,vec3(.010,.011,.012)+vA*.05,gl); col+=r*mix(F*coat+.05*coat*dot(alb,vec3(.33)),min(1.,F*1.9),gl)*mix(.55,1.,ao); if(sv>0.) col+=${SUN1}*3.1416*sv*(min(ggx(n,V,L,.10,.04),26.)*max(coat,gl)+min(ggx(n,V,L,.38,.12),3.)*coat*(alb+.02)); }
    else { col+=vA*envAB(rough,nv).x*.04; if(sv>0.) col+=${SUN1}*3.1416*sv*min(ggx(n,V,L,max(rough,.2),.04),6.); }
    O=vec4(hz(col+em,V,D),1.); }`;
  const kinds = TYPES.map((T, i) => {
    const n = D['P' + i].length / 12, P = new Float32Array(n * 12), g = new THREE.InstancedBufferGeometry(); for (let k = 0; k < P.length; k++) P[k] = D['P' + i][k] / 4000; const uv = new Float32Array(n * 8); for (let k = 0; k < uv.length; k++) uv[k] = D['U' + i][k] / 8000;
    g.setAttribute('position', new BA(P, 3)); g.setAttribute('normal', new BA(D['N' + i], 3, true)); g.setAttribute('tuv', new BA(uv, 2)); const full = quadsToIndex(n), far = coarseIndex(P, full, .16, k => uv[k * 2] < -.5 ? 9 + uv[k * 2] : 0), all = new Uint16Array(full.length + far.length); all.set(full); all.set(far, full.length); g.setIndex(new BA(all, 1));
    const paint = new THREE.InstancedBufferAttribute(new Float32Array(max * 8), 4); paint.setUsage(THREE.DynamicDrawUsage);
    const mk = (count, start) => { const q = new THREE.BufferGeometry(); for (const a in g.attributes) q.setAttribute(a, g.attributes[a]); q.setIndex(g.index); q.setDrawRange(start, count); const p = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); p.setUsage(THREE.DynamicDrawUsage); q.setAttribute('paint', p); const o = new THREE.InstancedMesh(q, m, max); o.instanceMatrix.setUsage(THREE.DynamicDrawUsage); o.frustumCulled = false; o.count = 0; o.castShadow = start === 0; if (o.castShadow) { o.onBeforeShadow = () => q.setDrawRange(full.length, far.length); o.onAfterShadow = () => q.setDrawRange(start, count); } scene.add(o); return { o, p }; };
    const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, vertexShader: VS(false), fragmentShader: FS(false, i), side: THREE.DoubleSide }); return { T, lod: [mk(full.length, 0), mk(far.length, full.length)], tris: [n * 2, far.length / 3] };
  });
  const wheel = (() => { const n = D.WP.length / 12, P = new Float32Array(n * 12); for (let k = 0; k < P.length; k++) P[k] = D.WP[k] / 16000; const C = new Uint8Array(n * 16); for (let q = 0; q < n; q++) for (let c = 0; c < 4; c++) for (let j = 0; j < 3; j++) C[(q * 4 + c) * 4 + j] = Math.round(Math.sqrt(D.WK[q * 4 + j] / 255) * 255); const full = quadsToIndex(n), far = coarseIndex(P, full, .30, () => 0), m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, vertexShader: VS(true), fragmentShader: FS(true, 0), side: THREE.DoubleSide });
    return [full, far].map((I, l) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new BA(P, 3)); g.setAttribute('normal', new BA(D.WN, 3, true)); g.setAttribute('ck', new BA(C, 4, true)); g.setIndex(new BA(I, 1)); const o = new THREE.InstancedMesh(g, m, max * 4); o.instanceMatrix.setUsage(THREE.DynamicDrawUsage); o.frustumCulled = false; o.count = 0; o.castShadow = l === 0; scene.add(o); return o; }); })();
  const o = new THREE.Object3D(), w = new THREE.Object3D(), mat = new THREE.Matrix4(); o.rotation.order = w.rotation.order = 'YXZ';
  return { kinds, reset() { for (const k of kinds) for (const l of k.lod) l.o.count = 0; for (const h of wheel) h.count = 0; },
    put(type, pos, yaw, pitch, col, lamp, dist, steer = 0, far = 0) { const K = kinds[type], T = K.T, l = K.lod[far], i = l.o.count; if (i >= max) return; l.o.count++; o.position.copy(pos); o.rotation.set(pitch, yaw, 0); o.updateMatrix(); l.o.setMatrixAt(i, o.matrix); l.p.setXYZW(i, col.r, col.g, col.b, lamp); const h = wheel[far];
      for (let k = 0; k < 2; k++) for (let s = -1; s < 2; s += 2) { w.position.set(s * (T.W / 2 - .15), T.wr, T.wh[k] - T.L / 2); w.rotation.set((s < 0 ? 1 : -1) * dist / T.wr, (s < 0 ? Math.PI : 0) + (k ? 0 : steer), 0); w.scale.set(1, T.wr, T.wr); w.updateMatrix(); h.setMatrixAt(h.count++, mat.multiplyMatrices(o.matrix, w.matrix)); } },
    flush() { for (const k of kinds) for (const l of k.lod) if (l.o.count) { l.o.instanceMatrix.needsUpdate = l.p.needsUpdate = true; } for (const h of wheel) h.instanceMatrix.needsUpdate = true; } };
}
