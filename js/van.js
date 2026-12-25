// The van: loads what Blender made and draws it with light that really bounced, in whichever place it is parked.
import * as T from '../vendor/three.js';
import { at } from './files.js';
const u = (value) => ({ value }), V2 = T.Vector2, V3 = T.Vector3, C = T.Color;
/** GitHub Pages does not compress binary files, so they are stored compressed. */
export const unzip = async (url) => { const r = await fetch(at(url)); if (!r.ok) throw new Error(`${url} ${r.status}`); return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); };
const loader = new T.TextureLoader();
export const tex = (url, o = {}) => loader.loadAsync(at(url)).then((t) => { t.colorSpace = T.NoColorSpace; if (o.wrap) { t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = o.aniso ?? 4; } else { if (o.round) t.wrapS = T.RepeatWrapping; t.generateMipmaps = !!o.mip; t.minFilter = o.mip ? T.LinearMipmapLinearFilter : T.LinearFilter; } return t; });
export const quadPass = (fs, uni) => new T.ShaderMaterial({ vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: fs, uniforms: uni, depthTest: false, depthWrite: false, blending: T.NoBlending });
export const STAGES = 7;
/** Shared by the whole van. st[i] is how far step i has got, from 0 to 1. */
export const G = {
  pano: u(null), panoK: u(1), envK: u(new C(1, 1, 1)), lampI: u(0), stripI: u(0), lantI: u(0), hide: u(0), open: u(0), time: u(0), st: u(new Array(STAGES + 1).fill(0)), junk: u(1), headI: u(0), detail: u(1),
  paintC: u(new C()), form: u(new V2()), rimC: u(new C('#f1e6d2')), wall: u(0), cases: u(1), creamC: u(new C('#f1e6d2')), fabricC: u(new C()), bare: u(1),
};
// name: [texture, tiles per metre of cloth or timber, bump, roughness, shine, metal]
const FEEL = {
  body: ['brush', 0, 0, 0.16, 1.15], glass: ['brush', 0, 0, 0.03, 1], chrome: ['brush', 0, 0, 0.1, 1, 1], brass: ['brush', 0, 0, 0.26, 1, 1], steel: ['brush', 2, 0.2, 0.34, 1, 1], mirror: ['brush', 0, 0, 0.02, 1, 1], black: ['brush', 0, 0, 0.5, 0.6], rubber: ['speckle', 0, 0, 0.72, 0.5], rim: ['brush', 0, 0, 0.22, 1], enamel: ['brush', 0, 0, 0.16, 1], lens: ['brush', 0, 0, 0.05, 1.3], tail: ['brush', 0, 0, 0.1, 1.2], amber: ['brush', 0, 0, 0.1, 1.2], leather: ['speckle', 4, 0.4, 0.5, 0.8],
  wood: ['wood', 1.0, 0.36, 0.62, 0.6], floor: ['wood', 1.0, 0.7, 0.34, 1], cotton: ['cotton', 5, 0.7, 1, 0.15], duvet: ['linen', 6.5, 0.28, 1, 0.12], cushion: ['linen', 4, 0.9, 1, 0.15], throw: ['wool', 3.6, 1, 1, 0.12], curtain: ['linen', 3, 0.7, 1, 0.12], shade: ['linen', 3, 0.3, 1, 0.1], carpet: ['wool', 3, 1, 1, 0.12], linen: ['linen', 2, 0.6, 1, 0.1], cupboard: ['brush', 1.4, 0.15, 0.32, 1], stone: ['speckle', 2, 0.12, 0.2, 1], ceramic: ['speckle', 0, 0, 0.14, 1], terracotta: ['stone', 3, 0.4, 0.85, 0.4], egg: ['brush', 0, 0, 0.25, 1], trim: ['brush', 0, 0, 0.35, 0.8], label: ['linen', 2, 0.3, 0.7, 0.4], paper: ['brush', 0, 0, 0.9, 0.2], card: ['brush', 2, 0.4, 0.9, 0.2], leaf: ['brush', 0, 0, 0.45, 0.7], bulb: ['brush', 0, 0, 0.1, 1], lanternglass: ['brush', 0, 0, 0.1, 1], strip: ['brush', 0, 0, 0.5, 0],
};
const TINT = { duvet: '#fffdf8', throw: '#c04a2c', curtain: '#eedfbe', rim: '#f1e6d2', trim: '#f1e6d2', shade: '#f7e7c6' };
const VERT = `
attribute vec2 ub; attribute vec4 col; uniform vec3 pLo, pSp; uniform vec2 uLo, uSp; uniform float st[${STAGES + 1}], time; varying vec3 vP, vW, vN, vC; varying vec2 vU, vB; varying float vIn; uniform vec2 form;
#ifdef WARP
/* The other body shapes. Every point is moved from the round van to the same place on a squarer or taller one, so doors, windows, trim and lining all follow. form.x is how boxy, form.y how high. */
float ss(float a, float b, float x){ return smoothstep(a, b, x); }
vec3 warp(vec3 p, float inn){
#if WARP == 2
  p.y += .40 * form.y; return p; // the rack and its load only ride up
#else
  float y = p.y, y9 = y; if (abs(p.z) > .89 && p.x > 1.4 && y > 1.2) y = 1.25; /* a mirror moves in one piece */ float up = max(y - 1.10, 0.), t = clamp((y - 1.80) / .165, 0., 1.), c = 1. - sqrt(max(1. - t * t, 0.)), k = form.x, lo = .055 * (1. - ss(.30, .39, y));
  float dR = lo + up * .1 + .17 * c, dN = lo + mix(up * .1 + .17 * c, up * .015 + .035 * c, k), nR = y > 1.10 ? up * .46 : .06 * pow((1.10 - y) / .8, 2.), nN = nR * mix(1., .16, k), x = p.x;
  for (int i = 0; i < 4; i++) x = p.x + nR * ss(.5, 1.95, x);
  float a = 2.1 - dR, b = .86 - dR, d = dR - dN, r = mix(.15, .32, ss(-.2, .2, x)), q = mix(r, mix(.075, .115, ss(-.2, .2, x)), k), u = abs(x), w = abs(p.z), cu = a - r, cw = b - r;
  if (u > cu && w > cw) { vec2 e = vec2(u - cu, w - cw); float h = max(length(e), 1e-5); e /= h; float D = r / max(e.x, e.y), o = r - q; if (min(e.x, e.y) * D > o) { float B = (e.x + e.y) * o; D = B + sqrt(max(B * B - 2. * o * o + q * q, 0.)); } float m = D * min(h / r, 1.) + max(h - r, 0.); u = cu + d + e.x * m; w = cw + d + e.y * m; } else { u += d * min(1., u / cu); w += d * min(1., w / cw); }
  x = u * sign(x); float H = .40 * form.y * (1. - .93 * ss(.60, 1.60, x)), f = 0.;
#if WARP == 0
  f = inn > .5 ? clamp((y - 1.832) / .098, 0., 1.) : clamp((y - 1.862) / .103, 0., 1.);
#elif WARP == 1
  f = clamp((y - 1.802) / .064, 0., 1.);
#endif
#if WARP == 0
  if (inn > .5)
#endif
#if WARP < 2
  { // under a high roof, the inside stays inside
    float M = WARP == 0 ? .022 : .046, Y = 1.862 + (y + H * f - 1.862) * .103 / (.103 + H), T = clamp((Y - 1.80) / .165, 0., 1.), C = 1. - sqrt(max(1. - T * T, 0.)), g = max(Y - 1.10, 0.), z = mix(g * .1 + .17 * C, g * .015 + .035 * C, k) + M, s = form.y * step(.001, f); w -= max(w - .86 + z, 0.) * .88 * s; /* pressed flat, but never quite, so back and front keep their order */ if (x < 0.) { x += max(z - 2.1 - x, 0.) * .88 * s; vec2 o = vec2(z - M + q - 2.1, .86 - z + M - q), e = vec2(o.x - x, w - o.y); float h = length(e); if (e.x > 0. && e.y > 0. && h > q - M) { e *= 1. - (h - q + M) / h * .88 * s; x = o.x - e.x; w = o.y + e.y; } } }
#endif
  x -= nN * ss(.5, 1.95, x); return vec3(x, y9 + H * f, w * sign(p.z));
#endif
  }
#endif
void main(){ vec3 p = pLo + position * pSp, n = normalize(normal); vU = uLo + uv * uSp; vB = ub; vC = pow(col.rgb, vec3(2.2)); vIn = col.a; vP = p;
#ifdef CARPET
  { float f = 1.07 + 1.42 * st[6], s = p.z - f, r0 = .035 + .055 * (1. - st[6]); if (s > 0.) { float r = r0 * (1. - .10 * min(s / .5, 1.)), a = s / r0; float h = p.y - .012; p.z = f + sin(a) * (r - h); p.y = .012 + r0 - cos(a) * (r - h); float c = cos(a), q = sin(a); n = vec3(n.x, n.y * c + n.z * q, -n.y * q + n.z * c); } }
#endif
#ifdef BEDDING
  { float k = st[3], a = smoothstep(.62, 1., k); p.y = mix(.96, p.y, a) + (1. - a) * .10; }
#endif
#ifdef WARP
  if (form.x + form.y > .001) { float i_ = step(.5, col.a); vec3 t1 = normalize(abs(n.y) < .9 ? cross(n, vec3(0., 1., 0.)) : cross(n, vec3(1., 0., 0.))), t2 = cross(n, t1), q = warp(p, i_); n = normalize(cross(warp(p + t1 * .003, i_) - q, warp(p + t2 * .003, i_) - q)); p = q; }
#endif
#ifdef SWAY
  p.xz += vec2(sin(time * 1.3 + p.x * 3.), cos(time * 1.1 + p.x * 2.)) * .004 * max(0., SWAY);
#endif
  vec4 W = modelMatrix * vec4(p, 1.); vW = W.xyz; vN = normalize(mat3(modelMatrix) * n); gl_Position = projectionMatrix * viewMatrix * W; }`;
const FRAG = `
uniform sampler2D det, here, bareT, lamps, lantT, pano; uniform float hereK, bareK, lampsK, lantK, panoK, detS, detK, rough, shine, metal, lampI, stripI, lantI, hide, open, time, junk, headI, bare, wall, cases; uniform vec2 form; uniform vec3 rimC; uniform float st[${STAGES + 1}]; uniform vec3 envK, paintC, creamC, tint; varying vec3 vP, vW, vN, vC; varying vec2 vU, vB; varying float vIn;
float h31(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float vn(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h31(i), h31(i + vec3(1,0,0)), f.x), mix(h31(i + vec3(0,1,0)), h31(i + vec3(1,1,0)), f.x), f.y), mix(mix(h31(i + vec3(0,0,1)), h31(i + vec3(1,0,1)), f.x), mix(h31(i + vec3(0,1,1)), h31(i + vec3(1,1,1)), f.x), f.y), f.z); }
float fb(vec3 p){ return vn(p) * .5 + vn(p * 2.1 + 7.) * .27 + vn(p * 4.3 + 3.) * .15 + vn(p * 9.1) * .08; }
vec3 sky(vec3 d, float lod){ vec2 q = vec2(atan(d.z, d.x) / 6.2831853 + .5, asin(clamp(d.y, -1., 1.)) / 3.14159265 + .5); vec3 c = textureLod(pano, q, lod).rgb; return c * c * c * panoK; }
void main(){ vec3 V = normalize(cameraPosition - vW), N0 = normalize(vN); if (dot(N0, V) < 0. && !gl_FrontFacing) N0 = -N0; vec3 N = N0, alb = vC * tint; float ro = rough, me = metal, sh = shine, lit = 0.;
#ifdef STEP
  { float k = st[STEP]; if (k < .001) discard; if (k < .999) { float g = GROW; if (g > k) discard; } }
#endif
#ifdef RACK
  if (cases < .5 && vP.y > 2.075) discard; // the straps belong to the suitcases
#endif
#ifdef TYRE
  { float r = length(vP.xy - vec2(vP.x > 0. ? 1.42 : -1.30, .315)); alb = mix(alb, vec3(.80, .77, .69), wall * smoothstep(.222, .226, r) * smoothstep(.292, .288, r) * step(.80, abs(vP.z))); }
#endif
#ifdef RIM
  alb = rimC;
#endif
#ifdef JUNK
  if (vP.x > mix(-2.2, .6, junk) || junk < .01) discard;
#endif
#ifdef DETAIL
  { vec4 t = texture2D(det, vU * detS); vec3 a = dFdx(vW), b = dFdy(vW); vec2 s = dFdx(vU), q = dFdy(vU); vec3 bx = cross(b, N), ax = cross(N, a), Tn = bx * s.x + ax * q.x, Bn = bx * s.y + ax * q.y; float m = inversesqrt(max(max(dot(Tn, Tn), dot(Bn, Bn)), 1e-20)); vec2 k = (t.rg * 2. - 1.) * detK; N = normalize(N + (Tn * k.x + Bn * k.y) * m); alb *= t.b * 1.3; ro = clamp(ro * (1.45 - t.b * .6), .03, 1.); }
#endif
#ifdef OLDEN
  { // tired paint and rust, with the fresh coat travelling from the nose to the back doors
    float w = fb(vP * vec3(2.2, 2.2, 2.2)), edge = mix(2.5, -2.6, st[1]) + (w - .5) * .30, fresh = smoothstep(edge - .02, edge + .04, vP.x), wet = exp(-pow((vP.x - edge - .10) / .16, 2.)) * step(.002, st[1]) * step(st[1], .998);
#ifdef BODY
    vec3 nu = vP.y > 1.103 ? creamC : paintC, od = pow(vec3(.70, .675, .60), vec3(2.2)) * (.80 + .4 * fb(vP * 1.4 + 4.)); float low = 1. - smoothstep(.30, 1.05, vP.y), arch = 1. - smoothstep(.0, .17, abs(min(length(vP.xy - vec2(1.42, .315)), length(vP.xy - vec2(-1.30, .315))) - .40));
    float r = fb(vP * vec3(5., 3.2, 5.) + 11.) + low * .20 + arch * .24 + smoothstep(.08, .0, abs(vP.y - 1.87)) * .12; float rust = smoothstep(.70, .78, r), run = smoothstep(.55, .74, fb(vec3(vP.x * 11., vP.y * 1.1, vP.z * 11.)) + low * .12) * .5; vec3 rc = mix(vec3(.23, .075, .022), vec3(.07, .024, .012), fb(vP * 26.)); od = mix(od, od * vec3(.72, .52, .34), run); od *= 1. - .35 * low * fb(vP * 7.); od = mix(od, rc, rust);
    float in_ = step(.5, vIn); od = mix(od, pow(vec3(.60, .59, .55), vec3(2.2)) * (.7 + .5 * w), in_ * .8);
    alb = mix(od, nu, fresh); ro = mix(mix(.55, .95, rust), rough, fresh); sh = mix(mix(.6, .1, rust), shine, fresh); ro = mix(ro, .04, wet * .8); { float e = fb(vP * 40.); N = normalize(N + (vec3(fb(vP * 40. + vec3(.3, 0., 0.)), fb(vP * 40. + vec3(0., .3, 0.)), fb(vP * 40. + vec3(0., 0., .3))) - e) * 1.6 * rust * (1. - fresh)); }
#else
    float r = smoothstep(.50, .66, fb(vP * 9. + 2.)); vec3 od = mix(alb * vec3(.62, .58, .52), vec3(.16, .065, .026), r * OLDEN); alb = mix(od, alb, fresh); me = mix(me * (1. - r * .9), me, fresh); ro = mix(min(1., ro + .32 + r * .4), ro, fresh);
#endif
  }
#endif
  float inn = step(.5, vIn); vec3 A = texture2D(here, vB).rgb; vec3 E = A * A * hereK;
#ifdef HULL
  { vec3 b = texture2D(bareT, vB).rgb; E = mix(E, b * b * bareK, bare); }
#endif
#ifdef TRIM
  E = max(E, vec3(hereK * .34) * (1. - inn)); // strips half sunk in the body, where the baked light has gaps
#endif
#ifdef EARLY
  { // The light was worked out with everything in place, so what is covered later (floor under the bed, back of the rolled rug) needs some of its own until then
    float d = min(length(vP - vec3(-2.05, 1.0, 0.)), length(vP - vec3(.18, 1.0, .85))); E = max(E, hereK * EARLY); }
#endif
  E *= envK * mix(1., mix(.16, 1., open), inn); vec3 Ee = E;
#ifdef SKIN
  { float s = inn * form.y * smoothstep(1.78, 1.84, vP.y); Ee = max(Ee, hereK * envK * .09 * open * s); E = Ee; } // skin that was hidden behind the lining when it was lit
#endif
  vec3 L = texture2D(lamps, vB).rgb, S = texture2D(lantT, vB).rgb; vec3 El = L * L * lampsK * vec3(1., .67, .41) * lampI;
#ifdef SKIN
  El = max(El, vec3(1., .67, .41) * lampsK * .34 * lampI * inn * form.y * smoothstep(1.78, 1.84, vP.y));
#endif
  E += El + S * S * lantK * vec3(1., .58, .28) * lantI;
  { vec3 D = normalize(vec3(-2.6, 1.5, 0.) - vW); float a = dot(N, D) * .4 + .7, b = dot(N0, D) * .4 + .7; E *= mix(1., clamp(a / b, .4, 1.7), step(.001, detK)); }
  vec3 R = reflect(-V, N); float nv = max(dot(N, V), 0.), F0 = .045, F = F0 + (1. - F0) * pow(1. - nv, 5.) * (1. - ro * .8); vec3 F3 = mix(vec3(F), alb * (1. + .4 * pow(1. - nv, 3.)), me); float lum = dot(Ee, vec3(.33)); vec3 env = sky(R, 1. + ro * 7.) * envK;
  float occ = mix(smoothstep(.0, .5, lum / max(dot(hereK * envK, vec3(.33)) * .30, 1e-4)), .30 * open, inn); vec3 sp = env * occ + E * (.12 + .5 * me) ;
  { vec3 q = vec3(clamp(vW.x, -1.9, .7), 1.86, sign(vW.z) * .6) - vW; float hl = pow(max(dot(normalize(q), R), 0.), mix(260., 6., ro)); sp += vec3(1., .62, .32) * hl * stripI * (1.6 - ro) * inn * .9; }
  vec3 c = alb * E * (1. - me) + sp * F3 * sh; float al = 1.;
#ifdef SHEER
  c += alb * (max(sky(-V, 6.), vec3(0.)) * envK * .10 * SHEER + vec3(1., .67, .41) * lampI * .03);
#endif
#ifdef GLOW
  { float on = GLOW; c = mix(c, GLOWC * (.75 + .5 * nv), clamp(on, 0., 1.)); }
#endif
#ifdef GLASS
  { float gf = .05 + .95 * pow(1. - nv, 4.); vec3 g = sky(reflect(-V, N0), 0.) * envK * mix(1., .35, step(dot(cameraPosition, vec3(0., 0., 1.)), .8)); al = clamp(.09 + gf, 0., .9); c = (g * gf + vec3(.006, .008, .008) * .4) / al;
    // blackout blinds, pulled down behind every window but the cab's
    float down = step(1.735 - .56 * hide, vP.y) * step(vP.x, .78) * step(.001, hide); if (down > .5) { float rib = .75 + .25 * smoothstep(.0, .35, abs(fract((vP.y + .56 * hide) * 14.) - .5) * 2.), hem = smoothstep(.012, .004, abs(vP.y - 1.747 + .56 * hide)); c = mix(vec3(.020, .021, .023), vec3(.10), hem * .5) * rib * (sky(N0 * (dot(N0, V) < 0. ? -1. : 1.), 7.) * envK * 1.6 + .02) + g * gf; al = 1.; } }
#endif
  gl_FragColor = vec4(max(c, 0.), al); }`;
const PIVOT = { doorF: [-2.11, 0, -0.62], doorN: [-2.11, 0, 0.62], bed: [0, 0.80, -0.765] };
export async function loadVan(base, renderer, small) {
  const aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy()), names = [...new Set(Object.values(FEEL).map((f) => f[0]))], dir = small ? 'light/s/' : 'light/';
  const [m, b, x, xb, lh, lg, sh, sg, lx, sx, bare, ...d] = await Promise.all([fetch(at(`${base}data/van.json`)).then((r) => r.json()), unzip(`${base}data/van.bin.gz`), fetch(at(`${base}data/extra.json`)).then((r) => r.json()), unzip(`${base}data/extra.bin.gz`), ...['hull-lamps', 'goods-lamps', 'hull-lantern', 'goods-lantern', 'extra-lamps', 'extra-lantern', 'hull-yardbare'].map((n) => tex(`${base}${dir}${n}.webp`)), ...names.map((n) => tex(`${base}tex/${n}.webp`, { wrap: 1, aniso }))]);
  Object.assign(m.light, x.light); return new Van(m, b, x, xb, { hull: { lamps: lh, lantern: sh }, goods: { lamps: lg, lantern: sg }, extra: { lamps: lx, lantern: sx } }, bare, Object.fromEntries(names.map((n, i) => [n, d[i]])));
}
/** The roof is one long sweep, too coarse to bend. Its longest edges are halved a few times so a high roof slopes smoothly. */
function finer(g, e) {
  const names = ['position', 'normal', 'uv', 'ub', 'col'], src = names.map((n) => g.getAttribute(n)), D = src.map((a) => Array.from(a.array)), S = src.map((a) => a.itemSize); let ix = Array.from(g.index.array);
  const at_ = (i) => [0, 1, 2].map((k) => e.lo[k] + D[0][i * 4 + k] / 65535 * e.sp[k]), long = (a, b) => { if (D[4][a * 4 + 3] > 127 || D[4][b * 4 + 3] > 127) return false; const p = at_(a), q = at_(b); return p[1] > 1.95 && q[1] > 1.95 && Math.max(p[0], q[0]) > 0.2 && Math.hypot(p[0] - q[0], p[2] - q[2]) > 0.07; };
  for (let pass = 0; pass < 4; pass++) {
    const mid = new Map(), out = [], half = (a, b) => { if (!long(a, b)) return -1; const key = a < b ? a * 1e6 + b : b * 1e6 + a; let m = mid.get(key); if (m === undefined) { m = D[0].length / 4; D.forEach((d, j) => { for (let k = 0; k < S[j]; k++) d.push(Math.round((d[a * S[j] + k] + d[b * S[j] + k]) / 2)); }); mid.set(key, m); } return m; };
    for (let i = 0; i < ix.length; i += 3) { let [a, b, c] = ix.slice(i, i + 3), x = half(a, b), y = half(b, c), z = half(c, a); const n = (x >= 0) + (y >= 0) + (z >= 0); if (!n) { out.push(a, b, c); continue; } if (n === 3) { out.push(a, x, z, x, b, y, z, y, c, x, y, z); continue; }
      while (n === 1 ? x < 0 : z >= 0) [a, b, c, x, y, z] = [b, c, a, y, z, x]; if (n === 1) out.push(a, x, c, x, b, c); else out.push(x, b, y, a, x, y, a, y, c); }
    ix = out; if (!mid.size) break;
  }
  names.forEach((n, j) => g.setAttribute(n, new T.BufferAttribute(new src[j].array.constructor(D[j]), S[j], true))); g.setIndex(new T.BufferAttribute(new Uint32Array(ix), 1));
}
export class Van {
  constructor(m, b, x, xb, own, bare, details) {
    this.m = m; this.details = details; this.own = own; this.bareT = bare; this.g = new T.Group(); this.nodes = {}; this.lit = { hull: { here: u(null), hereK: u(1) }, goods: { here: u(null), hereK: u(1) }, extra: { here: u(null), hereK: u(1) } }; this.roof = [];
    const names = [...new Set([...m.meshes, ...x.meshes].map((e) => e.node))];
    for (const n of names) { const g = this.nodes[n] = new T.Group(), p = PIVOT[n] ?? [0, 0, 0]; g.position.set(...p); g.userData.at = p; this.g.add(g); }
    for (const e of m.meshes) this.piece(e, b, own, bare, details); for (const e of x.meshes) this.piece(e, xb, own, bare, details);
  }
  piece(e, b, own, bare, details) {
    const g = new T.BufferGeometry(), n = e.n, A = (K, off, size, norm, stride = size) => new T.BufferAttribute(new K(b, off, n * stride), stride, norm);
    g.setAttribute('position', A(Uint16Array, e.p, 4, true)); g.setAttribute('normal', A(Int8Array, e.q, 4, true)); g.setAttribute('uv', A(Uint16Array, e.u, 2, true)); g.setAttribute('ub', A(Uint16Array, e.b, 2, true)); g.setAttribute('col', A(Uint8Array, e.c, 4, true)); g.setIndex(new T.BufferAttribute(new (e.xw === 2 ? Uint16Array : Uint32Array)(b, e.x, e.i), 1));
    if (e.m === 'body' && e.node === '' && e.g === 'hull') finer(g, e);
    const f = FEEL[e.m] ?? FEEL.enamel, D = {}, L = this.lit[e.g];
    if (f[1]) D.DETAIL = 1; if (e.g === 'hull') D.HULL = 1; if (e.m === 'body') { D.BODY = 1; D.OLDEN = '1.'; } if (e.st === 0 && e.g !== 'extra' && ['chrome', 'enamel', 'rim', 'trim'].includes(e.m)) D.OLDEN = e.m === 'chrome' ? '1.' : '.8';
    if (['', 'slide', 'doorF', 'doorN', 'roof:boards', 'roof:canoe'].includes(e.node) && [0, 2, 5, 7].includes(e.st)) D.WARP = e.st === 7 ? 2 : e.st === 0 ? 0 : 1; if (e.st === 7 && e.g === 'goods' && e.m === 'black') D.RACK = 1; if (e.node === 'wheel' && e.m === 'rubber') D.TYRE = 1; if (e.m === 'rim') D.RIM = 1; if (e.g === 'hull' && (e.m === 'body' || (e.st === 2 && e.m === 'enamel'))) D.SKIN = 1;
    if (e.st > 0) { D.STEP = e.st; D.GROW = { 2: 'clamp((2.0 - vP.x) / 4.1 * .72 + .28 * fract(vP.y * 5.7 + floor(vP.z * 7.) * .37), 0., .995)', 3: 'clamp((vP.y - .5) / .62 * .30, 0., .40)', 4: '.02 + clamp((vP.y - .5) / .75, 0., 1.) * .30', 5: e.m === 'curtain' ? '(1.72 - vP.y) / .56 * .35' : '.02', 6: e.m === 'carpet' ? '0.' : '.35 + clamp(vP.y / 1.1, 0., 1.) * .45', 7: 'clamp((vP.y - 1.95) / .95, 0., 1.) * .45' }[e.st]; }
    if (e.g === 'hull' && e.st === 2) D.EARLY = '(.34 / (.55 + 1.5 * d * d)) * (.55 + .45 * abs(N0.y)) * (1. - smoothstep(.5, 1., st[3]))'; if (e.st === 3 && e.node !== 'bedding' && (e.m === 'wood' || e.m === 'cotton')) D.EARLY = '.15 * (.6 + .4 * abs(N0.x)) * (1. - smoothstep(.5, 1., st[3])) + 0. * d'; if (e.m === 'carpet') D.EARLY = '.24 * (.6 + .4 * N0.y) * (1. - smoothstep(.9, 1., st[6])) + 0. * d';
    if (e.node === 'bedding') { D.BEDDING = 1; D.GROW = '.62'; } if (e.node === 'junk') D.JUNK = 1; if (e.m === 'carpet') D.CARPET = 1; if (e.m === 'curtain') { D.SHEER = '1.'; D.SWAY = '(1.7 - p.y) * 2.'; } if (e.m === 'leaf') D.SHEER = '.6';
    const warm = 'vec3(1., .56, .24)', glow = { bulb: ['step(.02, lampI) * lampI', `${warm} * 5.5`], strip: ['stripI', `${warm} * 3.4`], shade: ['lampI * .92', 'vec3(1., .55, .25) * 1.25 * (.62 + .5 * smoothstep(1.55, 1.44, vP.y))'], lanternglass: ['lantI', 'vec3(1., .60, .27) * 5.5'], tail: ['headI', 'vec3(1., .03, .02) * 2.4'], lens: ['headI', 'vec3(1., .86, .62) * 5.'] }[e.m];
    if (glow) [D.GLOW, D.GLOWC] = glow; if (e.m === 'glass') D.GLASS = 1; if (e.g === 'hull' && (e.m === 'chrome' || e.m === 'trim')) D.TRIM = 1;
    const tint = u(new C(TINT[e.m] ?? '#ffffff')); if (e.m === 'cupboard' || e.m === 'cushion') tint.value = G.fabricC.value;
    const uni = { pLo: u(new V3(...e.lo)), pSp: u(new V3(...e.sp)), uLo: u(new V2(...e.ulo)), uSp: u(new V2(...e.us)), det: u(details[f[0]]), detS: u(f[1] || 1), detK: u(f[1] ? f[2] : 0), rough: u(f[3]), shine: u(f[4]), metal: u(f[5] ?? 0), tint, here: L.here, hereK: L.hereK, bareT: u(bare), bareK: u(this.m.light['hull-yardbare']), lamps: u(own[e.g].lamps), lampsK: u(this.m.light[`${e.g}-lamps`]), lantT: u(own[e.g].lantern), lantK: u(this.m.light[`${e.g}-lantern`]), ...G };
    const glass = e.m === 'glass', mt = new T.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: uni, defines: D, side: T.DoubleSide, transparent: glass, depthWrite: !glass }), q = new T.Mesh(g, mt); q.frustumCulled = false; q.renderOrder = glass ? 5 : 0; q.name = e.m; q.userData.st = e.st;
    if (glass) (this.panes ??= []).push(mt); const at = PIVOT[e.node] ?? [0, 0, 0];
    if (e.st === 7 && e.g === 'goods') this.roof.push(q);
    q.position.set(-at[0], -at[1], -at[2]); this.nodes[e.node].add(q);
  }
  /** Put the light of a place on the van. */
  use(place) { for (const g of ['hull', 'goods', 'extra']) { this.lit[g].here.value = place[g]; this.lit[g].hereK.value = this.m.light[`${g}-${place.id}`]; } }
  /** Doors, bed and kitchen, each from 0 (shut or folded) to 1. */
  pose(p) {
    for (const m of this.panes) m.depthWrite = G.hide.value > 0;     // a blind hides what is behind it
    const N = this.nodes; N.doorF.rotation.y = p.back * -1.95 * 1; N.doorN.rotation.y = p.back * 1.95; const s = p.side; N.slide.position.set(-1.12 * Math.max(0, (s - 0.12) / 0.88), 0, 0.075 * Math.min(1, s / 0.12)); if (N.kitchen) N.kitchen.position.z = 0.6 * p.kitchen; { const k = p.kitchen, d = Math.min(1, Math.max(0, (k - 0.72) / 0.26)), q = d * d * (3 - 2 * d); N.rail.position.z = 0.3 * k; N.leg1.position.set(0, -0.265 * q, 0.6 * k); N.leg2.position.set(0, -0.518 * q, 0.6 * k); } if (N.bed) N.bed.rotation.x = (1 - p.bed) * -Math.PI * 0.49;
    this.g.position.y = p.bounce ?? 0; this.g.rotation.z = p.rock ?? 0;
  }
  /** The parts that make each owner's van different: wheels and what is tied to the roof. */
  parts(k) { G.wall.value = k.wheels === 'whitewall' ? 1 : 0; G.cases.value = k.load === 'cases' ? 1 : 0; this.nodes.wheel.visible = k.wheels === 'steel' || k.wheels === 'whitewall'; for (const w of ['chunky', 'mag']) this.nodes[`wheel:${w}`].visible = k.wheels === w; for (const l of ['boards', 'canoe']) this.nodes[`roof:${l}`].visible = k.load === l; for (const q of this.roof) q.visible = k.load === 'cases' || (k.load !== 'none' && q.name === 'black'); }
  refresh() { Object.values(this.details).forEach((t) => { t.needsUpdate = true; }); Object.values(this.own).forEach((o) => Object.values(o).forEach((t) => { t.needsUpdate = true; })); this.bareT.needsUpdate = true; this.g.traverse((o) => { if (o.geometry) for (const a of [...Object.values(o.geometry.attributes), o.geometry.index]) a.needsUpdate = true; }); }
}
