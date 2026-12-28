// The stretch of road, everything around it, and where things are at time t.
import * as THREE from 'three';

export const LOOP = 8;                    // seconds
export const REF_T = 3.95;                // the still the scene is graded against
export const LANE = 1.55;                 // rider's distance right of the centre line
export const SUN_EL = 12.88 * Math.PI / 180;
const SLOPE = 0.055, TOP = 34;

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const ease = x => { x = clamp(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); };
export const slideAmt = t => ease((t - 1.9) / 1.0) * (1 - ease((t - 5.9) / 1.1));

// ---- road centre line -------------------------------------------------------
const DS = 0.5, S0 = -80, N = 1400;
const curv = s => (1 / 72) * smooth(38, 62, s) * (1 - smooth(142, 166, s)) - (1 / 95) * smooth(172, 200, s) * (1 - smooth(262, 300, s));
const px = new Float64Array(N), pz = new Float64Array(N), ph = new Float64Array(N);
{ let h = 0, x = 0, z = -S0; for (let i = 0; i < N; i++) { px[i] = x; pz[i] = z; ph[i] = h; h += curv(S0 + i * DS + DS / 2) * DS; x += Math.sin(h) * DS; z -= Math.cos(h) * DS; } }
const at = (a, s) => { const f = clamp((s - S0) / DS, 0, N - 1.001), i = f | 0; return a[i] + (a[i + 1] - a[i]) * (f - i); };
export const heading = s => at(ph, s);
export const roadY = s => TOP - SLOPE * s;
export function onRoad(s, u, h = 0, out = new THREE.Vector3()) {
  const a = heading(s); return out.set(at(px, s) + Math.cos(a) * u, roadY(s) + h, at(pz, s) + Math.sin(a) * u);
}
// speed (m/s) and distance: scrubs speed while sliding, then picks it up again
const vel = t => 23.2 - 6.2 * slideAmt(t - .35) + .35 * Math.sin(2 * Math.PI * t / LOOP);
const ST = []; { let s = -23; for (let i = 0; i <= 3000; i++) { ST.push(s); s += vel((i + .5) / 300 - 1) / 300; } }
export const dist = t => { const f = clamp((t + 1) * 300, 0, 2999), i = f | 0; return ST[i] + (ST[i + 1] - ST[i]) * (f - i); };
export const speed = vel;
export const boardYaw = t => (88 + (12 - 88) * slideAmt(t)) * Math.PI / 180;
export const riderU = t => LANE - .35 * Math.sin(2 * Math.PI * t / LOOP) + .35 * slideAmt(t);

// sun sits a little right of straight ahead when the still is taken
const sunAz = heading(dist(REF_T)) + 20 * Math.PI / 180;
export const SUN = new THREE.Vector3(Math.sin(sunAz) * Math.cos(SUN_EL), Math.sin(SUN_EL), -Math.cos(sunAz) * Math.cos(SUN_EL));

// ---- noise ------------------------------------------------------------------
const hash = (x, y) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967295; };
export const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b);
  return (hash(i, j) * (1 - u) + hash(i + 1, j) * u) * (1 - v) + (hash(i, j + 1) * (1 - u) + hash(i + 1, j + 1) * u) * v; };
export const fbm = (x, y, o = 4) => { let a = .5, s = 0; while (o--) { s += a * noise(x, y); x = x * 2.03 + 17; y = y * 2.03 + 9; a *= .5; } return s; };
export function rng(seed) { return () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// ---- ground height beside the road, relative to the road surface -------------
const hillTop = s => 1.5 + 5.0 * Math.max(smooth(-60, -48, s) * (1 - smooth(14, 22, s)), smooth(43, 50, s) * (1 - smooth(88, 101, s)));
export function groundH(s, u) {
  const n = fbm(s * .12 + 40, u * .12 + 7) - .47, f = fbm(s * .7, u * .7 + 50, 3) - .44;
  if (u < 0) { const d = -u - 3.9; if (d < 0) return -.03;
    const berm = .28 * smooth(.5, 1.6, d) * (1 - smooth(2.2, 4.5, d)), fall = Math.max(0, d - 2.6);
    return -.03 + berm + f * .16 * smooth(.2, 1.4, d) - Math.min(42, Math.pow(fall, 1.28) * .62) + n * 3.5 * smooth(5, 18, d); }
  const d = u - 3.9; if (d < 0) return -.03;
  const t = hillTop(s), back = 1 - .8 * smooth(38, 72, d);
  return -.03 + f * .14 * smooth(.2, 1.2, d) + (t * smooth(1.5, 7.5, d) + n * 2.2 * smooth(3, 14, d) + Math.max(0, d - 8) * .10) * back - Math.max(0, d - 40) * .25;
}
export const CLIFFS = [ // s, lateral, scale, mirrored, sink, turn
  [-36, 6.4, 1.15, 0, -.5, 0], [-20, 6.0, 1.05, 1, -.5, .05], [-3, 6.5, 1.2, 0, -.6, -.04], [9, 6.9, .92, 1, -.4, -.12],
  [54, 6.8, 1.0, 1, -.5, .1], [69, 6.1, 1.18, 0, -.7, 0], [82, 6.5, .95, 1, -1.5, -.06], [92, 8.6, .72, 0, -1.9, -.42], [45, 8.4, .8, 0, -1.8, .4], [62, 10.5, 1.25, 0, -1.2, .06], [-14, 10.5, 1.25, 1, -1.2, 0],
];

// ---- camera -----------------------------------------------------------------
const v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), up = new THREE.Vector3();
export function placeCamera(cam, t, orbit) {
  const k = slideAmt(t - .28), s = dist(t), w = 2 * Math.PI * t / LOOP;
  const back = 2.75 - .70 * k, h = 1.32 - .22 * k, side = riderU(t - .22) - .06 - .16 * k;
  const buzz = a => Math.sin(w * 37 + a) * .004 + Math.sin(w * 61 + a * 2) * .0025;
  onRoad(s - back, side + .03 * Math.sin(w * 3) + buzz(1), h + .02 * Math.sin(w * 2) + buzz(2), v1);
  onRoad(s + 2.2, riderU(t) + .10 + .30 * k, .62 - .24 * k + buzz(3), v2);
  let roll = -.035 * k - .012 * Math.sin(w);
  if (orbit && (orbit.a || orbit.e || orbit.z !== 1)) {
    const c = onRoad(s, riderU(t) + .3 * k, .55, new THREE.Vector3()), d = v1.clone().sub(c), r = Math.hypot(d.x, d.z), a = Math.atan2(d.x, d.z) + orbit.a;
    const e = clamp(Math.atan2(d.y, r) + orbit.e, .03, 1.3), R = d.length() * orbit.z; v1.set(c.x + Math.sin(a) * Math.cos(e) * R, c.y + Math.sin(e) * R, c.z + Math.cos(a) * Math.cos(e) * R);
    const m = Math.min(1, (Math.abs(orbit.a) + Math.abs(orbit.e)) * 2); v2.lerp(c, m); roll *= 1 - m; }
  cam.position.copy(v1); const f = v2.sub(v1).normalize(); up.set(0, 1, 0).applyAxisAngle(f, roll); cam.up.copy(up); cam.lookAt(v1.x + f.x, v1.y + f.y, v1.z + f.z); cam.updateMatrixWorld();
}
