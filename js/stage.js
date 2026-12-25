// Camera, time and everything that moves.
import * as T from '../vendor/three.js';
import { G, loadVan, STAGES } from './van.js';
import { Backdrop, Air, loadPlace } from './backdrop.js';
import { Post } from './post.js';
const V = (x, y, z) => new T.Vector3(x, y, z), clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = (t) => t * t * (3 - 2 * t), mix = (a, b, k) => a + (b - a) * k;
const settle = (t) => { const k = 1 - Math.pow(1 - t, 3); return k + Math.sin(t * Math.PI * 2.2) * 0.035 * (1 - t); };          // arrives with a little weight, never overshoots far
export const can3D = () => { try { const c = document.createElement('canvas').getContext('webgl2'); if (!c || (!c.getExtension('EXT_color_buffer_float') && !c.getExtension('EXT_color_buffer_half_float'))) return false; c.getExtension('WEBGL_lose_context')?.loseContext(); return typeof DecompressionStream === 'function'; } catch { return false; } };
/** Where the camera stands (e), what it looks at (t), and how much must fit: half width and half height there. */
const SHOTS = {
  wheels: { e: [-2.3, 0.95, 5.2], t: [-0.02, 0.72, 0.6], w: 2.1, h: 0.95 }, load: { e: [-3.6, 2.9, 5.6], t: [-0.3, 1.75, 0], w: 2.2, h: 1.15 },
  whole: { e: [-3.0, 1.55, 6.4], t: [-0.12, 1.28, 0.1], w: 2.62, h: 1.75 }, door: { e: [-1.2, 1.62, 4.7], t: [0.05, 1.05, 0.1], w: 1.18, h: 1.05 }, bed: { e: [0.05, 1.56, 0.06], t: [-1.95, 1.06, -0.2], w: 0.86, h: 0.82 }, kitchen: { e: [-1.15, 1.70, 3.6], t: [0.12, 0.98, 0.7], w: 0.86, h: 0.8 }, lights: { e: [0.16, 1.46, -0.04], t: [-2.1, 1.30, -0.05], w: 0.86, h: 0.75 }, camp: { e: [-2.15, 1.55, 5.0], t: [-0.98, 0.92, 1.0], w: 1.55, h: 1.05 }, inside: { e: [-0.05, 1.42, -0.12], t: [-2.4, 1.25, -0.06], w: 0.90, h: 0.92 },
};
export const STEP_SHOT = ['whole', 'whole', 'door', 'bed', 'kitchen', 'lights', 'camp', 'whole'];
const HUB = V(-0.1, 1.15, 0);
const IN = new Set(['bed', 'lights', 'inside']);
/** How each place is exposed and coloured. */
const MOOD = {
  yard: { expo: 2.2, tint: [0.99, 1, 1.0], shad: [0.98, 1, 1.02], lamp: 0.8, bloom: 0.08 }, lake: { expo: 2.0, tint: [1.04, 1, 0.95], shad: [0.98, 0.98, 1.03], lamp: 0.62, bloom: 0.12 }, snow: { expo: 2.35, tint: [1.02, 1, 1.0], shad: [0.97, 0.98, 1.05], lamp: 0.72, bloom: 0.12 }, city: { expo: 2.3, tint: [1.03, 1, 0.99], shad: [0.95, 0.98, 1.08], lamp: 0.62, bloom: 0.15 },
};
export class Stage {
  constructor(canvas, { small, still } = {}) {
    this.c = canvas; this.small = small; this.still = still; const r = this.r = new T.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' }); r.toneMapping = T.NoToneMapping; r.outputColorSpace = T.LinearSRGBColorSpace; r.setClearColor(0, 1);
    this.scene = new T.Scene(); this.post = new Post(r); this.back = new Backdrop(G.time); this.air = new Air(G.time, small); this.scene.add(this.back.mesh, this.air.mesh); this.cam = new T.PerspectiveCamera(40, 1, 0.06, 60); this.places = new Map(); this.t = 0; this.scale = Math.min(devicePixelRatio || 1, small ? 1.75 : 2); this.full = this.scale; this.ms = []; this.turn = 1;
    this.p = { back: 0, side: 0, bed: 0, kitchen: 0, bounce: 0 }; this.st = new Array(STAGES + 1).fill(0); this.v = { junk: 1, lamp: 0, strip: 0, lant: 0, hide: 0, boxy: 0, high: 0, head: 0, bare: 1 }; this.jobs = []; this.shot = 'whole'; this.from = null; this.sk = 1; this.look = { x: 0, y: 0, tx: 0, ty: 0 }; this.orb = { x: 0, y: 0, z: 1, tx: 0, ty: 0, tz: 1 }; this.pad = { b: 0, t: 0 }; this.lampsOn = true; this.lantOn = true;
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.lost = true; this.onlost?.(); }); canvas.addEventListener('webglcontextrestored', () => this.onback?.());
  }
  async start() { this.van = await loadVan('', this.r, this.small); this.scene.add(this.van.g); }
  load(id) { if (!this.places.has(id)) this.places.set(id, loadPlace('', id, this.small).then((p) => { p.all.forEach((t) => this.r.initTexture(t)); this.places.set(id, p); return p; }).catch((e) => { this.places.delete(id); throw e; })); return Promise.resolve(this.places.get(id)); }
  ready(id) { const p = this.places.get(id); return !!p && !p.then; }
  /** Change where the van is parked. The old picture dissolves into the new one. */
  use(id, quick) { const p = this.places.get(id); if (!p || p.then) return false; if (this.place && !quick) { this.post.keep(); this.turn = 0; } this.place = p; this.van.use(p); this.back.use(p); this.air.use(id); G.pano.value = p.pano; G.panoK.value = p.k.pano.k; return true; }
  size(w, h) { this.W = w; this.H = h; const k = this.scale; this.r.setPixelRatio(1); this.r.setSize(Math.round(w * k), Math.round(h * k), false); this.post.size(w * k, h * k); }
  /** Move something over time. Returns when it has arrived. */
  go(o, k, to, secs, { wait = 0, by = ease } = {}) { for (const j of this.jobs) if (j.o === o && j.k === k) { j.dead = true; j.done(false); } this.jobs = this.jobs.filter((j) => !j.dead); if (this.still || secs <= 0) { o[k] = to; return Promise.resolve(true); } return new Promise((done) => this.jobs.push({ o, k, from: null, to, t: -wait, secs, by, done })); }
  rest(secs) { return this.go({ x: 0 }, 'x', 1, secs); }
  /** Bring the camera back from wherever it has been turned to, the short way round. */
  level(secs = 0) { const O = this.orb, L = this.look; O.x = Math.atan2(Math.sin(O.x), Math.cos(O.x)); O.tx = O.x; L.tx = L.ty = 0; if (this.still || !secs) { this.go(O, 'tx', 0, 0); O.x = O.y = O.tx = O.ty = L.x = L.y = 0; O.z = O.tz = 1; return; } this.go(O, 'tx', 0, secs); O.ty = 0; O.tz = 1; }
  aim(name, secs = 1.8) {
    if (IN.has(name) && !this.inside && Math.abs(Math.sin(this.orb.x / 2)) > 0.3 && this.eye) { this.post.keep(); this.turn = 0; this.level(); this.shot = name; this.sk = 1; return; } this.level(this.eye ? secs * 0.7 : 0); if (name === this.shot && this.sk >= 1) return; this.from = this.eye ? this.snap() : null; this.shot = name; this.sk = this.still || !secs || !this.from ? 1 : 0; if (this.sk < 1) this.go(this, 'sk', 1, secs); }
  /** Turn, climb and zoom outside; look about inside. Everything is in screen widths and heights. */
  turnBy(dx, dy, glide = false) { const L = this.look, O = this.orb; for (const j of this.jobs) if (j.o === O) j.dead = true; if (this.inside) { L.tx = clamp(L.tx - dx * 1.9, -1, 1); L.ty = clamp(L.ty + dy * 1.3, -0.5, 0.9); } else { O.tx += dx * (glide ? 2 : 3.6); if (!glide) O.ty = clamp(O.ty + dy * 1.5, -0.12, 0.72); } }
  zoomBy(k) { this.orb.tz = clamp(this.orb.tz * k, 0.45, 1.12); }
  get inside() { return IN.has(this.shot); }
  /** The camera for a named shot at this shape of screen. The controls cover part of the picture, so the middle is moved clear of them. */
  frame(name) { const s = SHOTS[name], e = V(...s.e), t = V(...s.t), tall = IN.has(name) || name === 'wheels' ? 0 : this.v.high; t.y += 0.14 * tall; const a = this.W / this.H, d = e.distanceTo(t), pad = this.padE ?? this.pad, free = 1 - pad.b - pad.t, wide = 1 - Math.abs(pad.r ?? 0), half = Math.max((s.h + 0.22 * tall) / free, s.w / a / wide); return { e, t, f: half / d, sy: pad.b - pad.t, sx: pad.r ?? 0 }; }
  snap() { return { e: this.eye.clone(), t: this.tgt.clone(), f: this.f, sy: this.sy, sx: this.sx }; }
  camera(dt) {
    { const a = this.padE, b = this.pad, k = !a || !this.expo || this.still ? 1 : 1 - Math.exp(-dt * 8); this.padE = { b: mix(a?.b ?? 0, b.b, k), t: mix(a?.t ?? 0, b.t, k), r: mix(a?.r ?? 0, b.r ?? 0, k) }; }
    let q = this.frame(this.shot); if (this.sk < 1 && this.from) { const a = this.from, k = this.sk; const e = a.e.clone().lerp(q.e, k); q = { e, t: a.t.clone().lerp(q.t, k), f: mix(a.f, q.f, k), sy: mix(a.sy, q.sy, k), sx: mix(a.sx, q.sx, k) }; }
    const L = this.look, O = this.orb, g = 1 - Math.exp(-dt * 6), Y = V(0, 1, 0); for (const k of ['x', 'y']) { L[k] += (L['t' + k] - L[k]) * g; O[k] += (O['t' + k] - O[k]) * g; } O.z += (O.tz - O.z) * g;
    const inn = this.inside, e = q.e.clone(), t = q.t.clone(), br = this.still ? 0 : 1; this.eye = q.e; this.tgt = q.t; this.f = q.f; this.sy = q.sy; this.sx = q.sx; { const d = t.clone().sub(e); d.applyAxisAngle(Y, -L.x * 0.5); d.y += L.y * 0.7; t.copy(e).add(d); }
    if (inn) { e.y += Math.sin(this.t * 0.9) * 0.0025 * br; e.x += Math.sin(this.t * 0.37) * 0.004 * br; }
    else { // walk round the van: the whole camera turns about the middle of it, and can climb to look down on the roof
      e.sub(HUB); t.sub(HUB); const r = Math.hypot(e.x, e.z), up = Math.min(0.85, Math.max(Math.asin(clamp(0.35 / r)) - Math.atan2(HUB.y, r), Math.atan2(e.y, r) + O.y)), R = Math.hypot(r, e.y); e.multiplyScalar(R * Math.cos(up) / r); e.y = R * Math.sin(up); const w = -O.x + Math.sin(this.t * 0.21) * 0.005 * br; e.applyAxisAngle(Y, w).add(HUB); t.applyAxisAngle(Y, w).add(HUB); e.y = Math.max(0.35, e.y + Math.sin(this.t * 0.27) * 0.012 * br); }
    const c = this.cam; c.fov = 2 * Math.atan(q.f * O.z) * 180 / Math.PI; c.aspect = this.W / this.H; c.position.copy(e); c.up.set(0, 1, 0); c.lookAt(t); c.setViewOffset(this.W, this.H, this.W * q.sx / 2, this.H * q.sy / 2, this.W, this.H); c.updateMatrixWorld(); this.focal = e.distanceTo(t);
  }
  tick(dt) {
    this.t += dt; if (this.turn < 1) this.turn = Math.min(1, this.turn + dt / 1.5);
    for (const j of [...this.jobs]) { j.t += dt; if (j.t < 0 || j.dead) continue; if (j.from === null) j.from = j.o[j.k]; const k = clamp(j.t / j.secs); j.o[j.k] = mix(j.from, j.to, k >= 1 ? 1 : j.by(k)); if (k >= 1) { j.dead = true; j.done(true); } } this.jobs = this.jobs.filter((j) => !j.dead);
    if (!this.place) return; this.camera(dt); const v = this.v, M = MOOD[this.place.id], P = this.p, U = G;
    U.time.value = this.t; U.st.value = this.st; U.junk.value = v.junk; U.bare.value = v.bare; U.open.value = clamp(P.back * 0.72 + P.side * 0.42); U.stripI.value = v.strip * M.lamp; U.lampI.value = v.lamp * M.lamp; U.lantI.value = v.lant * M.lamp; U.hide.value = v.hide; U.form.value.set(v.boxy, v.high); U.headI.value = v.head;
    this.van.pose(P); if (this.van.nodes.junk) this.van.nodes.junk.visible = v.junk > 0.01; this.back.look(this.cam, this.inside ? 1 : this.wasIn && this.sk < 0.3 ? 1 : 0); this.wasIn = this.inside || (this.wasIn && this.sk < 0.3);
    const dark = this.inside ? 1 + 0.55 * (1 - U.open.value) * (1 - 0.6 * v.lamp) : 1; this.expo = this.expo ? this.expo + (M.expo * dark - this.expo) * (1 - Math.exp(-dt * 2.2)) : M.expo * dark;
  }
  draw(target = null) { if (!this.place || this.lost) return; const M = MOOD[this.place.id]; this.post.render(this.scene, this.cam, { expo: this.expo, dof: this.inside ? 0.0 : 0, foc: this.focal, bloom: M.bloom, time: this.t, turn: this.turn, tint: V(...M.tint), shad: V(...M.shad) }, target); }
  /** Slow phones get a smaller picture rather than a jerky one. */
  pace(ms) { this.ms.push(ms); if (this.ms.length < 50) return; const s = this.ms.sort((a, b) => a - b)[25]; this.ms = []; if (s > 26 && this.scale > 0.8) { this.scale = Math.max(0.8, this.scale * 0.85); this.size(this.W, this.H); } }
  /** The parts of the van that can be tapped, and what was hit. */
  hit(px, py) {
    const ray = new T.Raycaster(); ray.setFromCamera(new T.Vector2(px / this.W * 2 - 1, 1 - py / this.H * 2), this.cam); const B = (a, b) => new T.Box3(V(...a), V(...b)), s = this.st, z = 0.6 * this.p.kitchen, all = this.inside ? { back: B([-2.4, 0.95, -0.64], [-1.95, 1.82, 0.64]), lamps: B([-0.6, 1.3, -0.8], [-0.3, 1.6, 0.8]) } : { lantern: B([-1.36, 0.42, 1.44], [-1.14, 0.76, 1.68]), kitchen: B([-0.35, 0.5, 0.3 + z], [0.5, 1.25, 0.8 + z]), side: B([-0.38 - 1.12 * this.p.side, 0.5, 0.78], [0.74 - 1.12 * this.p.side, 1.8, 0.96]), back: B([-2.75, 0.5, -1.4], [-2.02, 1.8, 1.4]) }; const need = { lantern: 6, kitchen: 4, lamps: 5 }; let best = null, bd = 1e9;
    for (const [k, b] of Object.entries(all)) { if (need[k] && s[need[k]] < 1) continue; const q = ray.ray.intersectBox(b, V(0, 0, 0)); if (q) { const d = q.distanceTo(ray.ray.origin); if (d < bd) { bd = d; best = k; } } } return best;
  }
  refresh() { if (this.van) this.van.refresh(); for (const p of this.places.values()) if (!p.then) p.all.forEach((t) => { t.needsUpdate = true; }); }

  // ---- the makeover ----
  /** Change the body, slowly enough to watch it happen. */
  shape(k, quick) { this.kit = k; const v = this.v, t = quick ? 0 : 1.6; this.van.parts(k); this.go(v, 'boxy', k.body === 'boxy' ? 1 : 0, t); return this.go(v, 'high', k.roof === 'high' ? 1 : 0, t); }
  /** Put everything where it belongs after n steps, at once. */
  setTo(n, { parked = false } = {}) {
    this.jobs.forEach((j) => { j.dead = true; j.done(false); }); this.jobs = []; for (let i = 1; i <= STAGES; i++) this.st[i] = i <= n ? 1 : 0; const v = this.v, P = this.p; v.junk = n ? 0 : 1; v.bare = n >= 2 ? 0 : 1; P.side = n >= 1 ? 1 : 0; P.bed = n >= 3 ? 1 : 0; P.kitchen = n >= 4 ? 1 : 0; P.back = n >= 2 ? 1 : 0; const l = n >= 5 && this.lampsOn ? 1 : 0; v.lamp = v.strip = l; v.lant = n >= 6 && this.lantOn ? 1 : 0; v.hide = 0; if (parked) { P.side = P.kitchen = P.back = 0; } this.hidden = false; if (this.kit) { v.boxy = this.kit.body === 'boxy' ? 1 : 0; v.high = this.kit.roof === 'high' ? 1 : 0; }
  }
  /** Do step n, with its own small performance. say(name) lets the sounds follow. */
  async step(n, say = () => {}) {
    const v = this.v, P = this.p, st = this.st, go = this.go.bind(this); if (n > 1) this.aim(STEP_SHOT[n], 1.5); else this.aim('whole', 1.2);
    if (n === 1) { say('spray'); go(v, 'junk', 0, 1.0); await go(st, 1, 1, 3.4, { by: (t) => t }); say('slide'); await go(P, 'side', 1, 1.1); }
    if (n === 2) { go(P, 'back', 1, 1.6); say('wood'); go(v, 'bare', 0, 2.6); await go(st, 2, 1, 3.0, { by: (t) => t }); }
    if (n === 3) { say('wood'); P.bed = 0; await go(st, 3, 0.45, 1.5); say('creak'); await go(P, 'bed', 1, 1.5, { by: (t) => { const k = t * t; return k + Math.sin(t * Math.PI) * 0.05 * t; } }); say('thud'); go(P, 'bounce', -0.012, 0.09).then(() => go(P, 'bounce', 0, 0.5, { by: settle })); await go(st, 3, 1, 1.0); }
    if (n === 4) { P.kitchen = 0; say('wood'); await go(st, 4, 1, 1.0); say('slide'); await go(P, 'kitchen', 1, 1.5, { by: settle }); say('clink'); await this.rest(0.4); }
    if (n === 5) { say('cloth'); await go(st, 5, 1, 1.4); await this.rest(0.25); say('click'); await go(v, 'strip', 1, 0.5); say('click'); await go(v, 'lamp', 1, 0.6); await this.rest(0.4); }
    if (n === 6) { say('cloth'); await go(st, 6, 1, 2.4, { by: (t) => 1 - Math.pow(1 - t, 2) }); say('clink'); await go(v, 'lant', 1, 0.5); await this.rest(0.4); }
    if (n === 7) { say('wood'); await go(st, 7, 1, 1.4); say('thud'); await this.rest(0.3); await this.hide(say, true); say('hidden'); await this.rest(2.8); await this.show(say); await this.rest(0.5); }
  }
  /** Doors shut, blinds down, lights off: an ordinary van again. With pack, the things outside are put away too. */
  async hide(say = () => {}, pack = false) {
    const v = this.v, P = this.p, go = this.go.bind(this); this.hidden = true; say('slide'); go(P, 'kitchen', 0, 0.8); go(P, 'back', 0, 1.1); if (pack) { say('cloth'); go(v, 'lant', 0, 0.3); go(this.st, 6, 0, 1.4); } await go(P, 'side', 0, 1.0, { wait: 0.4 }); say('thud'); await this.rest(0.35); say('cloth'); await go(v, 'hide', 1, 1.7); say('click'); go(v, 'strip', 0, 0.25); await go(v, 'lamp', 0, 0.25);
  }
  async show(say = () => {}) {
    const v = this.v, P = this.p, go = this.go.bind(this), l = this.lampsOn ? 1 : 0; this.hidden = false; say('click'); go(v, 'lamp', l, 0.4); go(v, 'strip', l, 0.4); say('cloth'); await go(v, 'hide', 0, 1.0); say('latch'); go(P, 'back', 1, 1.6); say('slide'); await go(P, 'side', 1, 1.1); go(this.st, 6, 1, 1.4).then(() => go(v, 'lant', this.lantOn ? 1 : 0, 0.5)); await go(P, 'kitchen', 1, 1.1, { by: settle }); say('clink');
  }
  /** The same, at once, for when the picture is about to change. */
  unhide() { if (!this.hidden) return; this.hidden = false; const l = this.lampsOn ? 1 : 0; this.v.hide = 0; this.v.lamp = this.v.strip = l; }
  /** Pack up, drive, and park somewhere new with the doors shut, seen from the bed. */
  async drive(id, say = () => {}) {
    const P = this.p, v = this.v, go = this.go.bind(this), need = this.load(id); if (this.inside) { await go(P, 'back', 0, 0.9); say('thud'); } else { say('slide'); go(P, 'back', 0, 1.0); go(P, 'kitchen', 0, 0.8); await go(P, 'side', 0, 1.0, { wait: 0.35 }); say('thud'); say('engine'); go(v, 'head', 1, 0.25); await go(P, 'bounce', 0.008, 0.15); await go(P, 'bounce', -0.004, 0.2); await go(P, 'bounce', 0, 0.25); }
    await need; this.use(id); P.side = P.kitchen = P.back = 0; v.head = 0; this.unhide(); this.shot = 'inside'; this.sk = 1; this.level(); await this.rest(1.5);
  }
  async openBack(say = () => {}) { say('latch'); await this.go(this.p, 'back', 0.05, 0.25); await this.go(this.p, 'back', 1, 2.6, { by: (t) => 1 - Math.pow(1 - t, 2.4) }); }
  async shutBack(say = () => {}) { await this.go(this.p, 'back', 0, 1.2); say('thud'); }
  /** Step outside to look at it, or get back into bed. */
  async outside(say = () => {}) { this.p.side = 0; say('slide'); this.post.keep(); this.turn = 0; this.level(); this.shot = 'whole'; this.sk = 1; this.p.kitchen = 0; this.go(this.p, 'back', 1, 1.0); await this.go(this.p, 'side', 1, 1.0); await this.go(this.p, 'kitchen', 1, 1.0, { by: settle }); }
  async intoBed() { this.post.keep(); this.turn = 0; this.level(); this.shot = 'inside'; this.sk = 1; this.unhide(); this.p.back = 1; await this.rest(0.8); }
}
