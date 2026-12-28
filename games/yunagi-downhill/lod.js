// A lighter triangle list for things far away: vertices that fall in the same small cell share one point.
import * as THREE from 'three';
export function coarse(g, cell, part) {
  const p = g.attributes.position, c = part && g.attributes[part], n = p.count, map = new Map(), id = new Int32Array(n);
  for (let i = 0; i < n; i++) { const k = `${Math.round(p.getX(i) / cell)},${Math.round(p.getY(i) / cell)},${Math.round(p.getZ(i) / cell)},${c ? c.getX(i) : 0}`; let e = map.get(k); if (!e) map.set(k, e = { x: 0, y: 0, z: 0, n: 0, d: 9, i }); e.x += p.getX(i); e.y += p.getY(i); e.z += p.getZ(i); e.n++; id[i] = -1; e.k = k; (e.l || (e.l = [])).push(i); }
  for (const e of map.values()) { for (const i of e.l) { const d = Math.hypot(p.getX(i) - e.x / e.n, p.getY(i) - e.y / e.n, p.getZ(i) - e.z / e.n); if (d < e.d) { e.d = d; e.i = i; } } for (const i of e.l) id[i] = e.i; }
  const I = g.index, out = [], seen = new Set(), m = I ? I.count : n; for (let i = 0; i < m; i += 3) { const a = id[I ? I.getX(i) : i], b = id[I ? I.getX(i + 1) : i + 1], d = id[I ? I.getX(i + 2) : i + 2]; if (a === b || b === d || a === d) continue; const k = [a, b, d].sort((x, y) => x - y).join(); if (seen.has(k)) continue; seen.add(k); out.push(a, b, d); }
  g.setIndex(new THREE.BufferAttribute(n > 65535 ? new Uint32Array(out) : new Uint16Array(out), 1)); return g;
}
