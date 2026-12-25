"""A real duvet dropped on the bed, and a blanket thrown over its foot. Kept in sim/duvet.npz."""
import sys, numpy as np, bpy
from body import *
clear(); sc = bpy.context.scene
B0 = (-1.94, .06, -.765, .285); TOPY = .95
def hard(q, th=.006, fr=60): o = give(q, 'h'); o.modifiers.new('k', 'COLLISION'); o.collision.thickness_outer = th; o.collision.cloth_friction = fr; return o
def cloth(o, mass, stiff, bend, dist, shrink=0, q=7):
    m = o.modifiers.new('c', 'CLOTH'); s = m.settings; s.quality = q; s.mass = mass; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * .4; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = s.shear_damping = 6; s.air_damping = 1.5; s.shrink_min = shrink; k = m.collision_settings; k.distance_min = dist; k.collision_quality = 3; k.use_self_collision = True; k.self_distance_min = .006; m.point_cache.frame_end = F; return m
F = 60; sc.frame_end = F
x0, x1, z0, z1 = B0
hard(box(x1 - x0 - .02, .15, z1 - z0 - .02, .035, 4).move((x0 + x1) / 2, .80, (z0 + z1) / 2)); hard(box(x1 - x0, .24, z1 - z0, .005).move((x0 + x1) / 2, .56, (z0 + z1) / 2)); hard(box(2.4, 1.2, .02, 0).move(-.9, .5, -.80)); hard(box(3, .02, 2, 0).move(-1, .48, 0)); hard(box(.02, 1.2, 2, 0).move(-1.985, .5, 0))
nu, nv = 104, 78; R = np.random.default_rng(3); ph = R.random(8) * 6.28; W_ = 1.27; L_ = 1.52
def f(u, v):
    x = -1.95 + u * L_; z = -.745 + v * W_; e = .014 * np.sin(u * 15 + ph[0] + v * 5) + .012 * np.sin(u * 7 - v * 13 + ph[1]) + .010 * np.sin(u * 27 + ph[2] - v * 11) + .008 * np.sin(v * 31 + u * 9 + ph[3])
    xx = x + .05 * np.sin(v * 9 + 1) * u; return (xx, 1.02 + e, z)
q = sheet(f, nu, nv, '#ffffff', 'duvet', (L_, W_)); o = give(q, 'duvet'); cloth(o, .55, 14, 3.5, .012, -.07); o.modifiers.new('k', 'COLLISION'); o.collision.thickness_outer = .018; o.collision.cloth_friction = 60
nu2, nv2 = 34, 86; L2 = .50; W2 = 1.33
def g(u, v): return (-1.80 + u * L2 + .10 * (v - .5) + .02 * np.sin(v * 8), 1.13 + .012 * np.sin(v * 22 + u * 5) + .01 * np.sin(u * 13 + v * 7), -.74 + v * W2)
t = sheet(g, nu2, nv2, '#ffffff', 'throw', (L2, W2)); ot = give(t, 'throw'); cloth(ot, .35, 10, 1.0, .010, -.03)
for fr in range(1, F + 1): sc.frame_set(fr)
dg = bpy.context.evaluated_depsgraph_get()
def grab(o): e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); return UNB(v.reshape(-1, 3))
def smoothed(v, n, m, k=1):
    a = v.reshape(n + 1, m + 1, 3)
    for _ in range(k): b = a.copy(); b[1:-1, 1:-1] = a[1:-1, 1:-1] * .5 + (a[2:, 1:-1] + a[:-2, 1:-1] + a[1:-1, 2:] + a[1:-1, :-2]) * .125; a = b
    return a.reshape(-1, 3)
q.v = smoothed(grab(o), nu, nv, 2); t.v = smoothed(grab(ot), nu2, nv2, 1)
# feather filling: thicker in the middle of each stitched square
uv = q.uv; puff = np.abs(np.sin(uv[:, 0] / .30 * np.pi) * np.sin(uv[:, 1] / .30 * np.pi)) ** .45; N = np.zeros_like(q.v)
for fc in q.f: p = q.v[list(fc)]; N[list(fc)] += np.cross(p[2] - p[0], p[3] - p[1])
N /= np.linalg.norm(N, axis=1)[:, None]; up = q.copy(); s = 1 if N[:, 1].mean() > 0 else -1; edge = np.minimum.reduce([uv[:, 0], L_ - uv[:, 0], uv[:, 1], W_ - uv[:, 1]]); th = .004 + .026 * puff * ss(0, .08, edge); n = len(q.v); g2 = q.v + N * s * th[:, None]; lo = q.v - N * s * .004
E = {}
for fc in q.f:
    for a, b in zip(fc, fc[1:] + fc[:1]): E[a, b] = 1
rimf = [(b, a, a + n, b + n) for a, b in E if (b, a) not in E]; D = M(np.vstack([g2, lo]), q.f + [tuple(i + n for i in c[::-1]) for c in q.f] + rimf, np.vstack([uv, uv]))
if s < 0: D.flip()
T = solid(t, .007); T.v[:, 1] += .010
def pack(m): return np.array([c if len(c) == 4 else c + c[-1:] for c in m.f])
np.savez_compressed(HERE / 'sim/duvet.npz', v=D.v.astype('f4'), f=pack(D), uv=D.uv, tv=T.v.astype('f4'), tf=pack(T), tuv=T.uv); print('duvet', D.v.min(0), D.v.max(0), 'throw', T.v.min(0), T.v.max(0))
