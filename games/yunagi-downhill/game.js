// The ride itself: physics along the street, traffic, passers-by, scoring and an autopilot. No drawing here.
import * as W from './world.js';
import { TYPES, PAINTS } from './cars.js';
import { CLIP, STRIDE } from './people.js';
const { clamp, smooth, rng, JUNCTIONS, FINISH } = W, G = Math.PI;
export const TUNE = { vStart: 9, vMax: 20.5, vCruise: 18.2, vMin: 6, accel: 3.4, brake: 8, scrub: 2.1, driftFloor: 12.5, steer: 4.9, steerResp: 7, slip: .30, driftSlip: .10, near: .85, half: .32, lane: 1.65 };
const ease = x => { x = clamp(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10); };
export const slideAmt = t => t >= 8 ? 0 : ease((t - 1.9) / 1.0) * (1 - ease((t - 5.9) / 1.1)), carveAmt = t => t < 8 ? 0 : ease((t - 8.1) / .9) * (1 - ease((t - 10.9) / .95));
const ping = (x, L) => { x = x % (2 * L); return x < L ? x : 2 * L - x; };

// ---- traffic: every car is a function of time, so runs repeat exactly ----
const LANE = 1.7;
function makeTraffic() {
  const r = rng(17), cars = [], parked = [], side = [], pick = () => { const q = r(); return q < .27 ? 0 : q < .5 ? 1 : q < .66 ? 2 : q < .85 ? 3 : 4; }, col = () => PAINTS[r() * PAINTS.length | 0];
  let s = 108; for (let i = 0; i < 30; i++) { const type = i % 9 === 4 ? 5 : pick(); cars.push({ dir: -1, s, v: 9.2, type, col: type === 5 ? PAINTS[2] : col() }); s += 38 + r() * 46 + (type === 5 ? 10 : 0); }
  for (const [s0, v, ex, type] of [[62, 8.6, 1, 0], [150, 8.2, 2, 4], [232, 8.4, 2, 2], [300, 8.8, 3, 1], [372, 8.0, 3, 3], [452, 8.6, 3, 0], [-60, 8, 0, 1]]) cars.push({ dir: 1, s: s0, v, ex, type, col: col() });
  for (const sd of [-1, 1]) for (let q = -34; q < 728;) { const type = pick(), L = TYPES[type].L; const c = q + L / 2; q += L + .9 + r() * .8; if (JUNCTIONS.some(j => Math.abs(c - j) < 12) || (c > 432 && c < 502) || r() < .34) { if (r() < .3) q += 5; continue; } parked.push({ s: c, u: sd * (4.42 + r() * .08), dir: sd, type, col: col(), yaw: (r() - .5) * .03 }); }
  for (const j of JUNCTIONS) for (const sd of [-1, 1]) { side.push({ j, sd, away: true, type: pick(), col: col(), off: r() * 50 }, { j, sd, away: false, type: pick(), col: col(), off: 10 + r() * 45 }); for (let u = 20; u < 60; u += 6) if (r() < .6) side.push({ j, sd, park: u + r(), q: r() < .5 ? 1 : -1, type: pick(), col: col() }); }
  return { cars, parked, side };
}
export const TR = makeTraffic();
// where a moving car is: s,u for the rules; along/across of a junction when it is turning
export function carAt(c, t, o = {}) {
  let s = c.s + c.dir * c.v * t; o.s = s; o.u = c.dir * LANE; o.ang = c.dir > 0 ? 0 : G; o.j = null; o.quay = null; o.gone = false; o.brake = 0;
  if (c.dir > 0) { const j = JUNCTIONS[c.ex], q = s - (j - 6); if (q > -14) o.brake = 1; if (q > 0) { const a = Math.min(q / 4.3, G / 2), e = Math.max(0, q - 4.3 * G / 2); o.j = j; o.along = -6 + 4.3 * Math.sin(a); o.across = LANE + 4.3 * (1 - Math.cos(a)) + e; o.ang = a; o.s = j + o.along; o.u = o.across; if (o.across > 62) o.gone = true; } }
  else if (s > 767.5) { const q = s - 767.5, a = Math.min(q / 4, G / 2), e = Math.max(0, q - 4 * G / 2); o.quay = [4 * Math.sin(a), -LANE - 4 * (1 - Math.cos(a)) - e]; o.ang = G - a; if (e > 110) o.gone = true; } else if (s < -45) o.gone = true;
  return o;
}
// ---- people ----
function makePeople(town, seats) {
  const r = rng(29), walk = [], still = []; let id = 0;
  for (let i = 0; i < 190; i++) { const sd = r() < .5 ? -1 : 1, dir = r() < .5 ? -1 : 1; walk.push({ id: id++, sd, dir, u: 6.75 + r() * 1.05, s0: r() * 800, v: 1.05 + r() * .5, ph: r() }); if (r() < .3) { const w = walk[walk.length - 1]; walk.push({ ...w, id: id++, u: w.u > 7.2 ? w.u - .55 : w.u + .55, s0: w.s0 + .12, ph: r() }); } }
  for (const h of town.shops) { const q = r(); if (JUNCTIONS.some(j => Math.abs(h.s - j) < 8) || town.cafes.includes(h)) continue; if (q < .24) { const n = 2 + (r() < .4 ? 1 : 0), s = h.s + r() * 2 - 1, u = h.sd * 7.4; for (let k = 0; k < n; k++) { const a = k / n * 6.28 + r(); still.push({ id: id++, s: s + Math.cos(a) * .48, u: u + Math.sin(a) * .48, yaw: a, clip: k === 0 ? CLIP.chat : CLIP.stand, ph: r(), rate: .22 + r() * .1 }); } } else if (q < .44) still.push({ id: id++, s: h.s + r() * 3 - 1.5, u: h.sd * (r() < .5 ? 8.05 : 6.3), yaw: h.sd > 0 ? -G / 2 : G / 2, clip: r() < .6 ? CLIP.phone : CLIP.stand, ph: r(), rate: .2 }); }
  for (const [s, u, yaw, n] of seats) still.push({ id: id++, s, u, yaw: yaw + G / 2 * 0, sit: true, clip: n % 3 === 0 ? CLIP.sit : CLIP.sit, ph: r(), rate: .15 + r() * .1 });
  const cross = []; for (const [i, j] of JUNCTIONS.entries()) for (let k = 0; k < 4; k++) cross.push({ id: id++, s: j + (k % 2 ? 4.7 : -4.7) + r() * .7 - .35, dir: k < 2 ? 1 : -1, wait: r() * 3, sp: 1.3 + r() * .25, off: .3 + (k > 1 ? .5 : 0) });
  const sideW = []; for (const j of JUNCTIONS) for (const sd of [-1, 1]) for (let k = 0; k < 5; k++) sideW.push({ id: id++, j, sd, q: r() < .5 ? -1 : 1, dir: r() < .5 ? -1 : 1, o: r() * 50, v: 1.1 + r() * .4 });
  return { walk, still, cross, sideW };
}

export class Ride {
  constructor(town, seats) { this.P = makePeople(town, seats); this.reset(); }
  reset() {
    Object.assign(this, { t: 0, s: -14, u: TUNE.lane, v: TUNE.vStart, vu: 0, drift: 0, steer: 0, score: 0, combo: 1, comboT: 0, top: 0, done: false, tEnd: 0, spin: 0, spinDir: 1, safe: 0, hits: 0, passed: new Set(), nearSet: new Map(), driftT: 0, shake: 0, roll: 0, events: [], sound: [], camU: TUNE.lane, camK: 0, shade: 0, lean: 0, autoU: TUNE.lane });
    this.an = { mode: 'C', t: .35, from: .35, x: 1, clock: 0, h: 0, yaw: 88 }; this.cr = this.P.cross.map(c => ({ p: 0, dir: c.dir, wait: c.wait })); }
  say(txt, pts, k = 1) { this.score += Math.round(pts * k); this.events.push([txt, Math.round(pts * k), k]); }
  bump() { this.combo = Math.min(5, this.combo + 1); this.comboT = 3.2; }
  step(dt, inp) {
    if (this.auto) inp = this.pilot(); this.t += dt; const T = TUNE, k = W.curv(this.s);
    const st = this.done || this.spin > 0 ? 0 : clamp(inp.steer || 0, -1, 1); this.steer += (st - this.steer) * Math.min(1, dt * 9);
    // drifting needs a direction; it lets go when released or too slow
    let want = 0; if (!this.done && !this.spin && inp.drift && this.v > 9) want = this.drift || (Math.abs(st) > .25 ? Math.sign(st) : Math.abs(k) > .008 ? Math.sign(k) : 0); if (want && !this.drift) this.sound.push('slide'); this.drift = want;
    const target = this.done ? 0 : T.vCruise + 60 * (W.slope(this.s) - .05); if (this.spin > 0) { this.spin -= dt; this.v += (5 - this.v) * Math.min(1, dt * 3.2); if (this.spin <= 0) { this.spin = 0; this.safe = 1.6; } }
    else if (this.done) this.v = Math.max(0, this.v - dt * (this.v > 6 ? 10 : 5)); else if (inp.brake) this.v = Math.max(T.vMin, this.v - T.brake * dt); else if (this.drift) this.v += (this.v > T.driftFloor ? -T.scrub : .6) * dt; else this.v += clamp((target - this.v) * .7, -1.5, T.accel) * dt;
    this.v = Math.min(this.v, T.vMax); this.top = Math.max(this.top, this.v); this.safe = Math.max(0, this.safe - dt);
    const grip = this.drift ? (this.drift === Math.sign(k) ? T.driftSlip : T.slip * 1.3) : T.slip, out = -k * this.v * this.v * grip, tv = (this.steer * T.steer * (this.drift ? 1.0 : .92) + (this.drift ? this.drift * .9 : 0)) * smooth(2, 9, this.v) + out; this.vu += (tv - this.vu) * Math.min(1, dt * T.steerResp); this.u += this.vu * dt; if (this.spin > .5) this.u += (this.spinTo - this.u) * Math.min(1, dt * 14);
    if (Math.abs(this.u) > 5.0) { this.u = Math.sign(this.u) * 5.0; if (this.v > 11) this.v -= 9 * dt; this.vu *= -.2; this.shake = Math.max(this.shake, .25); if (!this.scr) this.sound.push('kerb'); this.scr = true; } else this.scr = false;
    this.s += this.v * dt / Math.max(.6, 1 - this.u * k); this.roll += this.v * dt; this.shake = Math.max(0, this.shake - dt * 1.6);
    if (!this.done && this.s >= FINISH) { this.done = true; this.tEnd = this.t; this.sound.push('finish'); }
    // ---- what the rider meets ----
    if (!this.done) { const o = {}; const meet = (key, s, u, L, w, vs, moving) => { const ds = s - this.s, du = Math.abs(u - this.u), arm = this.drift && Math.sign(u - this.u) === this.drift ? .34 * Math.max(this.an.R || 0, this.an.L || 0) : 0, gap = du - w / 2 - T.half - arm; if (Math.abs(ds) < L / 2 + .45 && gap < 0 && !this.spin && !this.safe) { this.spin = 1.25; this.spinDir = this.u < u ? -1 : 1; { const side = d => u + d * (w / 2 + 1.15); if (Math.abs(side(this.spinDir)) > 2.9 && vs >= 0 && ds > 0) this.spinDir *= -1; this.spinTo = clamp(side(this.spinDir), -3, 3); } this.vu = 0; if (ds > 0) { this.v = Math.min(this.v, Math.max(3, vs)); if (Math.abs(ds) > L / 2) this.s -= .5; } this.combo = 1; this.hits++; this.drift = 0; this.shake = 1; this.sound.push('hit'); this.events.push(['ぶつかった!', 0, 0]); return; }
        if (Math.abs(ds) < L / 2 + .3 && gap >= 0 && gap < (vs ? T.near : .5) && moving && this.v > 12 && !this.safe) this.nearSet.set(key, Math.min(gap, this.nearSet.get(key) ?? 9)); else if (this.nearSet.has(key) && ds < -L / 2) { const g = this.nearSet.get(key); this.nearSet.delete(key); if (!this.spin) { this.say('すれすれ!', !vs ? 150 : g < .35 ? 500 : 300, this.combo); if (vs) this.bump(); this.sound.push('near'); } } };
      TR.cars.forEach((c, i) => { carAt(c, this.t, o); if (o.gone || o.quay || Math.abs(o.s - this.s) > 14) return; const T2 = TYPES[c.type], turn = Math.abs(Math.sin(o.ang)); meet(i, o.s, o.u, T2.L * (1 - turn) + T2.W * turn, T2.W * (1 - turn) + T2.L * turn, c.dir * c.v, true); if (c.dir > 0 && !this.passed.has(i) && this.s > o.s + 3 && Math.abs(this.u - o.u) < 5) { this.passed.add(i); this.say('追い越し', 200, this.combo); this.bump(); } if (Math.abs(o.s - this.s) < 5 && !this.nearSet.has('w' + i)) { this.sound.push('pass'); this.nearSet.set('w' + i, 99); } });
      for (const [i, c] of TR.parked.entries()) if (Math.abs(c.s - this.s) < 6) meet('p' + i, c.s, c.u, TYPES[c.type].L, TYPES[c.type].W, 0, Math.abs(c.u - this.u) < 1.75);
      if (this.drift) { this.driftT += dt; if (this.driftT > .5) { this.driftT -= .5; this.say('ドリフト', 80, this.combo); this.comboT = Math.max(this.comboT, 1.5); } } else if (this.driftT) this.driftT = 0;
      if (this.comboT > 0) { this.comboT -= dt; if (this.comboT <= 0) this.combo = 1; } }
    // people crossing keep well clear: they only set off with a long gap and hurry if it closes
    this.P.cross.forEach((c, i) => { const q = this.cr[i], d = c.s - this.s; if (q.wait > 0) q.wait -= dt; else if (d > 135 || d < -8 || q.p > 0) { const fast = d > 0 && d < 95; q.sp = fast ? 3.4 : c.sp; q.p += q.sp * dt / 12.2; if (q.p >= 1) { q.p = 0; q.dir *= -1; q.wait = 4 + c.off * 3; } } });
    this.animate(dt); const kk = Math.abs(this.an.R || 0) + .7 * (this.an.L || 0); this.camK += (kk - this.camK) * Math.min(1, dt * 5); this.camU += (this.u - this.camU) * Math.min(1, dt * 7); this.lean += ((this.drift ? this.steer * .10 : this.steer * .30) + clamp(k * this.v * this.v * .016, -.16, .16) * (this.drift ? .3 : 1) - this.lean) * Math.min(1, dt * 7);
    const d = W.heading(this.s) - Math.atan2(W.SUN.x, -W.SUN.z), reach = 13 / Math.tan(W.SUN_EL) * Math.abs(Math.sin(d)); this.shade += (smooth(-2.5, 2.5, reach - (8.4 + this.u * Math.sign(Math.sin(d)))) - this.shade) * Math.min(1, dt * 1.6);
  }
  // which two moments of the recorded motion to show, and how to mix them
  animate(dt) {
    const A = this.an; A.clock += dt; const go = (m, t) => { A.from = A.t; A.fy = A.yaw; A.x = 0; A.mode = m; A.t = t; A.h = 0; }, w = this.spin > 0 ? 'R' : this.drift > 0 ? 'R' : this.drift < 0 ? 'L' : 'C', m = A.mode;
    if (m === 'C') { if (w === 'R') go('R', 2.05); else if (w === 'L') go('L', 8.2); else A.t = .35 + .6 * Math.sin(A.clock * .9); }
    else if (m === 'R') { if (w !== 'R') go('Rx', 5.95); else if (A.t < 2.9 && !A.h) A.t = Math.min(2.9, A.t + dt * 1.9); else { A.h += dt; A.t = 2.9 + ping(A.h * .85, 2.5); } }
    else if (m === 'L') { if (w !== 'L') go('Lx', 10.95); else if (A.t < 9.1 && !A.h) A.t = Math.min(9.1, A.t + dt * 1.6); else { A.h += dt; A.t = 9.1 + ping(A.h * .9, 1.6); } }
    else if (m === 'Rx') { A.t += dt * 1.6; if (w === 'R') go('R', 2.75); else if (A.t > 7.25) go('C', .35 + .6 * Math.sin(A.clock * .9)); } else if (m === 'Lx') { A.t += dt * 1.35; if (w === 'L') go('L', 8.9); else if (A.t > 11.85) go('C', .35 + .6 * Math.sin(A.clock * .9)); }
    A.x = Math.min(1, A.x + dt / .24); const e = A.x * A.x * (3 - 2 * A.x), mix = f => f(A.from) * (1 - e) + f(A.t) * e; A.mix = e; A.R = mix(slideAmt); A.L = mix(carveAmt); A.yaw = 88 - 76 * A.R + 16 * A.L;
    if (this.spin > 0) this.spinA = (this.spinA || 0) + dt * 9.5 * this.spinDir * smooth(0, .5, this.spin); else if (this.spinA) { const z = Math.round(this.spinA / (2 * G)) * 2 * G; this.spinA += (z - this.spinA) * Math.min(1, dt * 7); if (Math.abs(this.spinA - z) < .01) this.spinA = 0; } }
  // ---- a tidy autopilot for the title screen and the demo ----
  pilot() { const o = {}, obs = []; for (const c of TR.cars) { carAt(c, this.t, o); if (!o.gone && !o.quay && o.s > this.s - 4 && o.s < this.s + 95) obs.push([o.s - this.s, o.u, c.dir * c.v, TYPES[c.type].L, o.j ? 4 : TYPES[c.type].W]); } let best = 1e9, bu = this.autoU; const k = W.curv(this.s + 14);
    for (let u = -2.7; u <= 3.01; u += .19) { let c = Math.abs(u - this.autoU) * .35 + (u < -.2 ? .5 + .25 * -u : 0) + Math.abs(u - (1.55 + clamp(k * 26, -.8, .9))) * .16 + (u > 2.95 ? .8 : 0); for (const [ds, ou, vs, L, w] of obs) { const cl = this.v - vs, tm = (ds - L / 2 - 1) / Math.max(cl, 1), gap = Math.abs(u - ou) - w / 2 - TUNE.half; if (ds > -L / 2 - 1.5 && tm < 3.4) { if (gap < .5) c += 26 / (.6 + Math.max(0, tm)) * (1 + .5 - gap); else if (gap < .75) c -= .3; } } if (c < best) { best = c; bu = u; } }
    if (this.spin || this.safe > 1.2) bu = Math.max(bu, 1.2); this.autoU = bu; const e = bu - this.u, sharp = Math.abs(W.curv(this.s + 9)) > .017 && Math.abs(W.curv(this.s + 3)) > .006 && this.s < 640; const dv = sharp ? Math.sign(W.curv(this.s + 9)) : 0; const ff = W.curv(this.s) * this.v * this.v * (this.drift ? TUNE.driftSlip : TUNE.slip) / TUNE.steer; return { steer: clamp(e * 1.15 - this.vu * .12 + ff - (this.drift ? this.drift * .18 : 0), -1, 1), drift: !!dv && this.v > 12 && !obs.some(([ds, ou, vs, L, w]) => ds > -L / 2 - 1 && ds - L / 2 < 9 + (this.v - vs) * .5 && Math.sign(ou - this.u) === dv && Math.abs(ou - this.u) - w / 2 < 1.5), brake: obs.some(([ds, ou, vs, L, w]) => vs > 0 && ds > 0 && Math.abs(this.u - ou) - w / 2 < TUNE.half + .12 && (ds - L / 2 - .8) < Math.max(0, this.v - vs) * 1.15) }; }
}
