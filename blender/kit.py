"""Small modelling kit. Everything is written in the page's own axes (x right, y up, z towards you), in metres,
and turned round for Blender only when it is handed over."""
import numpy as np, bpy, bmesh
rng = np.random.default_rng(7)

def srgb(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

class M:
    """A mesh: points, faces, optional uv per point, colour, material name and which moving part it belongs to."""
    def __init__(s, v, f, uv=None, c='#ffffff', m='paint', node='', smooth=40):
        s.v = np.asarray(v, float).reshape(-1, 3); s.f = [tuple(int(i) for i in q) for q in f]
        s.uv = None if uv is None else np.asarray(uv, float).reshape(-1, 2)
        s.c = np.tile(srgb(c), (len(s.v), 1)) if isinstance(c, str) else np.asarray(c, float)
        s.m, s.node, s.smooth, s.vid = m, node, smooth, None
    def copy(s):
        q = M(s.v.copy(), s.f, None if s.uv is None else s.uv.copy(), s.c.copy(), s.m, s.node, s.smooth); q.vid = s.vid; return q
    def map(s, k=1.0, along='x'):
        """Lay the texture on by position so grain runs true. k is how many metres one tile covers. Splits faces apart where the side changes."""
        v, f, uv, c = [], [], [], []
        seen = {}
        for q in s.f:
            p = s.v[list(q)]; n = np.cross(p[1] - p[0], p[2] - p[0]); a = np.abs(n); ax = 1 if a[1] >= a[0] and a[1] >= a[2] else 2 if a[2] >= a[0] else 0
            r = []
            for i in q:
                key = (i, ax)
                if key not in seen:
                    x, y, z = s.v[i]; u = {1: (x, z), 2: (x, y), 0: (z, y)}[ax]
                    if along == 'y' and ax != 1: u = u[::-1]
                    if along == 'z' and ax == 1: u = u[::-1]
                    seen[key] = len(v); v.append(s.v[i]); uv.append((u[0] / k, u[1] / k)); c.append(s.c[i])
                r.append(seen[key])
            f.append(tuple(r))
        s.v, s.f, s.uv, s.c = np.array(v), f, np.array(uv), np.array(c); s.welded = True; return s
    def move(s, x=0, y=0, z=0): s.v = s.v + np.array([x, y, z]); return s
    def scale(s, x, y=None, z=None): s.v = s.v * np.array([x, x if y is None else y, x if z is None else z]); return s
    def rot(s, x=0, y=0, z=0):
        for a, (i, j) in ((x, (1, 2)), (y, (2, 0)), (z, (0, 1))):
            if a: c, q = np.cos(a), np.sin(a); p = s.v.copy(); s.v[:, i] = p[:, i] * c - p[:, j] * q; s.v[:, j] = p[:, i] * q + p[:, j] * c
        return s
    def tag(s, node): s.node = node; return s
    def flip(s): s.f = [q[::-1] for q in s.f]; return s

def join(ms):
    v, f, uv, c, n = [], [], [], [], 0
    for m in ms:
        v.append(m.v); f += [tuple(i + n for i in q) for q in m.f]; uv.append(np.zeros((len(m.v), 2)) if m.uv is None else m.uv); c.append(m.c); n += len(m.v)
    return M(np.vstack(v), f, np.vstack(uv), np.vstack(c), ms[0].m, ms[0].node, ms[0].smooth)

def box(w, h, d, r=.006, n=2, c='#ffffff', m='paint', k=1.0, along='x'):
    """A box with softened edges, standing on y = 0."""
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=(w, h, d), verts=b.verts)
    if r: bmesh.ops.bevel(b, geom=b.edges[:], offset=min(r, w / 2.05, h / 2.05, d / 2.05), segments=n, profile=.5, affect='EDGES')
    b.verts.index_update(); q = M([p.co[:] for p in b.verts], [[p.index for p in f.verts] for f in b.faces], None, c, m, smooth=50); b.free()
    return q.move(0, h / 2).map(k, along)

def lathe(p, n=48, c='#ffffff', m='ceramic', smooth=45, arc=1.0):
    """Turn a profile of (radius, height) points, listed from the bottom outside upwards."""
    p = np.array(p, float); k = len(p); v, uv, f = [], [], []; ln = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    for i in range(n + 1):
        a = i / n * 2 * np.pi * arc
        for j in range(k): v.append((p[j, 0] * np.sin(a), p[j, 1], p[j, 0] * np.cos(a))); uv.append((i / n, ln[j] / ln[-1]))
    for i in range(n):
        for j in range(k - 1):
            a, b = i * k + j, (i + 1) * k + j; q = [a, b, b + 1, a + 1]
            if p[j, 0] < 1e-6: q = [a, b + 1, a + 1]
            elif p[j + 1, 0] < 1e-6: q = [a, b, a + 1]
            f.append(q)
    return M(v, f, uv, c, m, smooth=smooth)

def curve(pts, n):
    """A smooth line through the points."""
    p = np.array(pts, float); k = len(p); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for t in np.linspace(0, k - 1 - 1e-9, n):
        i = int(t); u = t - i; a, b, c, d = p[i:i + 4]
        o.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(o)

def tube(path, r, k=10, c='#ffffff', m='brass', cap=True, uvk=.1):
    p = np.asarray(path, float); n = len(p); r = np.broadcast_to(r, n) if np.ndim(r) else np.full(n, r); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    u = np.cross(T[0], [0, 1, 0] if abs(T[0][1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v, uv, f = [], [], []; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for i in range(n):
        u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u)
        for j in range(k): a = j / k * 2 * np.pi; v.append(p[i] + r[i] * (u * np.cos(a) + w * np.sin(a))); uv.append((j / k * r[i] * 6.28 / uvk, L[i] / uvk))
    for i in range(n - 1):
        for j in range(k): a, b = i * k + j, i * k + (j + 1) % k; f.append((a, b, b + k, a + k))
    if cap: f.append(tuple(range(k))[::-1]); f.append(tuple((n - 1) * k + j for j in range(k)))
    return M(v, f, uv, c, m, smooth=60)

def sheet(fn, nu, nv, c='#ffffff', m='paper', uvk=(1, 1)):
    v = [fn(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]; uv = [(i / nu * uvk[0], j / nv * uvk[1]) for i in range(nu + 1) for j in range(nv + 1)]
    f = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
    return M(v, f, uv, c, m, smooth=180)

def solid(q, t):
    """Give a sheet some thickness, closing its open edges."""
    v = q.v; N = np.zeros_like(v)
    for f in q.f: p = v[list(f)]; n = np.cross(p[1] - p[0], p[2] - p[0]) if len(f) == 3 else np.cross(p[2] - p[0], p[3] - p[1]); N[list(f)] += n
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; n = len(v); E = {}
    for f in q.f:
        for a, b in zip(f, f[1:] + f[:1]): E[(a, b)] = 1
    rim = [(b, a, a + n, b + n) for a, b in E if (b, a) not in E]
    o = M(np.vstack([v + N * t / 2, v - N * t / 2]), q.f + [tuple(i + n for i in f[::-1]) for f in q.f] + rim, None if q.uv is None else np.vstack([q.uv, q.uv]), np.vstack([q.c, q.c]), q.m, q.node, q.smooth)
    if q.vid is not None: o.vid = np.r_[q.vid, q.vid]
    return o

# ---------- handing over to Blender ----------
B = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
UNB = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)
MATS = {}
def material(name, kind):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; nt.links.new(a.outputs[0], b.inputs['Base Color'])
    rough = {'ceramic': .25, 'glass': .05, 'brass': .3, 'iron': .55, 'paint': .45, 'wood': .5, 'wax': .5}.get(kind, .9); b.inputs['Roughness'].default_value = rough
    if kind == 'brass': b.inputs['Metallic'].default_value = 1
    if kind in ('sheer', 'shade', 'petal', 'leaf'): # light comes through
        t = nt.nodes.new('ShaderNodeBsdfTranslucent'); d = nt.nodes.new('ShaderNodeBsdfDiffuse'); x = nt.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value = {'sheer': .5, 'shade': .55}.get(kind, .4)
        for q in (t, d): nt.links.new(a.outputs[0], q.inputs['Color'])
        nt.links.new(d.outputs[0], x.inputs[1]); nt.links.new(t.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    MATS[name] = m; return m
def give(q, name, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata(B(q.v).tolist(), [], q.f); me.update()
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.c_[q.c, np.ones(len(q.c))].astype('f4').ravel())
    if q.uv is not None:
        li = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', li); u = me.uv_layers.new(name='tex'); u.data.foreach_set('uv', q.uv[li].astype('f4').ravel())
    va = me.attributes.new('vid', 'INT', 'POINT'); va.data.foreach_set('value', (np.full(len(q.v), -1) if q.vid is None else q.vid).astype('i4'))
    me.materials.append(material(q.m, q.m)); o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); return o
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear()
