// The rider: body, cloth and gloves play back a compressed cloth simulation, kit is attached to the skeleton.
import * as THREE from 'three';
import { translucent, keepSharp, NOISE } from './shaders.js';
const TY = { uint16: Uint16Array, int16: Int16Array, int8: Int8Array, uint8: Uint8Array, uint32: Uint32Array, float32: Float32Array };
export async function loadBin(url) {
  const [m, b] = await Promise.all([fetch(url + '.json').then(r => r.json()), fetch(url + '.bin').then(r => r.arrayBuffer())]);
  return { info: m.info, has: k => k in m, get: k => { const [o, n, t] = m[k]; return new TY[t](b, o, n); }, pos: k => { const [o, n, , lo, sc] = m[k], a = new Uint16Array(b, o, n), f = new Float32Array(n); for (let i = 0; i < n; i++) f[i] = lo[i % 3] + a[i] / 65535 * sc[i % 3]; return f; } };
}
export function buildRider(D, T, setup) {
  const root = new THREE.Group(), soft = [], rigid = [], NF = D.get('puckR_T').length / 7;
  const mk = (m, ext) => { setup(m, sh => { ext && ext(sh); keepSharp(sh); }); return m; };
  const REST = (sh, body) => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n attribute vec3 rest; attribute float hem; varying vec3 vR,vRN; varying float vE;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vR=rest; vRN=normal; vE=hem*.06;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec3 vR,vRN; varying float vE; uniform sampler2D fA,fN; ${NOISE}
      float ln(float d,float w){ float a=fwidth(d)+1e-6; return (1.-smoothstep(w-a*.5,w+a,abs(d)))*min(1.,w*2.2/a+.25); }
      float far(float s){ return 1.-smoothstep(.25,1.,length(fwidth(vR))*s); }
      vec3 tri(sampler2D t,float s){ vec3 w=pow(abs(normalize(vRN)),vec3(4.)); w/=w.x+w.y+w.z; return texture2D(t,vR.zy*s).rgb*w.x+texture2D(t,vR.xz*s).rgb*w.y+texture2D(t,vR.xy*s).rgb*w.z; }
      vec3 bump(vec3 n,vec3 p,float h,float k){ vec3 a=dFdx(p),b=dFdy(p); vec3 r1=cross(b,n),r2=cross(n,a); float d=dot(a,r1); vec3 g=sign(d)*(dFdx(h)*r1+dFdy(h)*r2); return normalize(abs(d)*n-k*g); }`).replace('#include <map_fragment>', body);
  };
  const shirt = mk(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .92, side: THREE.DoubleSide, sheen: .35, sheenRoughness: .6, sheenColor: 0xfff2e0 }), sh => {
    sh.uniforms.fN = { value: T.jerseyN }; sh.uniforms.fA = { value: T.print };
    REST(sh, /* glsl */`vec3 k=tri(fN,9.); vec3 base=vec3(.66,.645,.60)*(.93+.14*fb(vR.xy*9.));
      if(vR.z>.0){} vec2 p=vec2(-vR.x,vR.y-1.235)/vec2(.27,.27)+.5; if(vR.z<.03&&p.x>0.&&p.x<1.&&p.y>0.&&p.y<1.){ vec4 g=texture2D(fA,p); base=mix(base,g.rgb,g.a*(.80+.2*vn(vR.xy*900.))); }
      bool col=vR.y>1.385&&abs(vR.x)<.13; float st=col?.0185:.019; float ang=atan(vR.x,vR.z+.01);
      base*=1.-.20*ln(vE-st,.0007)*far(90.); if(!col) base*=1.-.13*ln(vE-st+.005,.0006)*far(90.); if(col&&vE<st) base*=.93+.07*sin(ang*420.)*far(500.);
      base*=.86+.14*smoothstep(.0,.004,vE); diffuseColor.rgb=base;`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', 'normal=normalize(normal+((viewMatrix*vec4(tri(fN,9.)*2.-1.,0.)).xyz-(viewMatrix*vec4(0.,0.,1.,0.)).xyz)*.0); normal=bump(normal,-vViewPosition,dot(tri(fN,9.),vec3(.5))+(vR.y>1.385&&abs(vR.x)<.13&&vE<.0185?1.1*sin(atan(vR.x,vR.z+.01)*420.)*far(500.)-.6:0.)-1.2*ln(vE-.019,.0012),.0011);');
    sh.vertexShader = sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n if(rest.y<1.14){ vec4 nearer=projectionMatrix*vec4(mvPosition.xy,mvPosition.z+.014,1.); gl_Position.z=nearer.z/nearer.w*gl_Position.w; }');   // the hem always wins over the trousers it rests on
    translucent(sh, .42, 'vec3(1.,.90,.74)*max(smoothstep(1.13,1.0,vR.y),smoothstep(.235,.27,abs(vR.x)))'); });
  const jeans = mk(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .88, side: THREE.DoubleSide, sheen: .25, sheenRoughness: .5, sheenColor: 0x9fb4d0 }), sh => {
    sh.uniforms.fN = { value: T.denimN }; sh.uniforms.fA = { value: T.denim };
    REST(sh, /* glsl */`vec3 k=tri(fA,5.5); float side=abs(abs(vR.x)-.115); float fade=exp(-pow((vR.y-.50)/.10,2.))*smoothstep(-.02,.06,vR.z)*.9+exp(-pow((vR.y-.74)/.14,2.))*smoothstep(.0,.08,vR.z)*.7; fade+=.35*fb(vR.xy*vec2(26.,9.))-.1;
      vec3 base=mix(vec3(.075,.115,.190),vec3(.235,.300,.390),clamp(fade,0.,1.))*(k/vec3(.075,.145,.255))*.62; float sm=abs(vR.z+.012); base*=1.-.35*smoothstep(.004,.0,abs(sm-.004)); base=mix(base,vec3(.42,.25,.09),.5*smoothstep(.0011,.0004,abs(sm-.010))*step(.45,fract(vR.y*150.))); vec3 th=vec3(.42,.25,.09); float hm=vE-.019; if(vR.y<.3) base=mix(base,th,.55*ln(hm,.0006)*step(.35,fract((vR.x+vR.z)*150.))*far(120.)); if(vR.y<.3) base*=.80+.28*smoothstep(.0,.016,vE)*(.8+.4*vn(vR.xz*60.));
      if(vR.z<-.0){ vec2 q=vec2(abs(vR.x)-.083,vR.y-.846); q.x+=q.y*.10; float d=max(abs(q.x)-.058,max(q.y-.062,-q.y-.052-.012*(1.-abs(q.x)/.058))); base=mix(base,base*.55,ln(d,.0012)); base=mix(base,th,.6*(ln(d+.004,.0006)+ln(d+.010,.0006))*step(.35,fract((vR.x+vR.y)*150.))*far(120.)); if(d<0.) base*=1.06; }
      diffuseColor.rgb=base;`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', 'normal=bump(normal,-vViewPosition,dot(tri(fN,5.5),vec3(.5))+.5*fb(vR.xy*vec2(30.,60.)),.0014);');
    translucent(sh, .05); });
  const skin = mk(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .50, specularIntensity: .7 }), sh => {
    sh.uniforms.fN = { value: T.jerseyN }; sh.uniforms.fA = { value: T.jerseyN };
    REST(sh, /* glsl */`vec3 base=vec3(.50,.285,.185)*(.90+.2*fb(vR.xy*60.))*(.94+.12*fb(vR.zy*14.)); base=mix(base,base*vec3(1.12,.82,.76),.4*fb(vR.xy*22.));
      float hair=smoothstep(1.555,1.575,vR.y+.012*vn(vR.xy*160.)+.35*min(-.030-vR.z,0.)) ; if(vR.y>1.5&&vR.z<.035&&abs(vR.x)<.082) base=mix(base,vec3(.022,.017,.014)*(1.+.8*vn(vR.xz*700.)),smoothstep(1.528,1.552,vR.y+.01*vn(vR.xy*300.)));
      float lip=smoothstep(.012,.004,abs(vR.y-1.532))*smoothstep(.03,.022,abs(vR.x))*step(.1,vR.z); base=mix(base,vec3(.42,.16,.13),lip*.6); if(vR.y<.45) base=vec3(.055,.06,.068)*(.8+.4*vn(vec2(vR.x*9.,vR.y*900.))); diffuseColor.rgb=base;`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', 'float gz=clamp(dot(normal,normalize(vViewPosition)),0.,1.); normal=bump(normal,-vViewPosition,fb(vR.xy*260.+vR.z*190.)*far(260.),.00022);').replace('#include <roughnessmap_fragment>','float roughnessFactor=roughness+.10*fb(vR.xy*40.)-.05;').replace('#include <opaque_fragment>','outgoingLight*=mix(vec3(1.),vec3(1.10,.93,.86),pow(1.-gz,2.5)*.7);\n#include <opaque_fragment>'); translucent(sh, .05, 'vec3(1.,.3,.2)'); });
  const glove = mk(new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: .58 }), sh => { sh.uniforms.fN = { value: T.jerseyN }; sh.uniforms.fA = { value: T.jerseyN };
    REST(sh, 'float g=fb(vR.xy*170.); diffuseColor.rgb=vec3(.030,.032,.036)*(.7+.7*g); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.29,.27),smoothstep(.52,.56,fb(vR.xz*26.))*.0);');
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_maps>', 'normal=bump(normal,-vViewPosition,fb(vR.xy*300.+vR.z*200.)*far(300.),.0005);'); });
  const KP = (sh, body) => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n varying vec3 vL;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vL=position;'); sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec3 vL; ${NOISE} float aa(float d){ return clamp(.5-d/(fwidth(d)+1e-6),0.,1.); }`).replace('#include <color_fragment>', body); };
  const kit = mk(new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .42 }), sh => { KP(sh, /* glsl */`vec3 kc=vColor.rgb;
      if(kc.b>.97){ float u=kc.r,h=kc.g*.15; vec3 c=vec3(.026,.032,.042)*(.85+.3*fb(vL.xz*300.)); float y=h-.052-.05*(.6-u); vec3 cr=vec3(.62,.60,.55);
        float s1=max(abs(y)-.0062,max(.24-u,u-.62)*.27); c=mix(c,cr,aa(s1)); float toe=(u-.80-.10*(.05-h))*.27; c=mix(c,c*.45,aa(abs(toe)-.0008)); c=mix(c,cr*.45,aa(abs(toe-.004)-.0005)*step(.45,fract(h*220.)));
        float heel=max((u-.10)*.27,.070-h); c=mix(c,vec3(.70,.15,.045),aa(heel)); c=mix(c,c*.4,aa(abs(heel)-.0008)); float eye=(u-.36-.8*max(.0,.085-h))*.27; c=mix(c,c*.6,aa(abs(eye)-.0007)*step(u,.66)); c=mix(vec3(.012),c,smoothstep(.0,.012,h-.012)); kc=c; }
      diffuseColor.rgb*=kc;`); sh.fragmentShader = sh.fragmentShader.replace('#include <roughnessmap_fragment>', 'float kl=dot(diffuseColor.rgb,vec3(.333)); float roughnessFactor=mix(.96,.40,smoothstep(.03,.30,kl));').replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n material.specularColor*=mix(.35,1.,smoothstep(.03,.30,kl));'); }), shell = mk(new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .34, clearcoat: .7, clearcoatRoughness: .18 }), sh => KP(sh, /* glsl */`vec3 q=(vL-vec3(0.0,0.0666,-0.0018))/vec3(0.0991,0.1071,0.121); vec3 c=vec3(.78,.77,.73); float ax=abs(q.x); c=mix(c,vec3(.70,.15,.045),aa(ax-.205)); c=mix(c,vec3(.040,.055,.070),aa(ax-.170));
      float rm=(1.-vColor.g)*.05; c=mix(c,vec3(.70,.15,.045),aa(rm-.0115)); c=mix(c,vec3(.02,.022,.025),aa(rm-.0068));
      if(q.y>.25) for(int i=0;i<3;i++) for(int j=0;j<3;j++){ vec2 v=(vec2(q.x,-q.z)-vec2(-.42+.42*float(i),j==0?-.45:j==1?.12:.62))/vec2(.085,.20); float e=length(v)-.93; c=mix(c,vec3(.012,.013,.015),aa(e*.10)); }
      if(vColor.r>.5) c=vec3(.02,.022,.025); diffuseColor.rgb*=c;`));
  const lens = mk(new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .12, clearcoat: 1, clearcoatRoughness: .04 }), null);

  for (const [n, mat] of [['shirt', shirt], ['jeans', jeans], ['skin', skin], ['glove', glove]]) {
    const { K, nv, bs, ns } = D.info[n], g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(D.pos(n + '_mu'), 3)); g.setAttribute('rest', new THREE.BufferAttribute(D.pos(n + '_rest'), 3)); g.setIndex(new THREE.BufferAttribute(D.get(n + '_I'), 1)); g.setAttribute('hem', new THREE.BufferAttribute(D.has(n + '_e') ? D.get(n + '_e') : new Uint8Array(nv).fill(255), 1, true));
    const B = D.get(n + '_B'), NB = D.get(n + '_NB'), L = nv * 3, n0 = new Float32Array(L); for (let i = 0; i < L; i++) n0[i] = NB[i] / 127 * ns[0]; g.setAttribute('normal', new THREE.BufferAttribute(n0, 3));
    g.morphTargetsRelative = true; g.morphAttributes.position = []; g.morphAttributes.normal = [];
    for (let k = 0; k < K; k++) { const p = new Float32Array(L), q = new Float32Array(L), a = bs[k] / 32767, b = ns[k + 1] / 127; for (let i = 0; i < L; i++) { p[i] = B[k * L + i] * a; q[i] = NB[(k + 1) * L + i] * b; } g.morphAttributes.position.push(new THREE.BufferAttribute(p, 3)); g.morphAttributes.normal.push(new THREE.BufferAttribute(q, 3)); }
    const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; root.add(m); soft.push([m, D.get(n + '_C'), K]);
  }
  const part = (n, mat) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(D.pos(n + '_P'), 3)); g.setAttribute('normal', new THREE.BufferAttribute(D.get(n + '_N'), 3, true)); g.setAttribute('color', new THREE.BufferAttribute(D.get(n + '_Cc'), 3, true)); g.setIndex(new THREE.BufferAttribute(D.get(n + '_I'), 1)); const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; return m; };
  for (const n of ['helmet', 'face', 'shoeL', 'shoeR', 'puckL', 'puckR']) { const m = part(n, n === 'helmet' ? shell : n === 'face' ? lens : kit); root.add(m); rigid.push([m, D.get(n + '_T')]); }
  root.add(part('board', kit)); const wheels = []; for (const x of [-.34, .34]) for (const z of [-.115, .115]) { const w = part('wheel', kit); w.position.set(x, .036, z); root.add(w); wheels.push(w); }
  const qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), p0 = new THREE.Vector3(), p1 = new THREE.Vector3(), q0 = new THREE.Quaternion();
  // seconds → frame pair. The crouch-and-slide part loops over 0-8 s, the left carve sits after it.
  const pair = t => { if (t < 0) t += 8; const f = Math.min(NF - 1.001, t * 24), i = Math.floor(f), j = i === 191 ? 0 : i + 1; return [i, Math.min(j, NF - 1), f - i]; };
  const at = (M, [i, j, a], p, q) => { p.set(...[0, 1, 2].map(k => M[i * 7 + k] * (1 - a) + M[j * 7 + k] * a)); qa.fromArray(M, i * 7 + 3); qb.fromArray(M, j * 7 + 3); q.copy(qa.slerp(qb, a)); };
  return { root, wheels, pose(tA, tB, x, roll) {       // mix two moments of the recorded motion
    const A = pair(tA), B = pair(tB), w = [(1 - x) * (1 - A[2]), (1 - x) * A[2], x * (1 - B[2]), x * B[2]], f = [A[0], A[1], B[0], B[1]];
    for (const [m, C, K] of soft) for (let k = 0; k < K; k++) m.morphTargetInfluences[k] = C[f[0] * K + k] * w[0] + C[f[1] * K + k] * w[1] + C[f[2] * K + k] * w[2] + C[f[3] * K + k] * w[3];
    for (const [m, M] of rigid) { at(M, A, p0, q0); at(M, B, p1, m.quaternion); m.position.lerpVectors(p0, p1, x); m.quaternion.copy(q0.slerp(m.quaternion, x)); }
    for (const h of wheels) h.rotation.z = -roll;
  } };
}
