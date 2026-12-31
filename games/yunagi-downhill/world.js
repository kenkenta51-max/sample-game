// The street: centre line, heights, junctions, and shared maths.
import * as THREE from 'three';
export const SUN_EL = 12.88 * Math.PI / 180, FINISH = 742, KERB = 5.4, FRONT = 8.4, JUNCTIONS = [75, 240, 395, 660], SIDE = 3.4, CORNER = 6;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
export { clamp };
const DS = .5, S0 = -60, N = 1960;
const arc = (s, a, b, c, d, R) => smooth(a, b, s) * (1 - smooth(c, d, s)) / R;
export const curv = s => arc(s, 125, 143, 170, 188, 55) - arc(s, 286, 300, 328, 342, 40) + arc(s, 438, 450, 468, 480, 27) - arc(s, 538, 553, 583, 598, 48);
export const slope = s => { if (s > 700) return .058 * (1 - smooth(735, 768, s)); let f = 1; for (const j of JUNCTIONS) f = Math.min(f, smooth(6, 26, Math.abs(s - j))); return .016 + .056 * f; };
const px = new Float64Array(N), pz = new Float64Array(N), ph = new Float64Array(N), py = new Float64Array(N);
{ let h = 0, x = 0, z = -S0, y = 0; for (let i = 0; i < N; i++) { const s = S0 + i * DS; px[i] = x; pz[i] = z; ph[i] = h; py[i] = y; h += curv(s + DS / 2) * DS; x += Math.sin(h) * DS; z -= Math.cos(h) * DS; y -= slope(s + DS / 2) * DS; } const y0 = 2.6 - py[N - 1]; for (let i = 0; i < N; i++) py[i] += y0; }
const at = (a, s) => { const f = clamp((s - S0) / DS, 0, N - 1.001), i = f | 0; return a[i] + (a[i + 1] - a[i]) * (f - i); };
export const heading = s => at(ph, s), roadY = s => at(py, s);
export function onRoad(s, u, h = 0, out = new THREE.Vector3()) { const a = heading(s); return out.set(at(px, s) + Math.cos(a) * u, roadY(s) + h, at(pz, s) + Math.sin(a) * u); }
export const crown = u => -.0022 * Math.min(u * u, 29);
// kerb and pavement height above the centre line
export const paveH = (s, u) => { const a = Math.abs(u); if (a < KERB) return crown(u); for (const j of JUNCTIONS) if (Math.abs(s - j) < SIDE) return crown(5.4); return .07 + .012 * (a - KERB); };
const sunAz = heading(690) + 6.5 * Math.PI / 180;
export const SUN = new THREE.Vector3(Math.sin(sunAz) * Math.cos(SUN_EL), Math.sin(SUN_EL), -Math.cos(sunAz) * Math.cos(SUN_EL));
const hash = (x, y) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967295; };
export const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b); return (hash(i, j) * (1 - u) + hash(i + 1, j) * u) * (1 - v) + (hash(i, j + 1) * (1 - u) + hash(i + 1, j + 1) * u) * v; };
export const fbm = (x, y, o = 4) => { let a = .5, s = 0; while (o--) { s += a * noise(x, y); x = x * 2.03 + 17; y = y * 2.03 + 9; a *= .5; } return s; };
export function rng(seed) { return () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
