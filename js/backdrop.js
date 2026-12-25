// The place outside. Each one was photographed inside Blender from where the camera stands and once all the way round, and is laid back over the ground here, so it shifts properly as you look round.
import * as T from '../vendor/three.js';
import { tex, quadPass } from './van.js';
import { at } from './files.js';
const u = (value) => ({ value });
export async function loadPlace(base, id, small) {
  const dir = small ? 's/' : '', [k, inn, pano, hull, goods, extra, orbit] = await Promise.all([fetch(at(`${base}view/${id}.json`)).then((r) => r.json()), tex(`${base}view/${dir}${id}-in.webp`), tex(`${base}view/${id}-pano.webp`, { mip: 1, round: 1 }), tex(`${base}light/${dir}hull-${id}.webp`), tex(`${base}light/${dir}goods-${id}.webp`), tex(`${base}light/${dir}extra-${id}.webp`), tex(`${base}view/${dir}${id}-orbit.webp`, { round: 1 })]);
  return { id, k, in: inn, pano, orbit, hull, goods, extra, all: [inn, pano, hull, goods, extra, orbit] };
}
/** Where the ground stops: walls in the yard, the edge of the roof in the city, the slope in the snow. Least x and z, then most. */
const EDGES = { snow: [-15, -400, 400, 400], yard: [-4.75, -4.45, 16, 16.5], city: [-7.6, -7.2, 24, 22] };
export class Backdrop {
  constructor(time) {
    this.mat = quadPass(`varying vec2 v; uniform sampler2D inn, pano, orbit; uniform vec3 kk, eyeI, eyeO, cam, lift; uniform vec4 spanI, spanO, lim; uniform float kO; uniform mat4 inv; uniform float inside, time, box; uniform int kind;
      vec3 cube(vec3 c){ return c * c * c; }
      vec4 plate(sampler2D t, vec3 d, vec4 s, float k){ float a = atan(d.z, d.x) - s.x; a = mod(a + 3.14159265, 6.2831853) - 3.14159265; vec2 q = vec2(a / s.y + .5, (asin(clamp(d.y, -1., 1.)) + s.w) / (s.z + s.w)); vec2 e = smoothstep(vec2(0.), vec2(.03), q) * smoothstep(vec2(0.), vec2(.03), 1. - q); return vec4(cube(textureLod(t, clamp(q, .001, .999), 0.).rgb) * k, e.x * e.y); }
      float shore(vec2 p){ return min(p.y + 5.6 + .5 * sin(p.x * .45) + .03 * pow(max(p.x, 0.), 1.3), p.x + 6.6 + .5 * sin(p.y * .5 + 1.) - .02 * pow(max(p.y, 0.), 1.4)); }
      void main(){ vec4 h = inv * vec4(v * 2. - 1., 1., 1.); vec3 d = normalize(h.xyz / h.w - cam); float t = 90.; if (d.y < 0.) t = min(t, -cam.y / d.y); if (d.x < 0. && cam.x > lim.x) t = min(t, (lim.x - cam.x) / d.x); if (d.z < 0. && cam.z > lim.y) t = min(t, (lim.y - cam.z) / d.z); if (d.x > 0.) t = min(t, (lim.z - cam.x) / d.x); if (d.z > 0.) t = min(t, (lim.w - cam.z) / d.z); // walls only stand in the way from the inside
        vec3 P = cam + d * t; if (box > .5 && P.y < .02) { if (P.x < lim.x) P.x = 2. * lim.x - P.x; if (P.z < lim.y) P.z = 2. * lim.y - P.z; } vec3 dI = normalize(P - eyeI), dO = normalize(P - eyeO);
        if (kind == 1 && d.y < 0.) { float s = (-.42 - cam.y) / d.y; vec2 w = cam.xz + d.xz * s; float m = smoothstep(-.2, -1.6, shore(w)) * smoothstep(400., 60., s); float n = sin(w.x * 2.1 + time * 1.1 + sin(w.y * 1.3 + time * .7) * 1.6) * .5 + sin(w.y * 3.3 - time * 1.4 + w.x * .8) * .5; vec3 o = vec3(0., n * .0016 * m * clamp(12. / s, .25, 1.), 0.); dI = normalize(dI + o); dO = normalize(dO + o); }
        vec2 q = vec2(atan(d.z, d.x) / 6.2831853 + .5, asin(clamp(d.y, -1., 1.)) / 3.14159265 + .5); vec3 c = cube(textureLod(pano, q, 0.).rgb) * kk.z; vec4 i = plate(inn, dI, spanI, kk.y); float oa = 1. - inside; if (oa > 0.) { vec2 s = vec2(atan(dO.z, dO.x) / 6.2831853 + .5, (asin(clamp(dO.y, -1., 1.)) + spanO.w) / (spanO.z + spanO.w)); float f = smoothstep(0., .04, 1. - s.y); c = mix(c, cube(textureLod(orbit, vec2(s.x, clamp(s.y, .001, .999)), 0.).rgb) * kO, f * oa); } { vec2 w = max(abs(P.xz - vec2(-.02, 0.)) - vec2(1.86, .92), 0.); if (P.y < .02) c *= mix(.10, 1., smoothstep(0., .36, length(w))); } c = mix(c, i.rgb, i.a * inside); gl_FragColor = vec4(c * lift, 1.); }`,
    { inn: u(null), pano: u(null), kk: u(new T.Vector3()), eyeI: u(new T.Vector3()), cam: u(new T.Vector3()), lift: u(new T.Vector3(1, 1, 1)), spanI: u(new T.Vector4()), orbit: u(null), eyeO: u(new T.Vector3()), spanO: u(new T.Vector4()), lim: u(new T.Vector4()), kO: u(1), inv: u(new T.Matrix4()), inside: u(0), time, box: u(0), kind: u(0) });
    const m = this.mesh = new T.Mesh(new T.PlaneGeometry(2, 2), this.mat); m.frustumCulled = false; m.renderOrder = -10;
  }
  use(p) { const U = this.mat.uniforms, k = p.k; U.inn.value = p.in; U.pano.value = p.pano; U.orbit.value = p.orbit; U.eyeO.value.set(...k.orbit.eye); U.spanO.value.set(...k.orbit.span); U.kO.value = k.orbit.k; U.kk.value.set(1, k.in.k, k.pano.k); U.eyeI.value.set(...k.in.eye); U.spanI.value.set(...k.in.span); U.box.value = p.id === 'yard' ? 1 : 0; U.lim.value.set(...(EDGES[p.id] ?? [-400, -400, 400, 400])); U.kind.value = p.id === 'lake' ? 1 : 0; }
  look(cam, inside) { const U = this.mat.uniforms; U.cam.value.copy(cam.position); U.inv.value.multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); U.inside.value = inside; }
}
/** Snow, fine rain and drifting pollen. They stay outside the van. */
export class Air {
  constructor(time, small) {
    const n = small ? 900 : 1800, p = new Float32Array(n * 4); for (let i = 0; i < p.length; i++) p[i] = Math.random(); const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('r', new T.InstancedBufferAttribute(p, 4)); g.instanceCount = n;
    this.u = { time, kind: u(0), amount: u(0), col: u(new T.Vector3(1, 1, 1)), mid: u(new T.Vector3()) };
    this.mesh = new T.Mesh(g, new T.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, vertexShader: `attribute vec4 r; uniform float time, kind, amount; uniform vec3 mid; varying vec2 q; varying float a;
      void main(){ vec3 S = vec3(13., 5.5, 13.), p = r.xyz * S; float sp = kind < 1.5 ? .55 + .5 * r.w : kind < 2.5 ? 7. + 2. * r.w : -.03; p.y = mod(p.y - time * sp, S.y); if (kind < 1.5) p.xz += vec2(sin(time * .7 + r.w * 40.), cos(time * .5 + r.w * 70.)) * .25 + vec2(time * .16, 0.); if (kind > 2.5) p += vec3(sin(time * .3 + r.w * 50.), sin(time * .2 + r.x * 30.) * .4, cos(time * .25 + r.w * 90.)) * .5; p.xz = mod(p.xz, S.xz) - S.xz * .5 + mid.xz; p.y -= .1;
        a = step(r.w * .999, amount); if (abs(p.x) < 2.25 && abs(p.z) < 1.0 && p.y < 2.9) a = 0.; float d = distance(p, cameraPosition); a *= smoothstep(.7, 1.6, d); if (kind > 2.5) a *= .35 + .65 * pow(.5 + .5 * sin(time * 1.2 + r.x * 60.), 3.);
        float s = kind < 1.5 ? .007 + .009 * r.x : kind < 2.5 ? .0022 : .0032; vec4 V = viewMatrix * vec4(p, 1.); vec2 o = position.xy * s; if (kind > 1.5 && kind < 2.5) o.y = position.y * .09; V.xy += o; q = position.xy; gl_Position = projectionMatrix * V; }`,
    fragmentShader: `varying vec2 q; varying float a; uniform vec3 col; uniform float kind; void main(){ if (a < .01) discard; float k = kind > 1.5 && kind < 2.5 ? max(0., 1. - q.x * q.x) * max(0., 1. - q.y * q.y) * .30 : smoothstep(1., .2, length(q)); gl_FragColor = vec4(col, k * a); }` })); this.mesh.frustumCulled = false; this.mesh.renderOrder = 8;
  }
  use(id) { const s = { yard: [0, 0, [1, 1, 1]], lake: [3, 0.10, [2.6, 1.7, 0.8]], snow: [1, 0.85, [0.75, 0.72, 0.95]], city: [2, 0.6, [0.42, 0.40, 0.55]] }[id]; this.u.kind.value = s[0]; this.u.amount.value = s[1]; this.u.col.value.set(...s[2]); this.mesh.visible = s[1] > 0; }
}
