// The rider: body, cloth and gloves play back a compressed cloth simulation, kit is attached to the skeleton.
import * as THREE from 'three';
import { translucent, keepSharp, NOISE } from './shaders.js';
const TY = { uint16: Uint16Array, int16: Int16Array, int8: Int8Array, uint8: Uint8Array, uint32: Uint32Array, float32: Float32Array };
export async function loadBin(url) {
  const [m, b] = await Promise.all([fetch(url + '.json').then(r => r.json()), fetch(url + '.bin').then(r => r.arrayBuffer())]);
  return { info: m.info, get: k => { const [o, n, t] = m[k]; return new TY[t](b, o, n); }, pos: k => { const [o, n, , lo, sc] = m[k], a = new Uint16Array(b, o, n), f = new Float32Array(n); for (let i = 0; i < n; i++) f[i] = lo[i % 3] + a[i] / 65535 * sc[i % 3]; return f; } };
}
export function buildRider(D, T, setup) {
  const root = new THREE.Group(), soft = [], rigid = [], NF = 192;
  const mk = (m, ext) => { setup(m, sh => { ext && ext(sh); keepSharp(sh); }); return m; };
  const REST = (sh, body) => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n attribute vec3 rest; varying vec3 vR,vRN;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vR=rest; vRN=normal;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec3 vR,vRN; uniform sampler2D fA,fN; ${NOISE}
      vec3 tri(sampler2D t,float s){ vec3 w=pow(abs(normalize(vRN)),vec3(4.)); w/=w.x+w.y+w.z; return texture2D(t,vR.zy*s).rgb*w.x+texture2D(t,vR.xz*s).rgb*w.y+texture2D(t,vR.xy*s).rgb*w.z; }
      vec3 bump(vec3 n,vec3 p,float h,float k){ vec3 a=dFdx(p),b=dFdy(p); vec3 r1=cross(b,n),r2=cross(n,a); float d=dot(a,r1); vec3 g=sign(d)*(dFdx(h)*r1+dFdy(h)*r2); return normalize(abs(d)*n-k*g); }`).replace('#include <map_fragment>', body);
  };
  const shirt = mk(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .92, side: THREE.DoubleSide, sheen: .35, sheenRoughness: .6, sheenColor: 0xfff2e0 }), sh => {
    sh.uniforms.fN = { value: T.jerseyN }; sh.uniforms.fA = { value: T.print };
    REST(sh, /* glsl */`vec3 k=tri(fN,9.); vec3 base=vec3(.66,.645,.60)*(.93+.14*fb(vR.xy*9.));
      if(vR.z>.0){} vec2 p=vec2(-vR.x,vR.y-1.235)/vec2(.27,.27)+.5; if(vR.z<.03&&p.x>0.&&p.x<1.&&p.y>0.&&p.y<1.){ vec4 g=texture2D(fA,p); base=mix(base,g.rgb,g.a*(.80+.2*vn(vR.xy*900.))); }
      float hem=min(abs(vR.y-.875),1e3); base*=1.-.22*smoothstep(.003,.0,abs(hem-.018)); diffuseColor.rgb=base;`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', 'normal=normalize(normal+((viewMatrix*vec4(tri(fN,9.)*2.-1.,0.)).xyz-(viewMatrix*vec4(0.,0.,1.,0.)).xyz)*.0); normal=bump(normal,-vViewPosition,dot(tri(fN,9.),vec3(.5))+.9*fb(vR.xy*38.)*.35,.0016);');
    translucent(sh, .42, 'vec3(1.,.90,.74)*max(smoothstep(1.13,1.0,vR.y),smoothstep(.235,.27,abs(vR.x)))'); });
  const jeans = mk(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .88, side: THREE.DoubleSide, sheen: .25, sheenRoughness: .5, sheenColor: 0x9fb4d0 }), sh => {
    sh.uniforms.fN = { value: T.denimN }; sh.uniforms.fA = { value: T.denim };
    REST(sh, /* glsl */`vec3 k=tri(fA,5.5); float side=abs(abs(vR.x)-.115); float fade=exp(-pow((vR.y-.50)/.10,2.))*smoothstep(-.02,.06,vR.z)*.9+exp(-pow((vR.y-.74)/.14,2.))*smoothstep(.0,.08,vR.z)*.7; fade+=.35*fb(vR.xy*vec2(26.,9.))-.1;
      vec3 base=mix(vec3(.075,.115,.190),vec3(.235,.300,.390),clamp(fade,0.,1.))*(k/vec3(.075,.145,.255))*.62; float sm=abs(vR.z+.012); base*=1.-.35*smoothstep(.004,.0,abs(sm-.004)); base=mix(base,vec3(.42,.25,.09),.5*smoothstep(.0011,.0004,abs(sm-.010))*step(.45,fract(vR.y*150.))); float hm=abs(vR.y-.115); base=mix(base,vec3(.42,.25,.09),.5*smoothstep(.0012,.0004,hm)*step(.45,fract((vR.x+vR.z)*150.))); diffuseColor.rgb=base;`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', 'normal=bump(normal,-vViewPosition,dot(tri(fN,5.5),vec3(.5))+.5*fb(vR.xy*vec2(30.,60.)),.0014);');
    translucent(sh, .05); });
  const skin = mk(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .52, sheen: .3, sheenRoughness: .5, sheenColor: 0xffb090 }), sh => {
    sh.uniforms.fN = { value: T.jerseyN }; sh.uniforms.fA = { value: T.jerseyN };
    REST(sh, /* glsl */`vec3 base=vec3(.50,.285,.185)*(.90+.2*fb(vR.xy*60.))*(.94+.12*fb(vR.zy*14.)); base=mix(base,base*vec3(1.12,.82,.76),.4*fb(vR.xy*22.));
      float hair=smoothstep(1.555,1.575,vR.y+.012*vn(vR.xy*160.)+.35*min(-.030-vR.z,0.)) ; if(vR.y>1.5&&vR.z<.035&&abs(vR.x)<.082) base=mix(base,vec3(.022,.017,.014)*(1.+.8*vn(vR.xz*700.)),smoothstep(1.528,1.552,vR.y+.01*vn(vR.xy*300.)));
      float lip=smoothstep(.012,.004,abs(vR.y-1.532))*smoothstep(.03,.022,abs(vR.x))*step(.1,vR.z); base=mix(base,vec3(.42,.16,.13),lip*.6); if(vR.y<.45) base=vec3(.055,.06,.068)*(.8+.4*vn(vec2(vR.x*9.,vR.y*900.))); diffuseColor.rgb=base;`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', 'normal=bump(normal,-vViewPosition,fb(vR.xy*420.),.0006);'); translucent(sh, .06, 'vec3(1.,.3,.2)'); });
  const glove = mk(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .58 }), sh => { sh.uniforms.fN = { value: T.jerseyN }; sh.uniforms.fA = { value: T.jerseyN };
    REST(sh, 'float g=fb(vR.xy*170.); diffuseColor.rgb=vec3(.030,.032,.036)*(.7+.7*g); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.29,.27),smoothstep(.52,.56,fb(vR.xz*26.))*.0);');
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', 'normal=bump(normal,-vViewPosition,fb(vR.xy*300.),.0010);'); });
  const kit = mk(new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .42 }), sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <roughnessmap_fragment>', 'float kl=dot(vColor.rgb,vec3(.333)); float roughnessFactor=mix(.96,.40,smoothstep(.03,.30,kl));').replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n material.specularColor*=mix(.35,1.,smoothstep(.03,.30,kl));'); }), shell = mk(new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .34, clearcoat: .7, clearcoatRoughness: .18 }), null);

  for (const [n, mat] of [['shirt', shirt], ['jeans', jeans], ['skin', skin], ['glove', glove]]) {
    const { K, nv, bs, ns } = D.info[n], g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(D.pos(n + '_mu'), 3)); g.setAttribute('rest', new THREE.BufferAttribute(D.pos(n + '_rest'), 3)); g.setIndex(new THREE.BufferAttribute(D.get(n + '_I'), 1));
    const B = D.get(n + '_B'), NB = D.get(n + '_NB'), L = nv * 3, n0 = new Float32Array(L); for (let i = 0; i < L; i++) n0[i] = NB[i] / 127 * ns[0]; g.setAttribute('normal', new THREE.BufferAttribute(n0, 3));
    g.morphTargetsRelative = true; g.morphAttributes.position = []; g.morphAttributes.normal = [];
    for (let k = 0; k < K; k++) { const p = new Float32Array(L), q = new Float32Array(L), a = bs[k] / 32767, b = ns[k + 1] / 127; for (let i = 0; i < L; i++) { p[i] = B[k * L + i] * a; q[i] = NB[(k + 1) * L + i] * b; } g.morphAttributes.position.push(new THREE.BufferAttribute(p, 3)); g.morphAttributes.normal.push(new THREE.BufferAttribute(q, 3)); }
    const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; root.add(m); soft.push([m, D.get(n + '_C'), K]);
  }
  const part = (n, mat) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(D.pos(n + '_P'), 3)); g.setAttribute('normal', new THREE.BufferAttribute(D.get(n + '_N'), 3, true)); g.setAttribute('color', new THREE.BufferAttribute(D.get(n + '_Cc'), 3, true)); g.setIndex(new THREE.BufferAttribute(D.get(n + '_I'), 1)); const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; return m; };
  for (const n of ['helmet', 'shoeL', 'shoeR', 'puckL', 'puckR']) { const m = part(n, n === 'helmet' ? shell : kit); root.add(m); rigid.push([m, D.get(n + '_T')]); }
  root.add(part('board', kit)); const wheels = []; for (const x of [-.34, .34]) for (const z of [-.115, .115]) { const w = part('wheel', kit); w.position.set(x, .036, z); root.add(w); wheels.push(w); }
  const qa = new THREE.Quaternion(), qb = new THREE.Quaternion();
  return { root, wheels, pose(t, roll) {
    const f = ((t * 24) % NF + NF) % NF, i = Math.floor(f), j = (i + 1) % NF, a = f - i;
    for (const [m, C, K] of soft) for (let k = 0; k < K; k++) m.morphTargetInfluences[k] = C[i * K + k] * (1 - a) + C[j * K + k] * a;
    for (const [m, M] of rigid) { m.position.set(...[0, 1, 2].map(k => M[i * 7 + k] * (1 - a) + M[j * 7 + k] * a)); qa.fromArray(M, i * 7 + 3); qb.fromArray(M, j * 7 + 3); m.quaternion.copy(qa.slerp(qb, a)); }
    for (const w of wheels) w.rotation.z = -roll;
  } };
}
