import * as THREE from 'three';
import { CSM } from './vendor/three/addons/csm/CSM.js';
import { UnrealBloomPass } from './vendor/three/addons/postprocessing/UnrealBloomPass.js';
import { FullScreenQuad } from './vendor/three/addons/postprocessing/Pass.js';
import * as W from './world.js';
import * as S from './shaders.js';
import { loadBin, buildRider } from './rider.js';

const Q = new URLSearchParams(location.search), $ = id => document.getElementById(id);
const touch = matchMedia('(pointer:coarse)').matches, tier = Q.get('q') || (touch ? 'low' : 'high'), HI = tier === 'high';
const renderer = new THREE.WebGLRenderer({ canvas: $('c'), antialias: false, powerPreference: 'high-performance' });
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(45, 16 / 9, .12, 24000); scene.fog = new THREE.Fog(0xffffff, 1, 2);
const orbit = { a: 0, e: 0, z: 1 };

// ---- loading ------------------------------------------------------------------
const TL = new THREE.TextureLoader().setPath('assets/'), aniso = Math.min(16, renderer.capabilities.getMaxAnisotropy());
const tex = async (n, srgb, rep = true) => { const t = await TL.loadAsync(n + '.jpg'); if (srgb) t.colorSpace = THREE.SRGBColorSpace; if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; return t; };
function printTexture() {       // an original back print: low sun over a calm sea
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'), ink = '#23323c', red = '#b5472c';
  g.fillStyle = red; g.beginPath(); g.arc(256, 210, 92, Math.PI, 0); g.fill(); g.strokeStyle = ink; g.lineWidth = 9; g.lineCap = 'round';
  for (let i = 0; i < 4; i++) { g.beginPath(); const w = 150 - i * 24, y = 232 + i * 24; for (let x = -w; x <= w; x += 4) { const yy = y + Math.sin(x * .045 + i * 1.4) * 5; x === -w ? g.moveTo(256 + x, yy) : g.lineTo(256 + x, yy); } g.stroke(); }
  g.fillStyle = ink; g.textAlign = 'center'; g.font = '700 50px "Hiragino Sans","Noto Sans JP","Noto Sans CJK JP",sans-serif'; g.fillText('夕 凪', 256, 392); g.font = '600 24px "Helvetica Neue",Arial,sans-serif'; g.letterSpacing = '7px'; g.fillText('DOWNHILL CLUB', 259, 432);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; return t;
}
const say = m => $('msg').textContent = m;
async function boot() {
  const names = { asphalt: 1, asphaltN: 0, cracks: 0, dry: 1, dryN: 0, denim: 1, denimN: 0, jerseyN: 0, cliff: 1, cliffN: 0, cliffArm: 0, ocean: 0 }, T = {};
  const fix = k => k.replace(/N$/, '_n').replace(/Arm$/, '_arm');
  const [env, cl, rd, sky] = await Promise.all([fetch('assets/env.bin').then(r => r.arrayBuffer()), loadBin('assets/cliff'), loadBin('assets/rider'), tex('sky', 0, false), ...Object.entries(names).map(async ([k, s]) => { T[k] = await tex(fix(k), s, true); })]);
  T.cliff.flipY = T.cliffN.flipY = T.cliffArm.flipY = false; T.print = printTexture(); sky.wrapS = THREE.RepeatWrapping; sky.anisotropy = 1; sky.minFilter = THREE.LinearMipmapLinearFilter;
  return build(T, env, cl, rd, sky);
}

function build(T, envBuf, CL, RD, sky) {
  // image-based light from the same sky, turned so its sun lines up with the real one
  const src = new Uint16Array(envBuf), dat = new Uint16Array(src.length), row = 256 * 4; for (let y = 0; y < 128; y++) dat.set(src.subarray(y * row, (y + 1) * row), (127 - y) * row);
  const et = new THREE.DataTexture(dat, 256, 128, THREE.RGBAFormat, THREE.HalfFloatType); et.mapping = THREE.EquirectangularReflectionMapping; et.minFilter = et.magFilter = THREE.LinearFilter; et.needsUpdate = true;
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromEquirectangular(et).texture;
  const rot = (.63721 - .5) * 2 * Math.PI - Math.atan2(W.SUN.z, W.SUN.x); scene.environmentRotation.y = rot; scene.environmentIntensity = 1.3; scene.add(new THREE.HemisphereLight(0x9fb2c4, 0x8a7358, .8));

  const SHUTTER = 1 / 46;
  const csm = new CSM({ camera, parent: scene, cascades: HI ? 4 : 2, maxFar: HI ? 170 : 70, mode: 'custom', shadowMapSize: HI ? 2048 : 1024, lightDirection: W.SUN.clone().negate(), lightIntensity: 1, lightMargin: 60, lightFar: 420, shadowBias: -.00012,
    customSplitsCallback: (n, near, far, out) => { out.push(...(n === 4 ? [3.9, 14, 50] : [8]).map(x => x / far), 1); } });
  csm.fade = true; for (const l of csm.lights) { l.color.copy(S.SUN_COL); l.shadow.normalBias = .012; l.shadow.radius = 3; }
  const setup = (m, ext, key) => { csm.setupMaterial(m); const f = m.onBeforeCompile; m.onBeforeCompile = (sh, r) => { f.call(m, sh, r); ext && ext(sh); }; const id = Math.random().toString(36); m.customProgramCacheKey = () => id; return m; };

  scene.add(Object.assign(new THREE.Mesh(new THREE.SphereGeometry(100, 48, 32), S.skyMat(sky, rot)), { frustumCulled: false, renderOrder: -1 }));
  const sea = new THREE.Mesh(new THREE.CircleGeometry(21000, 96).rotateX(-Math.PI / 2), S.seaMat(T.ocean, sky)); sea.material.uniforms.r.value = rot; scene.add(sea);

  // ---- ribbons that follow the road ----
  const ribbon = (us, s0, s1, ds, hf) => { const ns = Math.round((s1 - s0) / ds) + 1, nu = us.length, P = new Float32Array(ns * nu * 3), U = new Float32Array(ns * nu * 2), I = [], v = new THREE.Vector3();
    for (let i = 0; i < ns; i++) for (let j = 0; j < nu; j++) { const s = s0 + i * ds, k = i * nu + j; W.onRoad(s, us[j], hf(s, us[j]), v); P.set([v.x, v.y, v.z], k * 3); U.set([s, us[j]], k * 2); if (i < ns - 1 && j < nu - 1) I.push(k, k + 1, k + nu, k + 1, k + nu + 1, k + nu); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('su', new THREE.BufferAttribute(U, 2)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals(); return g; };
  const road = new THREE.Mesh(ribbon([-4.05, -3, -1.5, 0, 1.5, 3, 4.05], -75, 330, 1, (s, u) => -.0022 * u * u + .008 * (W.noise(s * .3, u) - .5)), setup(new THREE.MeshStandardMaterial({ map: T.asphalt, normalMap: T.asphaltN, roughness: .8 }), sh => S.roadShader(sh, T)));
  road.receiveShadow = true; scene.add(road);
  const gm = setup(new THREE.MeshStandardMaterial({ map: T.dry, normalMap: T.dryN, roughness: 1 }), sh => S.groundShader(sh, T)), lat = a => [...a].sort((x, y) => x - y);
  const L = [], R = []; for (let d = 0; d < 1; d += .035) { L.push(-3.9 - Math.pow(d, 2.2) * 120); R.push(3.9 + Math.pow(d, 2.2) * 62); }
  for (const us of [lat(L), lat(R)]) { const m = new THREE.Mesh(ribbon(us, -75, 330, .75, (s, u) => W.groundH(s, u) - .0022 * 16 - .012), gm); m.receiveShadow = m.castShadow = true; scene.add(m); }

  const lod = [], tufts = [];           // detail follows the camera
  // ---- photoscanned cliff ----
  const cg = t => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(CL.pos(t + '_P'), 3)); g.setAttribute('normal', new THREE.BufferAttribute(CL.get(t + '_N'), 3, true)); const u = CL.get(t + '_U').slice(); for (let i = 1; i < u.length; i += 2) u[i] = 1 - u[i]; g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); g.setIndex(new THREE.BufferAttribute(CL.get(t + '_I'), 1)); return g; };
  const chi = cg('hi'), clo = cg('lo'), cm = setup(new THREE.MeshStandardMaterial({ map: T.cliff, normalMap: T.cliffN, roughnessMap: T.cliffArm, aoMap: T.cliffArm, roughness: 1, color: 0xe6dccf, side: THREE.DoubleSide }), sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n varying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vW=(modelMatrix*vec4(position,1.)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec3 vW; ${S.NOISE}`).replace('#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb*=1.05+1.0*fb(vW.xz*.35+vW.y*.5); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.20,.17,.09),.55*smoothstep(.52,.68,fb(vW.xz*1.1+vW.y)));'); });
  for (const [s, u, k, mir, sink, turn] of W.CLIFFS) { const m = new THREE.Mesh(HI ? chi : clo, cm); W.onRoad(s, u, sink, m.position); m.rotation.y = -W.heading(s) - Math.PI / 2 + turn; m.scale.set(mir ? -k : k, k, k); m.castShadow = m.receiveShadow = true; scene.add(m); lod.push(m); }
  // loose rock on the verges
  { const r = W.rng(5), g = new THREE.IcosahedronGeometry(1, 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), n = .62 + .75 * W.fbm(x * 1.6 + z * .7 + 9, y * 1.6 + z * 1.1 + 4, 4); p.setXYZ(i, x * n, y * n * .72, z * n); } g.computeVertexNormals();
    const m = setup(new THREE.MeshStandardMaterial({ roughness: .95, color: 0xffffff }), sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n varying vec3 vO;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vO=position*3.+instanceMatrix[3].xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec3 vO; ${S.NOISE}`).replace('#include <map_fragment>', 'float q=fb(vO.xy*1.7+vO.z); diffuseColor.rgb=mix(vec3(.13,.10,.08),vec3(.33,.265,.21),q)*(.7+.6*fb(vO.zy*7.));'); });
    const n = 260, im = new THREE.InstancedMesh(g, m, n), o = new THREE.Object3D(); for (let i = 0; i < n; i++) { const s = -40 + r() * 300, rt = r() < .6, u = rt ? 4.5 + r() * r() * 9 : -(4.7 + r() * r() * 9), k = .05 + .32 * Math.pow(r(), 4) * (Math.abs(u) > 5.4 ? 2.2 : .8); W.onRoad(s, u, W.groundH(s, u) - .05 + k * .15, o.position); o.rotation.set(r() * 6, r() * 6, r() * 6); o.scale.setScalar(k); o.updateMatrix(); im.setMatrixAt(i, o.matrix); }
    im.castShadow = im.receiveShadow = true; im.frustumCulled = false; scene.add(im); }

  // ---- dry coastal grass: tapered curved blades in tussocks ----
  const wind = { value: 0 };
  { const r = W.rng(11), blades = HI ? 40 : 24, seg = 4, P = [], N = [], C = [], I = [];
    for (let b = 0; b < blades; b++) { const a = r() * 6.283, lean = .15 + r() * 1.0, len = .34 + r() * .62, w = .0045 + r() * .004, x0 = Math.cos(a) * r() * .13, z0 = Math.sin(a) * r() * .13, tn = r(), head = r() < .22 && HI, base = P.length / 3, ca = Math.cos(a), sa = Math.sin(a);
      for (let i = 0; i <= seg; i++) { const t = i / seg, out = lean * len * t * t * .75, y = len * (t - .28 * lean * t * t), ww = w * (1 - t * .86) * (head && i >= seg - 1 ? 2.2 : 1); for (const sd of [-1, 1]) { P.push(x0 + ca * out - sa * ww * sd, y, z0 + sa * out + ca * ww * sd); N.push(ca * .35 - sa * sd * .5, .75, sa * .35 + ca * sd * .5); C.push(t, tn, head ? 1 : 0); } if (i < seg) { const k = base + i * 2; I.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('gc', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I);
    const sway = sh => { sh.uniforms.wt = wind; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n uniform float wt; attribute vec3 gc; varying vec3 vG; varying vec2 vI;').replace('#include <begin_vertex>', `#include <begin_vertex>\n vG=gc; vI=instanceMatrix[3].xz; { float ph=dot(vI,vec2(.35,.21)); float g=.5+.5*sin(wt*2.3+ph)+.35*sin(wt*6.1+ph*3.+gc.y*6.); float k=gc.x*gc.x; transformed.x+=k*(.05+.10*g); transformed.z+=k*.05*sin(wt*4.7+gc.y*20.+ph); transformed.y-=k*.03*g; }`); };
    const m = setup(new THREE.MeshStandardMaterial({ roughness: .72, side: THREE.DoubleSide }), sh => { sway(sh); S.translucent(sh, .75, 'vec3(1.,.86,.52)');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec3 vG; varying vec2 vI; ${S.NOISE}`).replace('#include <map_fragment>', `float gv=fb(vI*.23); vec3 st=mix(vec3(.36,.255,.10),vec3(.52,.40,.20),vG.y); st=mix(st,vec3(.17,.19,.065),smoothstep(.50,.66,gv)*.75*(1.-vG.x*.5)); st=mix(st*.30,st,smoothstep(0.,.55,vG.x)); diffuseColor.rgb=mix(st,vec3(.50,.37,.19),vG.z*smoothstep(.6,.9,vG.x));`).replace('#include <normal_fragment_begin>', 'float faceDirection=1.; vec3 normal=normalize(vNormal); vec3 nonPerturbedNormal=normal;'); });
    const spots = [], q = W.rng(23), dens = HI ? 5200 : 1700; for (let i = 0; i < dens * 3 && spots.length < dens; i++) { const s = -25 + q() * 265, left = q() < .62, e = q(), u = left ? -(4.75 + e * e * 11) : 4.9 + e * e * 13, c = W.fbm(s * .22, u * .4, 3); if (c < .36 || (Math.abs(u) < 5.3 && q() < .55)) continue; spots.push([s, u, .55 + q() * .75 + (c - .4)]); }
    // split along the road so off-screen stretches are skipped
    const bins = new Map(); for (const p of spots) { const k = Math.floor(p[0] / 22); (bins.get(k) || bins.set(k, []).get(k)).push(p); }
    const o = new THREE.Object3D(); for (const [k, a] of bins) { const im = new THREE.InstancedMesh(g, m, a.length); a.forEach(([s, u, z], i) => { W.onRoad(s, u, W.groundH(s, u) - .06, o.position); o.rotation.set(0, q() * 6.28, 0); o.scale.set(z * 1.1, z * (.7 + q() * .5), z * 1.1); o.updateMatrix(); im.setMatrixAt(i, o.matrix); });
      im.computeBoundingSphere(); im.castShadow = im.receiveShadow = true; const dm = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }); dm.onBeforeCompile = sway; im.customDepthMaterial = dm; scene.add(im); tufts.push(im); } }

  // ---- headlands across the bay ----
  { const m = setup(new THREE.MeshStandardMaterial({ roughness: 1 }), sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n varying vec3 vW; varying vec3 vN2;').replace('#include <begin_vertex>', '#include <begin_vertex>\n vW=(modelMatrix*vec4(position,1.)).xyz; vN2=normal;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\n varying vec3 vW,vN2; ${S.NOISE}`).replace('#include <map_fragment>', 'float n=fb(vW.xz*.02); float st=smoothstep(.80,.55,normalize(vN2).y); diffuseColor.rgb=mix(mix(vec3(.16,.13,.06),vec3(.07,.085,.04),smoothstep(.4,.6,n)),vec3(.20,.16,.125)*(.6+.8*fb(vec2(vW.x+vW.z,vW.y*3.)*.05)),st);'); });
    const a0 = Math.atan2(W.SUN.x, -W.SUN.z), c0 = W.onRoad(90, 0); for (const [da, dist, len, wid, h, tw, seed] of [[.20, 1500, 1100, 420, 170, .5, 1], [.36, 2700, 2300, 800, 330, .3, 2], [.10, 5200, 2600, 900, 300, 1.2, 3], [.62, 1000, 900, 420, 150, .1, 4], [-1.25, 6800, 4200, 1200, 420, 1.0, 5]]) {
      const nx = 150, nz = 60, g = new THREE.PlaneGeometry(len, wid, nx, nz).rotateX(-Math.PI / 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i) / len * 2, z = p.getZ(i) / wid * 2, e = Math.max(0, 1 - Math.pow(Math.abs(x), 2.4)) * (1 - Math.pow(Math.abs(z), 2)), n = W.fbm(p.getX(i) / 190 + seed * 13, p.getZ(i) / 190 + seed * 5, 6), rg = 1 - Math.abs(2 * W.fbm(p.getX(i) / 330 + seed * 3, p.getZ(i) / 260, 4) - .95); p.setY(i, h * (Math.pow(e, .55) * (.25 + .85 * n + .35 * rg) - .16)); } g.computeVertexNormals();
      const o = new THREE.Mesh(g, m), a = a0 + da; o.position.set(c0.x + Math.sin(a) * dist, 0, c0.z - Math.cos(a) * dist); o.rotation.y = -a + tw; scene.add(o); } }

  // ---- rider ----
  const rider = buildRider(RD, T, setup), hold = new THREE.Group(), basis = new THREE.Matrix4(), fw = new THREE.Vector3(), rt = new THREE.Vector3(), nu = new THREE.Vector3(), yawQ = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0); hold.add(rider.root); scene.add(hold);
  const poseRider = t => { const s = W.dist(t), u = W.riderU(t), a = W.heading(s) + (W.riderU(t + .05) - W.riderU(t - .05)) / (W.dist(t + .05) - W.dist(t - .05)); W.onRoad(s, u, -.0022 * u * u + .001, hold.position); fw.set(Math.sin(a), -.055, -Math.cos(a)).normalize(); rt.set(Math.cos(a), 0, Math.sin(a)); nu.crossVectors(rt, fw); basis.makeBasis(rt, nu, fw.clone().negate()); hold.quaternion.setFromRotationMatrix(basis).multiply(yawQ.setFromAxisAngle(Y, W.boardYaw(t)));
    let roll = (s / .0355); rider.pose(t, roll); S.smear.near.value.set(hold.position.x, hold.position.y, hold.position.z, blurOn ? 1 : 0); S.smear.len.value = blurOn ? W.speed(t) * SHUTTER : 1e-4; };

  // rubber left on the road: known in advance because the ride is deterministic
  const marks = []; { const m = new THREE.MeshBasicMaterial({ color: 0, transparent: true, opacity: 1, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, fog: false }); m.vertexColors = true; m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', 'gl_FragColor=vec4(vec3(.012),vColor.r);'); };
    const bp = new THREE.Vector3(), q0 = new THREE.Vector3(); for (const wx of [-.34, .34]) for (const wz of [-.115, .115]) { const P = [], C = [], I = [], TT = []; for (let i = 0; i <= 260; i++) { const t = 2.05 + i * .0185, s = W.dist(t), u = W.riderU(t), y = W.boardYaw(t), k = W.slideAmt(t); const du = wx * Math.cos(y) + wz * Math.sin(y), dsv = wx * Math.sin(y) - wz * Math.cos(y); for (const sd of [-1, 1]) { W.onRoad(s + dsv, u + du + sd * .021, .006 - .0022 * u * u, bp); P.push(bp.x, bp.y, bp.z); const c = (.05 + .14 * k) * smoothK(k) * (.6 + .4 * W.noise(i * .4, wx * 9 + wz * 20)); C.push(c, c, c); } TT.push(t); if (i < 260) { const j = i * 2; I.push(j, j + 1, j + 2, j + 1, j + 3, j + 2); } }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = 1; scene.add(o); marks.push(g); } }
  function smoothK(k) { return W.smooth(.25, .7, k); }
  // dust torn off the road, lit from behind
  const DN = 160, dust = (() => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const a = new THREE.InstancedBufferAttribute(new Float32Array(DN * 4), 4), b = new THREE.InstancedBufferAttribute(new Float32Array(DN * 2), 2); g.setAttribute('ip', a); g.setAttribute('ib', b); g.instanceCount = DN;
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, vertexShader: 'attribute vec4 ip; attribute vec2 ib; varying vec2 p; varying vec2 b; void main(){ p=position.xy; b=ib; vec4 q=viewMatrix*vec4(ip.xyz,1.); q.xy+=position.xy*ip.w; gl_Position=projectionMatrix*q; }', fragmentShader: `varying vec2 p,b; ${S.NOISE} void main(){ float r=length(p); float a=smoothstep(1.,.0,r)*smoothstep(.22,.75,fb(p*2.1+b.y*31.))*1.5*b.x; gl_FragColor=vec4(vec3(1.05,.86,.62)*a,a); }` });
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.renderOrder = 3; scene.add(o); return { a, b }; })();
  const dr = Array.from({ length: DN }, (_, i) => { const r = W.rng(i + 77); return [r(), r(), r(), r(), r()]; });
  const poseDust = t => { const v = new THREE.Vector3(); for (let i = 0; i < DN; i++) { const [a, b, c, d, e] = dr[i], life = .55 + .5 * a, born = t - ((t / life + b) % 1) * life, age = t - born, k = W.slideAmt(born), s = W.dist(born), y = W.boardYaw(born), hand = i % 5 === 0, lx = hand ? .93 : (c < .5 ? -.34 : .34), lz = hand ? -.33 : (d - .5) * .25; const du = lx * Math.cos(y) + lz * Math.sin(y), dv = lx * Math.sin(y) - lz * Math.cos(y);
    W.onRoad(s + dv + W.speed(born) * .55 * (1 - Math.exp(-age * 2.2)) / 2.2, W.riderU(born) + du + (d - .5) * .7 * age, .03 + age * (.12 + .28 * e), v); dust.a.setXYZW(i, v.x, v.y, v.z, (hand ? .05 : .09) + age * (.75 + .5 * c)); dust.b.setXY(i, k > .5 ? .034 * (k - .5) * 2 * Math.pow(1 - age / life, 1.6) * Math.min(1, age * 18) * (hand ? .6 : 1) : 0, a + e); } dust.a.needsUpdate = dust.b.needsUpdate = true; };

  // ---- frame ------------------------------------------------------------------
  let rtS, rtB, bloom, blurOn = !Q.has('noblur'), w = 0, h = 0; const fsq = new FullScreenQuad(), prevCam = camera.clone(), size = new THREE.Vector2(), VP = new THREE.Matrix4();
  let scale = 1; function resize() { const cw = innerWidth, ch = innerHeight, cap = +Q.get('px') || (HI ? 1440 : 900); let pr = Math.min(devicePixelRatio || 1, 2); pr = Math.min(pr, Math.sqrt(cap * cap * 16 / 9 / (cw * ch))) * scale; renderer.setPixelRatio(pr); renderer.setSize(cw, ch, false); renderer.getDrawingBufferSize(size); if (size.x === w && size.y === h) return; w = size.x; h = size.y;
    camera.aspect = w / h; const base = 2 * Math.atan(Math.tan(37 * Math.PI / 180) * 9 / 16) * 180 / Math.PI; camera.fov = camera.aspect > 1.2 ? base : Math.min(74, 2 * Math.atan(Math.tan(27 * Math.PI / 180) / camera.aspect) * 180 / Math.PI); camera.updateProjectionMatrix(); csm.updateFrustums();
    rtS?.dispose(); rtS?.depthTexture.dispose(); rtB?.dispose(); bloom?.dispose(); rtS = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: HI ? 4 : 2 }); rtS.depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); rtB = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType }); bloom = new UnrealBloomPass(new THREE.Vector2(w, h), .10, .7, 1.6);
    S.blurMat.uniforms.res.value.set(w, h); S.finalMat.uniforms.res.value.set(w, h); }
  const sp = new THREE.Vector3();
  function draw(t, real) {
    const fade = Math.max(W.smooth(.18, 0, t), W.smooth(W.LOOP - .22, W.LOOP, t)); wind.value = real; sea.material.uniforms.t.value = real; poseRider(t); poseDust(t); for (const g of marks) g.setDrawRange(0, Math.max(0, Math.min(260, Math.floor((t - 2.05) / .0185))) * 6);
    W.placeCamera(prevCam, t - SHUTTER, orbit); W.placeCamera(camera, t, orbit); sea.position.set(camera.position.x, 0, camera.position.z); csm.update();
    for (const m of lod) m.geometry = HI && m.position.distanceTo(camera.position) < 42 ? chi : clo;
    for (const g of tufts) { const d = g.boundingSphere.center.distanceTo(camera.position) - g.boundingSphere.radius; g.castShadow = d < 22; g.count = Math.ceil(g.instanceMatrix.count * (d < 25 ? 1 : d < 70 ? .75 : .5)); }
    renderer.setRenderTarget(rtS); renderer.clear(); renderer.render(scene, camera);
    prevCam.projectionMatrix.copy(camera.projectionMatrix); const B = S.blurMat.uniforms; VP.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); B.inv.value.copy(VP).invert(); B.prev.value.multiplyMatrices(prevCam.projectionMatrix, prevCam.matrixWorldInverse); B.c.value = rtS.texture; B.d.value = rtS.depthTexture; B.amt.value = blurOn ? 1 : 0;
    renderer.setRenderTarget(rtB); fsq.material = S.blurMat; fsq.render(renderer); bloom.render(renderer, null, rtB);
    const F = S.finalMat.uniforms; F.c.value = rtB.texture; F.t.value = real; F.fade.value = Q.has('t') ? 0 : fade; F.exposure.value = (+Q.get('ev') || 1) * (1.42 - .42 * W.smooth(2.7, 3.8, t));   // the eye settles as we leave the shade
    sp.copy(camera.position).addScaledVector(W.SUN, 1000).project(camera); F.sun.value.set(sp.x * .5 + .5, sp.y * .5 + .5, sp.z < 1 ? W.smooth(1.7, .8, Math.max(Math.abs(sp.x), Math.abs(sp.y))) : 0);
    renderer.setRenderTarget(null); fsq.material = S.finalMat; fsq.render(renderer);
  }
  addEventListener('resize', resize); resize(); return { draw, resize, scene, camera, rider, setBlur: v => blurOn = v, slower() { if (scale > .5) { scale *= .82; resize(); return true; } }, info: renderer.info };
}

// ---- playback and controls ------------------------------------------------------
let t = +(Q.get('t') ?? 0), real = t, rate = 1, playing = !Q.has('t'), last = 0;
const hud = () => { $('spd').textContent = Math.round(W.speed(t) * 3.6); };
boot().then(api => {
  window.__api = api; window.__orbit = orbit; window.__draw = (x, r = x) => { t = x; api.draw(x, r); hud(); };
  api.draw(t, real); hud(); document.body.classList.add('ready'); window.__ready = true;
  const btn = (id, f) => $(id).addEventListener('click', f), sync = () => { $('play').textContent = playing ? '一時停止' : '再生'; $('slow').setAttribute('aria-pressed', rate < 1); };
  btn('play', () => { playing = !playing; sync(); }); btn('slow', () => { rate = rate < 1 ? 1 : .2; sync(); }); btn('still', () => { t = W.REF_T; playing = false; orbit.a = orbit.e = 0; orbit.z = 1; sync(); }); btn('view', () => { orbit.a = orbit.e = 0; orbit.z = 1; }); sync();
  addEventListener('keydown', e => { if (e.code === 'Space' && e.target.tagName !== 'BUTTON') { playing = !playing; sync(); e.preventDefault(); } });
  const pts = new Map(), c = $('c'); let pd = 0; c.addEventListener('pointerdown', e => { pts.set(e.pointerId, [e.clientX, e.clientY]); c.setPointerCapture(e.pointerId); }); const upf = e => { pts.delete(e.pointerId); pd = 0; }; c.addEventListener('pointerup', upf); c.addEventListener('pointercancel', upf);
  c.addEventListener('pointermove', e => { const p = pts.get(e.pointerId); if (!p) return; if (pts.size === 1) { orbit.a -= (e.clientX - p[0]) * .006; orbit.e = Math.max(-1, Math.min(1.2, orbit.e + (e.clientY - p[1]) * .005)); } p[0] = e.clientX; p[1] = e.clientY; if (pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pd) orbit.z = Math.max(.45, Math.min(2.2, orbit.z * pd / d)); pd = d; } });
  c.addEventListener('wheel', e => { orbit.z = Math.max(.45, Math.min(2.2, orbit.z * Math.exp(e.deltaY * .001))); e.preventDefault(); }, { passive: false });
  if (Q.has('hold')) return;
  let acc = 0, cnt = 0;     // drop the resolution when the device can't keep up
  requestAnimationFrame(function loop(n) { if (last && n - last < 500) { acc += n - last; if (++cnt === 45) { if (acc / cnt > 24) api.slower(); acc = cnt = 0; } } const dt = Math.min(.1, (n - (last || n)) / 1000); last = n; real += dt * (playing ? rate : .35); if (playing) { t += dt * rate; if (t >= W.LOOP) t -= W.LOOP; } api.draw(t, real); hud(); requestAnimationFrame(loop); });
}).catch(e => { console.error(e); say('読み込めませんでした。ページを開き直してください。'); });
