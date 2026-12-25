"""The van's body: a loft of rounded rings that every window, door and trim line is cut from, so everything fits.
Front of the van is +x, the pavement side is +z, up is y. Metres."""
import numpy as np, bpy, pathlib
from collections import defaultdict
from kit import *
HERE = pathlib.Path(__file__).parent
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
L, W, Y0, BELT, SHOULD, TOP = 2.1, .86, .30, 1.10, 1.80, 1.965
def inset(y):
    """How far the side leans in at this height."""
    y = np.asarray(y, float); d = .055 * (1 - ss(Y0, Y0 + .09, y)); d = d + np.where(y > BELT, (y - BELT) * .1 + .006 * ss(BELT, BELT + .012, y), 0)
    t = np.clip((y - SHOULD) / (TOP - SHOULD), 0, 1); return d + .17 * (1 - np.sqrt(np.clip(1 - t * t, 0, 1)))
def nose(y): y = np.asarray(y, float); return np.where(y > BELT, (y - BELT) * .46, .06 * ((BELT - y) / .8) ** 2)
def ring(y, off=0.):
    d = float(inset(y)) + off; a, b = L - d, W - d; rf, rr = max(.32 - off, .02), max(.15 - off, .02); p = []
    def line(p0, p1, n): return [p0 + (p1 - p0) * i / n for i in range(n)]
    def arc(cx, cz, r, a0, n): return [np.array([cx + r * np.cos(t), cz + r * np.sin(t)]) for t in np.linspace(a0, a0 + np.pi / 2, n, endpoint=False)]
    q = np.array; p += line(q([a, -(b - rf)]), q([a, b - rf]), 16) + arc(a - rf, b - rf, rf, 0, 14) + line(q([a - rf, b]), q([-a + rr, b]), 56) + arc(-a + rr, b - rr, rr, np.pi / 2, 10) + line(q([-a, b - rr]), q([-a, -b + rr]), 20) + arc(-a + rr, -b + rr, rr, np.pi, 10) + line(q([-a + rr, -b]), q([a - rf, -b]), 56) + arc(a - rf, -b + rf, rf, 1.5 * np.pi, 14)
    p = np.array(p); x = p[:, 0] - float(nose(y)) * ss(.5, 1.95, p[:, 0]); return np.c_[x, np.full(len(p), y), p[:, 1]]
def solid_body(off=0., y0=Y0):
    top = TOP - off; ys = np.r_[np.linspace(y0, y0 + .1, 5), np.linspace(y0 + .1, BELT - .005, 9)[1:], BELT, BELT + .012, np.linspace(BELT + .012, SHOULD, 9)[1:], SHOULD + (top - SHOULD) * np.sin(np.linspace(0, np.pi / 2, 9)[1:])]
    R = [ring(y, off) for y in ys]; c = np.array([-.18, 0, 0]); last = R[-1]
    for t in (.94, .85, .7, .5, .28, .1): q = c + (last - c) * [t, 1, t]; q[:, 1] = top + .035 * (1 - t * t); R.append(q)
    n = len(last); v = np.vstack(R + [[[c[0], y0, 0]], [[c[0], top + .035, 0]]]); f = []; m = len(R)
    for i in range(m - 1):
        for j in range(n): k = (j + 1) % n; f.append((i * n + j, (i + 1) * n + j, (i + 1) * n + k, i * n + k))
    for j in range(n): k = (j + 1) % n; f.append((m * n, j, k)); f.append((m * n + 1, (m - 1) * n + k, (m - 1) * n + j))
    return right(M(v, f, None, '#ffffff', 'body', smooth=34))
def volume(q):
    s = 0
    for f in q.f:
        for k in range(1, len(f) - 1): s += q.v[f[0]] @ np.cross(q.v[f[k]], q.v[f[k + 1]])
    return s / 6
def right(q): return q.flip() if volume(q) < 0 else q
def rounded(pts, r, n=6):
    """A polygon with its corners rounded off."""
    p = np.array(pts, float); o = []; k = len(p); r = np.broadcast_to(r, k)
    for i in range(k):
        a, b, c = p[i - 1], p[i], p[(i + 1) % k]; u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b); t = r[i] / np.tan(np.arccos(np.clip(u @ w, -1, 1)) / 2); A, C = b + u * t, b + w * t
        for s in np.linspace(0, 1, n + 1): o.append((1 - s) ** 2 * A + 2 * s * (1 - s) * (b * .82 + (A + C) * .09) + s * s * C)
    return np.array(o)
def rect(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def prism(loop, axis, a, b, c='#ffffff', m='body'):
    """Push a flat outline along an axis. For z the outline is (x, y); for x it is (z, y); for y it is (x, z)."""
    n = len(loop); at = lambda t: {'z': np.c_[loop[:, 0], loop[:, 1], np.full(n, t)], 'x': np.c_[np.full(n, t), loop[:, 1], loop[:, 0]], 'y': np.c_[loop[:, 0], np.full(n, t), loop[:, 1]]}[axis]
    f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]; return right(M(np.vstack([at(a), at(b)]), f, None, c, m, smooth=34))
def cut(q, others, op='DIFFERENCE'):
    o = give(q, 'a'); obs = []
    for c in others:
        k = give(c, 'k'); obs.append(k); d = o.modifiers.new('b', 'BOOLEAN'); d.operation = op; d.object = k; d.solver = 'EXACT'
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); f = [tuple(p.vertices) for p in me.polygons]; r = M(UNB(v.reshape(-1, 3)), f, None, '#ffffff', q.m, q.node, q.smooth); e.to_mesh_clear()
    for x in [o] + obs: bpy.data.objects.remove(x)
    return r
def loopline(pts, off=.0, side=1):
    """Lay an (x, y) outline on the side of the van."""
    p = np.array(pts); return np.c_[p[:, 0], p[:, 1], side * (W - inset(p[:, 1]) + off)]
def closed(p): return np.vstack([p, p[:2]])
def wire(path, r, m='rubber', c='#17181a', k=6, node='', loop=True): return tube(closed(path) if loop else path, r, k, c, m, cap=not loop).tag(node)
def letters(s, font, size, depth, c='#ffffff', m='signface', gap=1.0, bevel=0.0):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.font = bpy.data.fonts.load(str(HERE / 'fonts' / font)); cu.size = size; cu.extrude = depth / 2; cu.space_character = gap; cu.align_x = 'CENTER'; cu.resolution_u = 5; cu.bevel_depth = bevel; cu.bevel_resolution = 1
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); f = [tuple(p.vertices) for p in me.polygons]; q = M(v.reshape(-1, 3), f, None, c, m, smooth=30); bpy.data.objects.remove(o); return q
