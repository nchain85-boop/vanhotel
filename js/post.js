// The camera's finishing: soft focus, light that spills a little, film colour, and the dissolve between seasons.
import * as T from '../vendor/three.js';
import { quadPass } from './van.js';
const u = (value) => ({ value }), FILM = `vec3 film(vec3 c){ // after AgX by Troy Sobotka, with more bite
  const mat3 I = mat3(.842479, .0423283, .0423757, .0784336, .878469, .0784336, .0792237, .0791661, .879143), O = mat3(1.19687, -.0528969, -.0529716, -.0980209, 1.1519, -.0980434, -.0990297, -.0989612, 1.15107);
  c = I * max(c, 0.); c = clamp((log2(max(c, 1e-10)) + 12.47393) / 16.5, 0., 1.); vec3 x = c * c, y = x * x; c = 15.5 * y * x - 40.14 * y * c + 31.96 * y - 6.868 * x * c + .4298 * x + .1191 * c - .00232; c = pow(max(c, 0.), vec3(1.2)); float l = dot(c, vec3(.2126, .7152, .0722)); c = l + (c - l) * 1.07; c = O * c; return clamp(c, 0., 1.); }`;
export class Post {
  constructor(r) {
    this.r = r; this.cam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.q = new T.Mesh(new T.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.s = new T.Scene(); this.s.add(this.q); const rt = (o = {}) => new T.WebGLRenderTarget(4, 4, { type: T.HalfFloatType, depthBuffer: false, ...o });
    this.main = rt({ samples: 4, depthBuffer: true }); this.main.depthTexture = new T.DepthTexture(4, 4, T.UnsignedIntType); this.b = [0, 1, 2, 3].map(() => [rt(), rt()]); this.sf = [rt(), rt()]; this.snap = new T.WebGLRenderTarget(4, 4, { depthBuffer: false });
    this.down = quadPass('varying vec2 v; uniform sampler2D t; uniform vec2 px; uniform float cut; void main(){ vec3 c = vec3(0.); for (int i = 0; i < 4; i++) { vec2 o = vec2(i < 2 ? -1. : 1., i == 0 || i == 2 ? -1. : 1.) * px; c += min(texture2D(t, v + o).rgb, vec3(12.)); } c *= .25; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(cut > 0. ? c * smoothstep(cut, cut * 2.5, l) : c, 1.); }', { t: u(null), px: u(new T.Vector2()), cut: u(0) });
    this.blur = quadPass('varying vec2 v; uniform sampler2D t; uniform vec2 d; void main(){ vec4 c = texture2D(t, v) * .227; c += (texture2D(t, v + d * 1.385) + texture2D(t, v - d * 1.385)) * .316; c += (texture2D(t, v + d * 3.231) + texture2D(t, v - d * 3.231)) * .0703; gl_FragColor = c; }', { t: u(null), d: u(new T.Vector2()) });
    this.end = quadPass(`varying vec2 v; uniform sampler2D c, dp, b0, b1, b2, b3, soft, old; uniform vec2 nf; uniform float expo, dof, foc, bloom, time, turn, asp, vig, dim; uniform vec3 tint, shad; ${FILM}
      float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); } float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h21(i), h21(i + vec2(1., 0.)), f.x), mix(h21(i + vec2(0., 1.)), h21(i + 1.), f.x), f.y); }
      void main(){ vec3 h = texture2D(c, v).rgb; if (dof > .01) { float k = texture2D(dp, v).x, z = nf.x * nf.y / (nf.y - k * (nf.y - nf.x)); float q = smoothstep(.05, .55, abs(1. / foc - 1. / z) * foc * 1.5) * dof; h = mix(h, texture2D(soft, v).rgb, q); }
        h += (texture2D(b0, v).rgb * .3 + texture2D(b1, v).rgb * .3 + texture2D(b2, v).rgb * .3 + texture2D(b3, v).rgb * .3) * bloom; vec2 p = v - .5; h *= 1. - vig * dot(p, p) * 1.25; h *= expo; h = film(h); float l = dot(h, vec3(.2126, .7152, .0722)); h = mix(h * shad, h * tint, smoothstep(0., .7, l)); h += (h21(gl_FragCoord.xy + fract(time * 7.) * 91.) - .5) * .022 * (1. - l * .6); h *= 1. - dim;
        if (turn < 1.) { vec2 q = vec2(p.x * asp, p.y); float n = vn(q * 5.) * .5 + vn(q * 13.) * .3 + vn(q * 37.) * .2, d = length(q * vec2(.9, .75)) + (n - .5) * .55, k = smoothstep(turn * 1.75 - .32, turn * 1.75 - .02, d); h = mix(h, texture2D(old, v).rgb, k); }
        gl_FragColor = vec4(clamp(h, 0., 1.), 1.); }`, { c: u(null), dp: u(null), b0: u(null), b1: u(null), b2: u(null), b3: u(null), soft: u(null), old: u(this.snap.texture), nf: u(new T.Vector2()), expo: u(1), dof: u(0), foc: u(3), bloom: u(0.12), time: u(0), turn: u(1), asp: u(1), vig: u(0.55), dim: u(0), tint: u(new T.Vector3(1, 1, 1)), shad: u(new T.Vector3(1, 1, 1)) });
  }
  size(w, h) { w = Math.max(4, w | 0); h = Math.max(4, h | 0); if (w === this.w && h === this.h) return; this.w = w; this.h = h; this.main.setSize(w, h); this.sf.forEach((t) => t.setSize(w >> 2, h >> 2)); this.b.forEach((p, i) => p.forEach((t) => t.setSize(Math.max(2, w >> (i + 2)), Math.max(2, h >> (i + 2))))); this.end.uniforms.asp.value = w / h; }
  pass(m, t) { this.q.material = m; this.r.setRenderTarget(t); this.r.render(this.s, this.cam); }
  twice(a, b, k) { const B = this.blur.uniforms; B.t.value = a.texture; B.d.value.set(k / a.width, 0); this.pass(this.blur, b); B.t.value = b.texture; B.d.value.set(0, k / a.height); this.pass(this.blur, a); }
  render(scene, cam, o, target = null) {
    const r = this.r, E = this.end.uniforms, D = this.down.uniforms; r.setRenderTarget(this.main); r.clear(); r.render(scene, cam); let src = this.main;
    this.b.forEach(([a, b], i) => { D.t.value = src.texture; D.cut.value = i ? 0 : 1.6 / o.expo; D.px.value.set(0.5 / src.width, 0.5 / src.height).multiplyScalar(i ? 1 : 2); this.pass(this.down, a); this.twice(a, b, 1); if (i) this.twice(a, b, 1.8); src = a; E[`b${i}`].value = a.texture; });
    if (o.dof > 0.01) { D.t.value = this.main.texture; D.cut.value = 0; D.px.value.set(1 / this.w, 1 / this.h); this.pass(this.down, this.sf[0]); this.twice(this.sf[0], this.sf[1], 0.8); this.twice(this.sf[0], this.sf[1], 1.5); E.soft.value = this.sf[0].texture; }
    E.c.value = this.main.texture; E.dp.value = this.main.depthTexture; E.nf.value.set(cam.near, cam.far); E.expo.value = o.expo; E.dof.value = o.dof; E.foc.value = o.foc; E.time.value = o.time; E.turn.value = o.turn ?? 1; E.bloom.value = o.bloom; E.dim.value = o.dim ?? 0; E.tint.value.copy(o.tint); E.shad.value.copy(o.shad); this.pass(this.end, target); r.setRenderTarget(null);
  }
  /** Keep the last picture so the next season can dissolve out of it. */
  keep() { this.snap.setSize(this.w, this.h); const E = this.end.uniforms, t = E.turn.value; E.turn.value = 1; E.old.value = this.main.texture; this.pass(this.end, this.snap); E.turn.value = t; E.old.value = this.snap.texture; this.r.setRenderTarget(null); }
}
