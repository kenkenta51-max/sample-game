// Passers-by: eight walkers and two sitters, each with their own clothes, hair and gait. Instanced, moved on the GPU from baked poses,
// painted from two picture sheets per person: colour (alpha: which cloth takes the wearer's own colour) and relief (alpha: shade in the folds).
import * as THREE from 'three';
export const CLIP = { walk: 0, stand: 1, phone: 2, sit: 3, chat: 4 }, STRIDE = 1.5;   // metres walked per cycle
const ROW = [0, 1, 2, 0, 3], C = a => a.map(c => new THREE.Color(c)), WALK = 8;
// cloth colours that suit each garment: [upper], [lower]
const TOP = [[0x7d93ab, 0xd9d6cc, 0x8a9a86, 0xc2a7a0], [0xcfc3aa, 0x7f3a35, 0x5d6b78, 0xb98c4a], [0xe2dfd6, 0x3b5a6e, 0xa8472f, 0x4d5a45], [0x7f9bb8, 0x4c6280, 0x2f3d50], [0x6d665a, 0x3f434b, 0x7b6a52], [0xb08c62, 0x7a2f2c, 0x3c4a5c, 0x8b8a84], [0x8a8f94, 0x4a5b48, 0x7c3b34, 0x34435c], [0x4b5468, 0x5f5a50, 0x3a3d44], [0xe8e4da, 0xd8c9b0], [0x9db4c6, 0xd8d2c2, 0x92a08a]].map(C);
const LEG = [[0x53688c, 0x3c4a63, 0x6f7f96], [0x8a7258, 0x5b5f6b, 0x7c4a42], [0xb09a78, 0x59604e, 0x4a5262], [0x3a3c42, 0x8b7d66], [0x6d675c, 0x4a4b50], [0x34363c, 0x4a4038], [0x4a5f85, 0x34415a], [0x7d7360, 0x3f434b], [0x6b86ad, 0x4f678c], [0x55534f, 0x6e6552]].map(C);
const HEAD = /* glsl */`
 attribute vec4 bi,bw; attribute vec2 uvp; attribute float part; attribute vec3 anim; attribute vec3 cTop,cLeg; uniform sampler2D bones; varying vec3 vTop,vLeg; varying vec2 vUvp; varying float vPart;
 mat4 boneAt(float b,float row){ int x=int(b)*3,y=int(row); vec4 a=texelFetch(bones,ivec2(x,y),0),c=texelFetch(bones,ivec2(x+1,y),0),d=texelFetch(bones,ivec2(x+2,y),0); return mat4(a.x,c.x,d.x,0.,a.y,c.y,d.y,0.,a.z,c.z,d.z,0.,a.w,c.w,d.w,1.); }
 mat4 skinAt(float row){ return boneAt(bi.x,row)*bw.x+boneAt(bi.y,row)*bw.y+boneAt(bi.z,row)*bw.z+boneAt(bi.w,row)*bw.w; }
 mat4 skinM(){ float f=fract(anim.y)*24.,i=floor(f),r=anim.x*24.; return skinAt(r+i)*(1.-(f-i))+skinAt(r+mod(i+1.,24.))*(f-i); }`;
export function buildPeople(D, pics, setup, scene, max, level = 0) {   // level 0 near, 1 middle, 2 far
  const { n, bones, frames, clips, tris } = D.info, kinds = [], uni = { fCol: { value: pics[0] }, fRel: { value: pics[1] } };
  for (let i = 0; i < n; i++) {
    const g = new THREE.InstancedBufferGeometry(), k = 'p' + i, at = (nm, a, s, z) => g.setAttribute(nm, new THREE.BufferAttribute(a, s, z)), most = i < WALK ? max : max * 2;
    const P = D.get(k + '_P'), pf = new Float32Array(P.length); for (let j = 0; j < P.length; j++) pf[j] = P[j] / 16000; at('position', pf, 3); at('normal', D.get(k + '_N'), 3, true); at('uvp', D.get(k + '_U'), 2, true); at('bi', D.get(k + '_J'), 4); at('bw', D.get(k + '_W'), 4, true); at('part', D.get(k + '_C'), 1);
    const T = tris[i], off = [0, T[0] * 3, (T[0] + T[1]) * 3]; g.setIndex(new THREE.BufferAttribute(D.get(k + '_I').slice(), 1)); g.setDrawRange(off[level], T[level] * 3);
    const inst = nm => { const a = new THREE.InstancedBufferAttribute(new Float32Array(most * 3), 3); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(nm, a); return a; }, anim = inst('anim'), cols = { cTop: inst('cTop'), cLeg: inst('cLeg') };
    const q = D.get(k + '_A'), w = bones * 3, h = frames * clips[i], B = new Float32Array(w * h * 4); for (let c = 0, s = 0; c < clips[i]; c++) for (let b = 0; b < bones; b++) for (let r = 0; r < 3; r++) for (let e = 0; e < 4; e++) for (let f = 0; f < frames; f++) B[((c * frames + f) * w + b * 3 + r) * 4 + e] = q[s++] / 16000;
    const t = new THREE.DataTexture(B, w, h, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; const fine = level === 0;
    const vs = sh => { sh.uniforms.bones = { value: t }; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + HEAD + (fine ? '\n varying mat3 vSk;' : '')).replace('#include <begin_vertex>', `vec3 transformed=(skinM()*vec4(position,1.)).xyz; vUvp=uvp; vPart=part; vTop=cTop; vLeg=cLeg;`).replace('#include <beginnormal_vertex>', `mat3 sk3=mat3(skinM()); vec3 objectNormal=sk3*normal;${fine ? '\n#ifdef USE_INSTANCING\n vSk=normalMatrix*mat3(instanceMatrix)*sk3;\n#else\n vSk=normalMatrix*sk3;\n#endif' : ''}`); };
    const m = setup(new THREE.MeshStandardMaterial({ roughness: .85, side: THREE.DoubleSide }), sh => { vs(sh); Object.assign(sh.uniforms, uni);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec3 vTop,vLeg; varying vec2 vUvp; varying float vPart; uniform mediump sampler2DArray fCol${fine ? ',fRel; varying mat3 vSk;' : ';'}`)
        .replace('#include <map_fragment>', /* glsl */`vec4 pc=texture(fCol,vec3(vUvp,${i}.)); ${fine ? `vec4 rl=texture(fRel,vec3(vUvp,${i}.));` : ''} diffuseColor.rgb=pc.rgb*mix(mix(vec3(1.),vTop,smoothstep(.15,.35,pc.a)),vLeg,smoothstep(.65,.85,pc.a));`)
        .replace('#include <roughnessmap_fragment>', 'float pt=floor(vPart+.5); float roughnessFactor=pt<.5?.50:pt<1.5?.12:pt<2.5?.68:pt<5.5?.90:pt<6.5?.48:pt<7.5?.62:pt<8.5?.95:.2;');
      if (fine) sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', 'normal=normalize(normal+vSk*((rl.rgb*255.-128.)/127.));').replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse*=rl.a; reflectedLight.indirectSpecular*=rl.a*rl.a; reflectedLight.directDiffuse*=.55+.45*rl.a; if(pt<.5) reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(.10,.028,.014)*smoothstep(.0,.25,luminance(reflectedLight.directDiffuse));'); });
    const mesh = new THREE.InstancedMesh(g, m, most); mesh.castShadow = mesh.receiveShadow = fine; mesh.onBeforeShadow = () => g.setDrawRange(off[2], T[2] * 3); mesh.onAfterShadow = () => g.setDrawRange(off[level], T[level] * 3); mesh.frustumCulled = false; mesh.count = 0; const dm = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }); dm.onBeforeCompile = vs; mesh.customDepthMaterial = dm; scene.add(mesh); kinds.push({ mesh, anim, cols, most });
  }
  const o = new THREE.Object3D();
  return {
    kinds, reset() { for (const k of kinds) k.mesh.count = 0; },
    // one person this frame. id fixes who it is and what they wear.
    put(id, pos, yaw, clip, phase) { const kd = clip === CLIP.sit ? WALK + (id * 3 + (id >> 2)) % (n - WALK) : (id * 5 + (id >> 3)) % WALK, K = kinds[kd], i = K.mesh.count; if (i >= K.most) return; K.mesh.count++; o.position.copy(pos); o.rotation.set(0, yaw, 0); o.scale.setScalar(.965 + ((id * 13) % 9) * .008); o.updateMatrix(); K.mesh.setMatrixAt(i, o.matrix); K.anim.setXYZ(i, ROW[clip], phase, 0);
      const s = (c, col) => K.cols[c].setXYZ(i, col.r, col.g, col.b); s('cTop', TOP[kd][(id * 3 + (id >> 4)) % TOP[kd].length]); s('cLeg', LEG[kd][(id * 5 + (id >> 2)) % LEG[kd].length]); },
    flush() { for (const k of kinds) { k.mesh.instanceMatrix.needsUpdate = k.anim.needsUpdate = true; for (const c in k.cols) k.cols[c].needsUpdate = true; } }
  };
}
