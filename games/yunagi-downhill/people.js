// Passers-by: six bodies, each drawn as one instanced mesh and skinned on the GPU from baked clips.
import * as THREE from 'three';
import { NOISE } from './shaders.js';
export const CLIP = { walk: 0, stand: 1, phone: 2, sit: 3, chat: 4 }, STRIDE = 1.5;   // metres walked per cycle
const SKIN = [0xc99a7c, 0xe0b596, 0x8a5a3e, 0xb98262, 0xd9ab8d, 0xe3bda2].map(c => new THREE.Color(c)), HAIR = [0x2a1d14, 0x5a3a20, 0x120e0c, 0x1d1410, 0x8d8780, 0x9a6a35].map(c => new THREE.Color(c));
const TOPS = [0x31465c, 0xb9ab92, 0x7d2f2a, 0xd8d3c6, 0x4a5a45, 0xc48a3a, 0x262a31, 0x8fa5b5, 0x9c5a4a, 0x5d4a63].map(c => new THREE.Color(c)), LEGS = [0x2b3547, 0x1d1f24, 0x6d6250, 0x3f4a5a, 0x8d8570, 0x40302a].map(c => new THREE.Color(c)), ACC = [0x5b3a22, 0x1c1c1f, 0x7a6a50, 0x8a2f25].map(c => new THREE.Color(c));
const HEAD = /* glsl */`
 attribute vec3 bi,bw; attribute float part; attribute vec3 anim; attribute vec3 cSkin,cHair,cTop,cLeg,cAcc; uniform sampler2D bones; varying vec3 vCol,vRest; varying float vPart;
 mat4 boneAt(float b,float row){ int x=int(b)*3,y=int(row); vec4 a=texelFetch(bones,ivec2(x,y),0),c=texelFetch(bones,ivec2(x+1,y),0),d=texelFetch(bones,ivec2(x+2,y),0); return mat4(a.x,c.x,d.x,0.,a.y,c.y,d.y,0.,a.z,c.z,d.z,0.,a.w,c.w,d.w,1.); }
 mat4 skinAt(float row){ return boneAt(bi.x,row)*bw.x+boneAt(bi.y,row)*bw.y+boneAt(bi.z,row)*bw.z; }
 mat4 skinM(){ float f=fract(anim.y)*24.,i=floor(f),r=anim.x*24.; return skinAt(r+i)*(1.-(f-i))+skinAt(r+mod(i+1.,24.))*(f-i); }`;
export function buildPeople(D, setup, scene, max, level = 0) {   // level 0 near, 1 middle, 2 far
  const { n, bones, frames, clips, face } = D.info, kinds = [];
  for (let i = 0; i < n; i++) {
    const g = new THREE.InstancedBufferGeometry(), k = 'p' + i; g.setAttribute('position', new THREE.BufferAttribute(D.pos(k + '_P'), 3)); g.setAttribute('normal', new THREE.BufferAttribute(D.get(k + '_N'), 3, true)); { const I = D.get(k + ['_I', '_M', '_L'][level]), S = D.get(k + '_L'), a = new Uint16Array(I.length + S.length); a.set(I); a.set(S, I.length); g.setIndex(new THREE.BufferAttribute(a, 1)); g.setDrawRange(0, I.length); g.userData.r = [I.length, S.length]; }
    g.setAttribute('bi', new THREE.BufferAttribute(D.get(k + '_J'), 3)); g.setAttribute('bw', new THREE.BufferAttribute(D.get(k + '_W'), 3, true)); g.setAttribute('part', new THREE.BufferAttribute(D.get(k + '_C'), 1));
    const anim = new THREE.InstancedBufferAttribute(new Float32Array(max * 3), 3); anim.setUsage(THREE.DynamicDrawUsage); g.setAttribute('anim', anim); const cols = {}; for (const c of ['cSkin', 'cHair', 'cTop', 'cLeg', 'cAcc']) g.setAttribute(c, cols[c] = new THREE.InstancedBufferAttribute(new Float32Array(max * 3), 3));
    const t = new THREE.DataTexture(D.get(k + '_A').slice(), bones * 3, frames * clips.length, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true;
    const vs = sh => { sh.uniforms.bones = { value: t }; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + HEAD).replace('#include <begin_vertex>', `mat4 sk=skinM(); vec3 transformed=(sk*vec4(position,1.)).xyz; vRest=position; vPart=part; vCol=part<.5?cSkin:part<1.5?cHair:part<2.5?cTop:part<3.5?cLeg:part<4.5?cAcc*.55:cAcc;`).replace('#include <beginnormal_vertex>', 'vec3 objectNormal=mat3(skinM())*normal;'); };
    const m = setup(new THREE.MeshStandardMaterial({ roughness: .85, side: THREE.DoubleSide }), sh => { vs(sh);
      const [, fy, fz] = face[i], k = face[i][2], y0 = face[i][0]; sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec3 vCol,vRest; varying float vPart; ${NOISE}`).replace('#include <map_fragment>', /* glsl */`vec3 c=vCol; float pt=floor(vPart+.5);
        if(pt<.5){ vec3 f=vec3(abs(vRest.x),vRest.y-${y0.toFixed(4)},vRest.z-${fy.toFixed(4)})/${k.toFixed(4)}; if(f.z>.03&&f.y>.0){ float e=length((f.xy-vec2(.032,.112))/vec2(.0135,.0055)); c=mix(c,vec3(.03,.02,.018),smoothstep(1.25,.8,e)); c=mix(c,cHairF(),0.); float br=length((f.xy-vec2(.034,.130-.12*abs(f.x-.034)))/vec2(.019,.0035)); c=mix(c,c*.35,smoothstep(1.3,.7,br)); float lp=length((f.xy-vec2(0.,.043))/vec2(.024,.0065)); c=mix(c,c*vec3(.72,.42,.40),smoothstep(1.2,.7,lp)); c*=1.-.25*smoothstep(.02,.0,abs(f.x-.03))*smoothstep(.02,.0,abs(f.y-.118)); } c*=.93+.12*fb(vRest.xy*40.); }
        else if(pt<1.5) c*=.6+.8*vn(vec2(vRest.x*260.,vRest.z*260.+vRest.y*30.)); else if(pt<3.5) c*=.80+.4*fb(vRest.xy*vec2(9.,5.)+vRest.z*7.); if(pt>3.5&&pt<4.5&&vRest.y<.022) c=vec3(.42,.40,.37);
        diffuseColor.rgb=c;`).replace('c=mix(c,cHairF(),0.);', '').replace('#include <roughnessmap_fragment>', 'float roughnessFactor=vPart<.5?.55:vPart>3.5?.5:.9;'); });
    const mesh = new THREE.InstancedMesh(g, m, max); mesh.castShadow = level === 0; mesh.receiveShadow = level === 0; mesh.onBeforeShadow = () => g.setDrawRange(...g.userData.r); mesh.onAfterShadow = () => g.setDrawRange(0, g.userData.r[0]); mesh.frustumCulled = false; mesh.count = 0; const dm = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }); dm.onBeforeCompile = vs; mesh.customDepthMaterial = dm; scene.add(mesh); kinds.push({ mesh, anim, cols });
  }
  const o = new THREE.Object3D();
  return {
    kinds, reset() { for (const k of kinds) k.mesh.count = 0; },
    // one person this frame. id fixes the outfit.
    put(id, pos, yaw, clip, phase) { const kd = (id * 7 + (id >> 3)) % n, K = kinds[kd], i = K.mesh.count; if (i >= max) return; K.mesh.count++; o.position.copy(pos); o.rotation.set(0, yaw, 0); const z = .96 + ((id * 13) % 9) * .01; o.scale.setScalar(z); o.updateMatrix(); K.mesh.setMatrixAt(i, o.matrix); K.anim.setXYZ(i, clip, phase, 0);
      const s = (c, col) => K.cols[c].setXYZ(i, col.r, col.g, col.b); s('cSkin', SKIN[kd]); s('cHair', HAIR[(kd + (id % 3 ? 0 : id)) % 6]); s('cTop', TOPS[(id * 3 + 1) % 10]); s('cLeg', LEGS[(id * 5) % 6]); s('cAcc', ACC[id % 4]); },
    flush() { for (const k of kinds) { k.mesh.instanceMatrix.needsUpdate = k.anim.needsUpdate = true; for (const c in k.cols) k.cols[c].needsUpdate = true; } }
  };
}
