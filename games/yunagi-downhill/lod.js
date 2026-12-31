// A lighter triangle list for things far away and for shadows: corners in the same small cell share one point.
export function coarseIndex(P, I, cell, part) {
  const n = P.length / 3, map = new Map(), id = new Uint32Array(n), E = [];
  for (let i = 0; i < n; i++) { const k = ((Math.round(P[i * 3] / cell) + 512) * 1024 + Math.round(P[i * 3 + 1] / cell) + 512) * 1024 * 16 + (Math.round(P[i * 3 + 2] / cell) + 512) * 16 + part(i); let e = map.get(k); if (e === undefined) { map.set(k, e = E.length); E.push([0, 0, 0, 0, 1e9, i]); } const q = E[e]; q[0] += P[i * 3]; q[1] += P[i * 3 + 1]; q[2] += P[i * 3 + 2]; q[3]++; id[i] = e; }
  for (let i = 0; i < n; i++) { const q = E[id[i]], d = (P[i * 3] - q[0] / q[3]) ** 2 + (P[i * 3 + 1] - q[1] / q[3]) ** 2 + (P[i * 3 + 2] - q[2] / q[3]) ** 2; if (d < q[4]) { q[4] = d; q[5] = i; } }
  const out = [], seen = new Set(), m = E.length; for (let i = 0; i < I.length; i += 3) { const a = id[I[i]], b = id[I[i + 1]], c = id[I[i + 2]]; if (a === b || b === c || a === c) continue; const x = Math.min(a, b, c), z = Math.max(a, b, c), k = (x * m + (a + b + c - x - z)) * m + z; if (seen.has(k)) continue; seen.add(k); out.push(E[a][5], E[b][5], E[c][5]); }
  return n > 65535 ? new Uint32Array(out) : new Uint16Array(out);
}
