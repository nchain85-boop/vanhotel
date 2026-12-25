"""The four places the hotel is parked: the yard where the van was bought, a lake at sunrise, a snowy pass at dusk and a wet city rooftop at night.
scene(place) adds everything that is not the van. Page axes: x along the van (front +x), y up, z towards the viewer. The back doors look towards -x."""
import sys, numpy as np, bpy, mathutils
from scipy.ndimage import map_coordinates, spline_filter
from kit import *
import kit
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
R = np.random.default_rng(12); GRID = np.random.default_rng(99).uniform(-1, 1, (256, 256))
GRID = spline_filter(GRID, order=3, mode='grid-wrap')
def vn(x, z, f=1., k=0):
    x, z = np.asarray(x, float), np.asarray(z, float); r = map_coordinates(GRID, [np.atleast_1d(x * f + 17.3 * k), np.atleast_1d(z * f + 31.7 * k)], order=3, mode='grid-wrap', prefilter=False); return r.reshape(x.shape) if x.ndim else float(r[0])
def fbm(x, z, f, o=6, ridged=False, k=0, gain=.5):
    s = 0; a = 1; t = 0; w = 1
    for i in range(o):
        n = vn(x, z, f, k + i); n = (1 - np.abs(n) * 1.5) if ridged else n
        if ridged: n = np.clip(n, 0, 1) ** 1.35 * w; w = np.clip(.25 + n * 1.1, 0, 1)
        s = s + n * a; t += a; a *= gain; f *= 2.03
    return s / t
class Mat:
    """Short way to write a shader."""
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.b = s.nt.nodes['Principled BSDF']; s.L = s.nt.links; s.out = s.nt.nodes['Material Output']; s.geo = s.n('NewGeometry')
    def n(s, t, **k):
        q = s.nt.nodes.new('ShaderNode' + t)
        for a, b in k.items(): setattr(q, a, b)
        return q
    def noise(s, scale, detail=5, vec=None, rough=.55, stretch=None):
        q = s.n('TexNoise'); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = detail; q.inputs['Roughness'].default_value = rough; v = vec or s.geo.outputs['Position']
        if stretch: mp = s.n('Mapping'); mp.inputs['Scale'].default_value = stretch; s.L.new(v, mp.inputs['Vector']); v = mp.outputs[0]
        s.L.new(v, q.inputs['Vector']); return q.outputs['Fac']
    def ramp(s, f, stops):
        r = s.n('ValToRGB'); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*(srgb(c) if isinstance(c, str) else (c,) * 3), 1)
        s.L.new(f, r.inputs[0]); return r.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        x = s.n('Mix'); x.data_type = 'RGBA'; x.blend_type = mode
        for v, i in ((f, 0), (a, 6), (b, 7)):
            if isinstance(v, bpy.types.NodeSocket): s.L.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v if i == 0 else (*srgb(v), 1)
        return x.outputs[2]
    def math(s, op, a, b=0., c=None):
        x = s.n('Math', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): s.L.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[0]
    def rng(s, v, a, b, c=0., d=1.):
        x = s.n('MapRange'); s.L.new(v, x.inputs[0])
        for i, q in zip((1, 2, 3, 4), (a, b, c, d)): x.inputs[i].default_value = q
        return x.outputs[0]
    def xyz(s, v): q = s.n('SeparateXYZ'); s.L.new(v, q.inputs[0]); return q.outputs
    def set(s, col=None, rough=None, bump=None, dist=.02, strength=1., metal=None, spec=None):
        def put(i, v): (s.L.new(v, s.b.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(s.b.inputs[i], 'default_value', (*srgb(v), 1) if isinstance(v, str) else v))
        for i, v in (('Base Color', col), ('Roughness', rough), ('Metallic', metal), ('Specular IOR Level', spec)):
            if v is not None: put(i, v)
        if bump is not None: q = s.n('Bump'); q.inputs['Distance'].default_value = dist; q.inputs['Strength'].default_value = strength; s.L.new(bump, q.inputs['Height']); s.L.new(q.outputs[0], s.b.inputs['Normal'])
        return s
    def haze(s, col, d, top=None):
        """Air between here and far away."""
        ln = s.n('VectorMath', operation='LENGTH'); s.L.new(s.geo.outputs['Position'], ln.inputs[0]); q = s.math('DIVIDE', ln.outputs['Value'], -d); f = s.math('SUBTRACT', 1., s.math('EXPONENT', q))
        if top: f = s.math('MULTIPLY', f, s.rng(s.xyz(s.geo.outputs['Position'])[2], 0, top[0], 1., top[1]))
        e = s.n('Emission'); e.inputs[0].default_value = (*col, 1); x = s.n('MixShader'); s.L.new(f, x.inputs[0]); s.L.new(s.b.outputs[0], x.inputs[1]); s.L.new(e.outputs[0], x.inputs[2]); s.L.new(x.outputs[0], s.out.inputs['Surface']); return s
def put(q, m, name='o', smooth=True):
    o = give(q, name); o.data.materials.clear(); o.data.materials.append(m.m if isinstance(m, Mat) else m)
    if not smooth: o.data.polygons.foreach_set('use_smooth', np.zeros(len(o.data.polygons), bool))
    return o
def inst(o, x, y, z, k=1, ry=0, rx=0): q = bpy.data.objects.new('i', o.data); bpy.context.scene.collection.objects.link(q); q.location = (x, -z, y); q.scale = (k,) * 3 if np.isscalar(k) else (k[0], k[2], k[1]); q.rotation_euler = (rx, 0, ry); return q
def polar(h, r0, r1, nr, na, a0=0, a1=2 * np.pi):
    a = np.linspace(a0, a1, na); r = r0 * (r1 / r0) ** np.linspace(0, 1, nr); rr, aa = np.meshgrid(r, a, indexing='ij'); x, z = rr * np.cos(aa), rr * np.sin(aa); v = np.c_[x.ravel(), h(x, z).ravel(), z.ravel()]; i, j = np.meshgrid(np.arange(nr - 1), np.arange(na - 1), indexing='ij'); k = (i * na + j).ravel(); return M(v, np.c_[k, k + 1, k + na + 1, k + na].tolist(), None, '#ffffff', 'g', smooth=180)
def world(kind, toward, elev, **o):
    """Sky with thin cloud. sun is a direction (x, z) on the ground plan."""
    sc = bpy.context.scene; wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes['Background']; L = nt.links; N = lambda t: nt.nodes.new('ShaderNode' + t); tc = N('TexCoord').outputs['Generated']; sp = N('SeparateXYZ'); L.new(tc, sp.inputs[0]); r = N('ValToRGB'); e = r.color_ramp.elements; st = o['ramp']
    while len(e) < len(st): e.new(.5)
    for q, (p, c) in zip(e, st): q.position = p; q.color = (*srgb(c), 1)
    L.new(sp.outputs[2], r.inputs[0]); col = r.outputs[0]
    def mth(op, a, b=0.):
        x = N('Math'); x.operation = op
        for i, v in enumerate((a, b)): L.new(v, x.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(x.inputs[i], 'default_value', v)
        return x.outputs[0]
    def mixc(f, a, b, mode='MIX'):
        x = N('Mix'); x.data_type = 'RGBA'; x.blend_type = mode; L.new(f, x.inputs[0])
        for v, i in ((a, 6), (b, 7)): L.new(v, x.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(x.inputs[i], 'default_value', (*v, 1))
        return x.outputs[2]
    S = np.array([toward[0], 0, toward[1]], float); S /= np.linalg.norm(S); S = S * np.cos(elev) + [0, np.sin(elev), 0]; sb = (S[0], -S[2], S[1]); dt = N('VectorMath'); dt.operation = 'DOT_PRODUCT'; L.new(tc, dt.inputs[0]); dt.inputs[1].default_value = sb; d = mth('MAXIMUM', dt.outputs['Value'], 0.)
    # clouds: flat sheets seen in perspective
    if o.get('cloud'):
        z = mth('ADD', mth('MAXIMUM', sp.outputs[2], 0.), .09); cx = N('CombineXYZ'); L.new(mth('DIVIDE', sp.outputs[0], z), cx.inputs[0]); L.new(mth('DIVIDE', sp.outputs[1], z), cx.inputs[1]); mp = N('Mapping'); mp.inputs['Scale'].default_value = o.get('stretch', (.35, .9, 1)); mp.inputs['Rotation'].default_value = (0, 0, .5); L.new(cx.outputs[0], mp.inputs['Vector']); no = N('TexNoise'); no.inputs['Scale'].default_value = o.get('cs', .8); no.inputs['Detail'].default_value = 9; no.inputs['Roughness'].default_value = .58; no.inputs['Distortion'].default_value = .5; L.new(mp.outputs[0], no.inputs['Vector'])
        mr = N('MapRange'); mr.interpolation_type = 'SMOOTHSTEP'; L.new(no.outputs['Fac'], mr.inputs[0]); mr.inputs[1].default_value = o['cloud'][0]; mr.inputs[2].default_value = o['cloud'][1]; cr = N('ValToRGB'); ce = cr.color_ramp.elements; ce[0].position = .3; ce[0].color = (*srgb(o['ccol'][0]), 1); ce[1].position = .98; ce[1].color = (*(srgb(o['ccol'][1]) * o.get('cgain', 1)), 1); L.new(d, cr.inputs[0]); fade = N('MapRange'); L.new(sp.outputs[2], fade.inputs[0]); fade.inputs[1].default_value = -.01; fade.inputs[2].default_value = .10; col = mixc(mth('MULTIPLY', mth('MULTIPLY', mr.outputs[0], fade.outputs[0]), o.get('camt', .85)), col, cr.outputs[0])
    for pw, amt in o.get('glow', ()):
        g = mth('POWER', d, pw); vv = N('Mix'); vv.data_type = 'RGBA'; vv.inputs[6].default_value = (0, 0, 0, 1); vv.inputs[7].default_value = (*(np.array(amt)), 1); L.new(g, vv.inputs[0]); ad = N('Mix'); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; ad.inputs[0].default_value = 1; L.new(col, ad.inputs[6]); L.new(vv.outputs[2], ad.inputs[7]); col = ad.outputs[2]
    L.new(col, bg.inputs[0]); bg.inputs[1].default_value = o.get('power', 1.)
    if o.get('sun'):
        l = bpy.data.lights.new('sun', 'SUN'); l.energy = o['sun'][0]; l.color = srgb(o['sun'][1]); l.angle = o.get('soft', .02); q = bpy.data.objects.new('sun', l); sc.collection.objects.link(q); q.rotation_euler = mathutils.Vector(sb).to_track_quat('Z', 'Y').to_euler()
    return S
def lamp(p, col, e, size=.05, kind='POINT', to=None, spot=1.2):
    l = bpy.data.lights.new('l', kind); l.color = srgb(col); l.energy = e; l.shadow_soft_size = size; o = bpy.data.objects.new('l', l); bpy.context.scene.collection.objects.link(o); o.location = (p[0], -p[2], p[1])
    if to is not None: o.rotation_euler = (mathutils.Vector((to[0], -to[2], to[1])) - o.location).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'SPOT': l.spot_size = spot; l.spot_blend = .6
    return o
def pine(seed, snow, n=34, fine=False):
    """A conifer built from drooping boughs, each a comb of needles."""
    r = np.random.default_rng(seed); V, F, C = [], [], []; H = 1.; g1, g2, w = srgb('#1f3a24'), srgb('#3d5a30'), srgb('#eef3f8')
    def quad(p, col): k = len(V); V.extend(p); F.append((k, k + 1, k + 2, k + 3) if len(p) == 4 else (k, k + 1, k + 2)); C.extend([col] * len(p))
    for i in range(n):
        t = i / (n - 1); y = .10 + .88 * t ** .92; ln = .23 * (1 - t) ** .85 * r.uniform(.82, 1.12) + .012; m = int((15 if fine else 9) - (6 if fine else 4) * t)
        for j in range(m):
            a = j / m * 6.283 + i * 2.4 + r.uniform(-.25, .25); d = np.array([np.cos(a), 0, np.sin(a)]); s = np.array([-d[2], 0, d[0]]); droop = .34 + .25 * (1 - t); L = ln * r.uniform(.8, 1.1); k = 13 if fine else 7; col = g1 + (g2 - g1) * r.uniform(0, 1) * (.4 + .6 * t)
            pt = lambda u: np.array([0, y, 0]) + d * L * u + np.array([0, -droop * L * u ** 1.6 + .02 * L * np.sin(u * 3), 0])
            for q in range(k):
                u0, u1 = q / k, (q + 1) / k; p0, p1 = pt(u0), pt(min(1, u1 + .10)); wd = L * (.24 if fine else .30) * np.sin(np.pi * (.18 + .80 * u0)) * r.uniform(.8, 1.2)
                for sd in (-1, 1): tip = p0 + d * L * (.13 if fine else .16) + s * sd * wd + np.array([0, -.35 * wd, 0]); quad([p0, p1, tip], col * (1.15 if q > 4 else .9))
                if snow and r.random() < .92: up = np.array([0, .006, 0]); quad([p0 + up + s * wd * .72 - [0, wd * .18, 0], p0 + up * 2.2, p0 + up - s * wd * .72 - [0, wd * .18, 0], p1 + up], w)
    tr = tube([(0, 0, 0), (0, .5, 0), (0, 1, 0)], np.array([.018, .011, .002]), 7); k = len(V); V.extend(tr.v.tolist()); F += [tuple(i + k for i in f) for f in tr.f]; C.extend([srgb('#4a3728')] * len(tr.v)); return M(np.array(V), F, None, np.array(C), 'g')
def tuft(seed, n=26, h=.16, c1='#5b6e2c', c2='#a29a4e'):
    r = np.random.default_rng(seed); V, F, C = [], [], []; a, b = srgb(c1), srgb(c2)
    for i in range(n):
        t = r.uniform(0, 6.283); p = np.array([r.normal(0, .035), 0, r.normal(0, .035)]); d = np.array([np.cos(t), 0, np.sin(t)]); s = np.array([-d[2], 0, d[0]]) * .0022; hh = h * r.uniform(.5, 1.2); ln = r.uniform(.15, .7) * hh; k = len(V); V += [p - s, p + s, p + d * ln * .3 + s + [0, hh * .6, 0], p + d * ln * .3 - s + [0, hh * .6, 0], p + d * ln + [0, hh, 0]]; F += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]; c = a + (b - a) * r.random(); C += [c * .55, c * .55, c, c, c * 1.3]
    return M(np.array(V), F, None, np.array(C), 'g')
def vcol(name, rough=.8, trans=.25):
    m = Mat(name); a = m.n('VertexColor'); a.layer_name = 'Col'; m.L.new(a.outputs[0], m.b.inputs['Base Color']); m.b.inputs['Roughness'].default_value = rough; m.b.inputs['Specular IOR Level'].default_value = .25
    if trans: t = m.n('BsdfTranslucent'); m.L.new(a.outputs[0], t.inputs[0]); x = m.n('MixShader'); x.inputs[0].default_value = trans; m.L.new(m.b.outputs[0], x.inputs[1]); m.L.new(t.outputs[0], x.inputs[2]); m.L.new(x.outputs[0], m.out.inputs['Surface'])
    return m
def rock(seed, r=1.):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=1); v = np.array([p.co[:] for p in b.verts]); f = [[p.index for p in q.verts] for q in b.faces]; b.free(); g = np.random.default_rng(seed); n = 1 + .22 * vn(v[:, 0] + v[:, 1] * .7, v[:, 2] - v[:, 1] * .5, 1.3, seed); v = v * n[:, None] * g.uniform(.7, 1.2, 3) * [1, .62, 1] * r; return M(v, f, None, '#ffffff', 'g')
def on_van(x, z, g=.12): return (np.abs(x) < 2.2 + g) & (np.abs(z) < .95 + g)
def seen(x, z): return True

def mountains(place):
    snowy = place == 'snow'; base = -1.6 if not snowy else -14
    def h(x, z):
        r = np.hypot(x, z); a = np.arctan2(z, x); rise = sm(620, 2900, r) if not snowy else sm(200, 1900, r)
        back = np.abs((a - np.pi + np.pi) % (2 * np.pi) - np.pi); low = 1 - (.52 if not snowy else .42) * (1 - sm(.35, .95, back))   # kept lower out of the back doors, so the sky shows
        if not snowy: low = low * (1 - .45 * np.exp(-((a - 2.83) / .16) ** 2))     # a dip for the sun to rise in
        n = fbm(x + 90 * vn(x, z, 1 / 400., 11), z, 1 / 2100. if not snowy else 1 / 1500., 10, True, 3 if not snowy else 5, .47); H = (1500 if not snowy else 1150) * rise * low * (n ** 1.25 + .06); foot = 90 * rise * fbm(x, z, 1 / 300., 5, k=9); return base - 12 * (1 - sm(560 if not snowy else 60, 760 if not snowy else 190, r + 90 * vn(np.cos(a) * 3, np.sin(a) * 3, 1, 5))) + H + foot
    m = Mat('mount'); P = m.xyz(m.geo.outputs['Position']); Nn = m.xyz(m.geo.outputs['Normal']); rk = m.ramp(m.noise(.02, 9, stretch=(1, 1, 2.5)), [(.3, '#4b4c50' if not snowy else '#5b5a60'), (.7, '#7d7a76' if not snowy else '#8b8580')]); fo = m.ramp(m.noise(.05, 8), [(.35, '#17261c' if not snowy else '#26352f'), (.7, '#33452a' if not snowy else '#6f7f7d')])
    edge = m.math('ADD', P[2], m.math('MULTIPLY', m.math('SUBTRACT', m.noise(.012, 8), .5), 420 if not snowy else 260)); c = m.mix(m.rng(edge, 330 if not snowy else 90, 480 if not snowy else 170), fo, rk); steep = m.rng(m.math('ADD', Nn[2], m.math('MULTIPLY', m.math('SUBTRACT', m.noise(.03, 8), .5), .5)), .50 if not snowy else .40, .66 if not snowy else .56); sn = m.math('MULTIPLY', steep, m.rng(edge, 520 if not snowy else -200, 700 if not snowy else -100)); c = m.mix(sn, c, '#eef3fa'); m.set(c, .9, m.noise(.06, 10), 9, .8, spec=.1)
    m.haze(HAZE[place][0], HAZE[place][1], HAZE[place][2]); put(polar(h, 300 if not snowy else 60, 7500, 340, 1300), m, 'mountains')
    r = np.random.default_rng(5); P_ = [put(pine(s, snowy), PINE(place), 'pine') for s in range(4)]; [setattr(p, 'location', (0, 0, -500)) for p in P_]; cnt = 0
    for _ in range(52000):
        a = r.uniform(0, 6.283); d = (r.uniform(.33, 1.) ** .8) * (1500 if not snowy else 700); x, z = d * np.cos(a), d * np.sin(a); y = float(h(np.array([x]), np.array([z]))[0])
        if y < base + 2 or y > base + (330 if not snowy else 170) or vn(x, z, .012, 2) < -.45: continue
        inst(P_[r.integers(4)], x, y - .6, z, r.uniform(13, 24), r.uniform(0, 6.28)); cnt += 1
    print('far trees', cnt); return h
HAZE = {'lake': ((.50, .47, .56), 13000, (900, .5)), 'snow': ((.36, .38, .56), 8000, (900, .5))}
def PINE(place):
    if 'pine' not in kit.MATS: m = vcol('pine', .85, .15); kit.MATS['pine'] = m
    return kit.MATS['pine']
def scatter(o, pts, ks, rs):
    for p, k, a in zip(pts, ks, rs): inst(o, *p, k, a)

def lake():
    # the shore runs behind the van and round its back doors
    shore = lambda x, z: np.minimum(z + 5.6 + .5 * np.sin(x * .45) + .03 * np.maximum(x, 0) ** 1.3, x + 6.6 + .5 * np.sin(z * .5 + 1) - .02 * np.maximum(z, 0) ** 1.4)
    shore2 = lambda x, z: -np.log(np.exp(-shore(x, z) / 1.5)) * 1.5
    W0 = -.42
    def h(x, z):
        s = shore(x, z); f = .45 * np.minimum(sm(1.2, 3.2, np.abs(z) - .2), 1); y = np.where(s > 2.2, 0, -.42 * (1 - sm(-.3, 2.2, s)) - .9 * sm(0, 6, -s)); bump = .05 * fbm(x, z, .8, 4) + .018 * vn(x, z, 3.1, 4); flat = np.clip(np.maximum(np.abs(x) - 2.3, np.abs(z - .6) - 2.2) / 1.5, 0, 1); hill = 1.1 * sm(9, 30, z + .25 * x) + 5 * sm(14, 70, x) + 14 * sm(20, 120, np.maximum(x, z)); return y + bump * flat + hill * (s > 0)
    g = Mat('bank'); p = g.xyz(g.geo.outputs['Position']); gr = g.ramp(g.noise(1.4, 9), [(.3, '#39421f'), (.5, '#5d6530'), (.72, '#8d8347')]); st = g.ramp(g.noise(14, 6), [(.3, '#5d5750'), (.7, '#a0978a')]); wear = g.noise(.55, 5); path = g.ramp(g.noise(9, 7), [(.3, '#6b5b45'), (.7, '#94836a')]); c = g.mix(g.rng(wear, .50, .60), gr, path); c = g.mix(g.rng(g.math('ADD', p[2], g.math('MULTIPLY', g.noise(3, 4), .16)), .015, -.055), c, st); c = g.mix(g.rng(p[2], -.36, -.44), c, '#3a3833'); g.set(c, .92, g.noise(22, 7), .02, .7, spec=.2); put(polar(h, .04, 260, 330, 420), g, 'bank')
    w = Mat('water'); a = w.noise(.9, 5, stretch=(1, .45, 1)); b = w.noise(5.5, 3); w.set('#0c2229', .035, w.math('ADD', a, w.math('MULTIPLY', b, .16)), .10, .30, spec=.6); w.haze((.62, .50, .50), 9000); put(M([(-1600, W0, -1600), (1600, W0, -1600), (1600, W0, 1600), (-1600, W0, 1600)], [(3, 2, 1, 0)], None, '#ffffff', 'g'), w, 'water')
    mountains('lake'); r = R
    T_ = [put(tuft(s), vcol('grass' + str(s), .7, .35), 'tuft') for s in range(5)]; [setattr(t, 'location', (0, 0, -50)) for t in T_]; n = 0
    for _ in range(60000):
        d = 1.2 + 24 * r.random() ** 1.3; a = r.uniform(0, 6.283); x, z = d * np.cos(a), d * np.sin(a); s = float(shore(x, z))
        if s < 1.0 or on_van(x, z, .15) or (abs(x - .2) < 1.5 and .8 < z < 3.0 and r.random() < .97) or fbm(x, z, .8, 3, k=6) < -.10 + .1 * r.random(): continue
        inst(T_[r.integers(5)], x, float(h(np.array([x]), np.array([z]))[0]) - .01, z, r.uniform(.5, 1.5) * (.6 if z > 1 and abs(x) < 3 else 1), r.uniform(0, 6.28)); n += 1
    stm = Mat('stone'); stm.set(stm.ramp(stm.noise(2.2, 8), [(.3, '#4b4845'), (.7, '#98918a')]), .7, stm.noise(16, 6), .02, .5); RK = [put(rock(s), stm, 'rock') for s in range(5)]; [setattr(t, 'location', (0, 0, -60)) for t in RK]
    for _ in range(14000):
        d = 4 + 26 * r.random(); a = r.uniform(0, 6.283); x, z = d * np.cos(a), d * np.sin(a); s = float(shore(x, z))
        if not -.9 < s < 1.7 + r.normal(0, .3): continue
        k = .03 + .05 * r.random() ** 3 + (.22 if r.random() < .012 else 0); inst(RK[r.integers(5)], x, float(h(np.array([x]), np.array([z]))[0]) + k * .2, z, k, r.uniform(0, 6.28)); n += 1
    for x, z, k in ((-6.4, 1.9, .42), (-6.9, 2.6, .26), (4.4, -5.0, .5), (5.3, -5.4, .3), (-3.2, -4.6, .34)): inst(RK[int(x) % 5], x, float(h(np.array([x]), np.array([z]))[0]) + k * .15, z, k, x)
    # jetty and a rowing boat
    wood = Mat('jetty'); wood.set(wood.ramp(wood.noise(3, 8, stretch=(.6, 9, 9)), [(.3, '#4a4038'), (.7, '#8a7a68')]), .75, wood.noise(6, 6, stretch=(1, 12, 12)), .01, .6); jz = -1.05
    for i in range(46): x = -5.5 - i * .17; put(box(.155, .035, 1.15, .006).rot(y=r.normal(0, .012)).move(x, -.13 + r.normal(0, .003), jz + r.normal(0, .015)), wood)
    for x in (-6.3, -8.3, -10.3, -12.9):
        for s in (-1, 1): put(tube([(x, -1.6, jz + s * .62), (x, .18 + .06 * r.random(), jz + s * .62)], .055, 10), wood)
    for s in (-1, 1): put(box(7.8, .10, .06, .006).move(-9.4, -.24, jz + s * .5), wood)
    hull = Mat('boat'); hull.set('#b23a2a', .35); n = 26; Hs = lambda u, v: (lambda b, k: (u * 3.0 - 1.5, .02 + .36 * abs(v * 2 - 1) ** 1.7 + .16 * abs(u - .5) ** 2 * 4, (v * 2 - 1) * b))(.56 * (1 - abs(u * 2 - 1) ** 2.6) ** .8 + .004, 0); q = solid(sheet(Hs, n, 14), .025); put(q.rot(y=.35).move(-10.6, W0 - .10, .75), hull); inn = Mat('seat'); inn.set('#c79b62', .6); [put(box(.22, .025, w_, .004).move(x, .24, 0).rot(y=.35).move(-10.6, W0 - .10, .75), inn) for x, w_ in ((-.7, .9), (0, 1.05), (.75, .85))]
    P_ = [put(pine(20 + s, False, 58, True), PINE('lake'), 'pine') for s in range(3)]; [setattr(p, 'location', (0, 0, -500)) for p in P_]
    for x, z, k in ((9.5, -4.2, 9), (12.5, -2.4, 12), (15, -6.5, 11), (17, -3, 14), (21, -7, 13), (12, 1.5, 10), (19, 2, 15), (-7.5, 8.5, 9), (-10, 11, 12), (-6, 13, 13), (26, -9, 14), (24, -3, 16), (31, -11, 15)): y = float(h(np.array([float(x)]), np.array([float(z)]))[0]); inst(P_[int(k) % 3], x, y - .25, z, k, x * 1.7)
    world('lake', (-.93, .30), .135, ramp=[(.0, '#f3c3a0'), (.06, '#f2c9b4'), (.16, '#c9c3cf'), (.35, '#8fa7c9'), (.8, '#5577a8')], cloud=(.45, .66), ccol=('#a58fa4', '#ffcf9c'), cgain=1.9, glow=((900, (9, 5.4, 2.6)), (40, (.95, .50, .22)), (5, (.28, .15, .08))), sun=(3.4, '#ffb878'), soft=.03, power=.95)
def snow():
    def h(x, z):
        r = np.hypot(x, z); flat = np.clip(np.maximum(np.abs(x) - 2.5, np.abs(z - .6) - 2.4) / 3, 0, 1); drop = 16 * sm(7, 75, -x + .2 * np.abs(z)) + 9 * sm(8, 60, -z); return (.24 * fbm(x, z, .22, 4) + .10 + .03 * vn(x, z, .9, 3)) * flat + 5 * sm(8, 45, z) + 6 * sm(9, 60, x) - drop + .10 * sm(.1, .5, np.abs(np.abs(z) - 1.1)) * 0
    s = Mat('snow'); s.set('#eef2f8', .55, s.math('ADD', s.noise(1.8, 6), s.math('MULTIPLY', s.noise(9, 6), .22)), .10, .75, spec=.4); s.b.inputs['Subsurface Weight'].default_value = .0; g = polar(h, .04, 240, 350, 420)
    # wheel tracks and footprints
    v = g.v; tr = np.zeros(len(v))
    for tz in (-.745, .745): tr = np.maximum(tr, (1 - sm(.07, .13, np.abs(v[:, 2] - tz - .012 * np.maximum(v[:, 0], 0) ** 2))) * (v[:, 0] > -1.3))
    v[:, 1] -= .055 * tr * (v[:, 0] < 40); put(g, s, 'snowfield'); mountains('snow'); r = R
    P_ = [put(pine(40 + i, True, 56, True), PINE('snow'), 'pine') for i in range(4)]; [setattr(p, 'location', (0, 0, -500)) for p in P_]
    for x, z, k in ((7.5, -5.2, 6.5), (9.8, -7.5, 9), (12.5, -4.6, 10), (6.0, -9.5, 8), (15, -9, 12), (18, -5, 13), (12, 1.0, 9), (-8.0, 5.6, 7), (-10.5, 8.5, 9.5), (-6.5, 10, 9), (-12, -7.5, 6), (-15.5, -10.5, 8), (-19, 7, 11), (-24, 10.5, 12), (3.0, -13, 7), (-1.5, -16, 8), (22, -12, 14), (-26, -14, 10), (-30, 3.2, 9), (-34, -7.5, 10)): y = float(h(np.array([float(x)]), np.array([float(z)]))[0]); inst(P_[int(k * 2) % 4], x, y - .2, z, k, x * 1.7)
    for _ in range(420):
        d = r.uniform(26, 150); a = r.uniform(0, 6.283); x, z = d * np.cos(a), d * np.sin(a)
        if abs(np.arctan2(z, -x)) < .30 and d < 90: continue
        inst(P_[r.integers(4)], x, float(h(np.array([x]), np.array([z]))[0]) - .3, z, r.uniform(8, 17), r.uniform(0, 6.28))
    fw = Mat('fence'); fw.set(fw.ramp(fw.noise(3, 7, stretch=(1, 1, .2)), [(.3, '#33241a'), (.7, '#6a5140')]), .85); lan = Mat('lan'); lan.b.inputs['Emission Color'].default_value = (1, .50, .16, 1); lan.b.inputs['Emission Strength'].default_value = 14; H1 = lambda x, z: float(h(np.array([float(x)]), np.array([float(z)]))[0])
    fp = [(-5.6 - i * 1.55, 2.9 + .10 * i + .3 * np.sin(i * .8)) for i in range(11)]
    for i, (x, z) in enumerate(fp):
        y = H1(x, z); put(tube([(x, y - .3, z), (x + .03, y + .95, z)], .05, 9), fw); put(lathe([(.062, 0), (.066, .03), (.045, .07), (0, .085)], 12).move(x + .03, y + .94, z), s)
        if i: X, Z = fp[i - 1]; Yp = H1(X, Z); [put(tube([(X, Yp + q, Z), (x, y + q, z)], .032, 8), fw) for q in (.42, .78)]; put(tube([(X, Yp + .825, Z), ((x + X) / 2, (y + Yp) / 2 + .822, (z + Z) / 2), (x, y + .825, z)], .028, 8), s)
        if i % 2 == 1: put(box(.09, .13, .09, .01).move(x, y + 1.03, z), lan); lamp((x, y + 1.12, z + .12), '#ff9a48', 6, .05)
    # a cabin below with its lamps on
    cw = Mat('cabin'); cw.set(cw.ramp(cw.noise(2, 6, stretch=(1, 1, 14)), [(.3, '#3a261a'), (.7, '#6a4630')]), .8); lit = Mat('lit'); lit.b.inputs['Emission Color'].default_value = (1, .52, .18, 1); lit.b.inputs['Emission Strength'].default_value = 9
    for cx, cz, k, a in ((-23, 4.4, 1.0, .45), (-52, -7, 1.5, -.4)):
        y = float(h(np.array([float(cx)]), np.array([float(cz)]))[0]) - .1; P = lambda q: q.scale(k).rot(y=a).move(cx, y, cz); put(P(box(4.2, 2.2, 5, .02)), cw); put(P(M([(-2.7, 2.0, -2.9), (0, 4.2, -2.9), (2.7, 2.0, -2.9), (-2.7, 2.0, 2.9), (0, 4.2, 2.9), (2.7, 2.0, 2.9), (-2.7, 2.35, -2.9), (0, 4.6, -2.9), (2.7, 2.35, -2.9), (-2.7, 2.35, 2.9), (0, 4.6, 2.9), (2.7, 2.35, 2.9)], [(6, 9, 10, 7), (7, 10, 11, 8), (0, 1, 4, 3), (1, 2, 5, 4), (0, 6, 7, 1), (1, 7, 8, 2), (3, 4, 10, 9), (4, 5, 11, 10), (0, 3, 9, 6), (2, 8, 11, 5)], None, '#ffffff', 'g')), s, smooth=False); put(P(M([(-2.1, 2.2, -2.49), (2.1, 2.2, -2.49), (0, 4.0, -2.49), (-2.1, 2.2, 2.49), (2.1, 2.2, 2.49), (0, 4.0, 2.49)], [(0, 2, 1), (3, 4, 5)], None, '#ffffff', 'g')), cw)
        for wz in (-1.5, .1, 1.5): put(P(box(.05, .8, .75, 0).move(2.1, .85, wz)), lit)
        put(P(box(.8, .8, .05, 0).move(0, .85, 2.5)), lit); lamp((cx + 5 * k, y + 2, cz), '#ffb060', 90, .3)
    world('snow', (.62, .78), .11, ramp=[(.0, '#d8a9b4'), (.07, '#c7a9c6'), (.2, '#8f98c6'), (.45, '#5a72ad'), (.9, '#324f8c')], cloud=(.46, .68), ccol=('#c79bb4', '#ffc3a4'), cgain=1.1, sun=(2.6, '#ff9c6e'), soft=.04, power=.62)
def city():
    # a car park on a roof, wet from rain
    g = Mat('roof'); wet = g.rng(g.noise(.42, 5), .47, .56); c = g.ramp(g.noise(30, 6), [(.3, '#1d1e21'), (.7, '#3b3c40')]); c = g.mix(wet, c, '#101114'); g.set(c, g.rng(wet, 0, 1, .55, .03), g.math('MULTIPLY', g.noise(90, 3), g.rng(wet, 0, 1, 1, 0)), .006, .8, spec=.6); put(M([(-7.5, 0, -7), (24, 0, -7), (24, 0, 22), (-7.5, 0, 22)], [(3, 2, 1, 0)], None, '#ffffff', 'g'), g)
    ln = Mat('line'); ln.set(ln.ramp(ln.noise(25, 5), [(.35, '#4a4a48'), (.5, '#c9c6bb')]), .5); [put(M([(x, .003, -6.2), (x + .11, .003, -6.2), (x + .11, .003, 2.6), (x, .003, 2.6)], [(3, 2, 1, 0)], None, '#ffffff', 'g'), ln) for x in (-3.1, 3.0, 9.1, 15.2)]
    con = Mat('wall'); con.set(con.ramp(con.noise(2.5, 8, stretch=(1, 1, .4)), [(.3, '#4a4a4c'), (.7, '#77767a')]), .8, con.noise(20, 5), .01, .5); rail = Mat('rail'); rail.set('#24262b', .4, metal=.8)
    put(box(.28, .55, 29, .02).move(-7.4, 0, 7.5), con); put(box(31, .55, .28, .02).move(8, 0, -6.9), con)
    for y in (.80, 1.02): put(tube([(-7.4, y, 22), (-7.4, y, -6.9), (24, y, -6.9)], .022, 8), rail)
    for t in np.arange(-6.9, 22, 1.5): put(tube([(-7.4, .5, t), (-7.4, 1.02, t)], .018, 8), rail)
    for t in np.arange(-7.4, 24, 1.5): put(tube([(t, .5, -6.9), (t, 1.02, -6.9)], .018, 8), rail)
    # string of lamps on posts
    post = lambda x, z: put(tube([(x, 0, z), (x, 3.7, z)], .04, 10), rail); bulb = Mat('bulb'); bulb.b.inputs['Emission Color'].default_value = (1, .58, .24, 1); bulb.b.inputs['Emission Strength'].default_value = 26; pts = [(-6.9, -6.4), (0, -6.4), (7, -6.4), (14, -6.4)]; [post(*p) for p in pts]; bo = put(lathe([(0, -.05), (.04, -.02), (.045, .02), (.02, .06), (0, .06)], 12), bulb); bo.location = (0, 0, -40)
    for a, b in zip(pts, pts[1:]):
        t = np.linspace(0, 1, 40); q = np.c_[a[0] + (b[0] - a[0]) * t, 3.65 - 2.2 * t * (1 - t), a[1] + (b[1] - a[1]) * t]; put(tube(q, .008, 5), rail); [(inst(bo, *(q[i] - [0, .08, 0])), lamp(q[i] - [0, .16, 0], '#ff9d4a', 9, .05)) for i in range(3, 39, 5)]
    # the town: blocks of lit windows, a river and a bridge
    def tower(name, cols, share, strength, sx=2.1, sy=3.1, base='#1a1d27'):
        m = Mat(name); P = m.n('TexCoord').outputs['Object']; g_ = m.n('NewGeometry'); N_ = m.xyz(g_.outputs['Normal']); p = m.xyz(g_.outputs['Position']); side = m.math('GREATER_THAN', m.math('ABSOLUTE', N_[0]), .5); u = m.math('ADD', m.math('MULTIPLY', p[1], side), m.math('MULTIPLY', p[0], m.math('SUBTRACT', 1., side))); a = m.math('DIVIDE', u, sx); b = m.math('DIVIDE', p[2], sy); fa, fb = m.math('FRACT', a), m.math('FRACT', b)
        win = m.math('MULTIPLY', m.math('MULTIPLY', m.math('GREATER_THAN', fa, .16), m.math('LESS_THAN', fa, .84)), m.math('MULTIPLY', m.math('GREATER_THAN', fb, .28), m.math('LESS_THAN', fb, .82))); oi = m.n('ObjectInfo'); cv = m.n('CombineXYZ'); m.L.new(m.math('FLOOR', a), cv.inputs[0]); m.L.new(m.math('FLOOR', b), cv.inputs[1]); m.L.new(m.math('MULTIPLY', oi.outputs['Random'], 91.), cv.inputs[2]); wn = m.n('TexWhiteNoise'); m.L.new(cv.outputs[0], wn.inputs[0]); on = m.math('LESS_THAN', wn.outputs['Value'], share); w2 = m.n('TexWhiteNoise'); ad = m.n('VectorMath', operation='ADD'); m.L.new(cv.outputs[0], ad.inputs[0]); ad.inputs[1].default_value = (7.7, 3.1, 1.3); m.L.new(ad.outputs[0], w2.inputs[0]); col = m.ramp(w2.outputs['Value'], cols)
        up = m.math('LESS_THAN', m.math('ABSOLUTE', N_[2]), .5); k = m.math('MULTIPLY', m.math('MULTIPLY', m.math('MULTIPLY', win, on), up), m.math('MULTIPLY', m.math('POWER', w2.outputs['Value'], 1.6), strength)); m.L.new(col, m.b.inputs['Emission Color']); m.L.new(k, m.b.inputs['Emission Strength']); m.set(m.mix(win, base, '#0b0e16'), .35); return m
    warm = [(0, '#ff9a3c'), (.55, '#ffb766'), (.85, '#ffdcae'), (1., '#a8c8ff')]; TW = [tower('t1', warm, .36, 2.2), tower('t2', warm, .27, 1.9, 1.7, 3.0, '#241f26'), tower('t3', [(0, '#cfe2ff'), (.6, '#fff1d8'), (1, '#ffd19a')], .42, 1.7, 3.0, 3.3, '#141a28')]; far = [m for m in TW]; r = np.random.default_rng(21); red = Mat('red'); red.b.inputs['Emission Color'].default_value = (1, .05, .03, 1); red.b.inputs['Emission Strength'].default_value = 40
    for m in TW: m.haze((.085, .070, .125), 1500, (700, .5))
    Y = -34; riv = lambda x: x < -58 and x > -150
    for _ in range(2600):
        a = r.uniform(0, 6.283) if r.random() < .62 else np.pi + r.normal(0, .42); d = 46 + 1500 * r.random() ** 1.1; x, z = d * np.cos(a), d * np.sin(a)
        if x > -7 and z > -10 and d < 80 and z < 60 and x > 0 and z > 0: continue
        if -165 < x + .22 * z < -62 or (abs(x) < 34 and abs(z) < 34): continue
        core = np.exp(-((x + 1000) ** 2 / 260 ** 2 + (z + 40) ** 2 / 330 ** 2)) + .9 * np.exp(-((x - 250) ** 2 + (z + 430) ** 2) / 170 ** 2); hh = r.uniform(12, 34) + core * r.uniform(50, 210) + (r.random() < .06) * 30
        if d < 130: hh = min(hh, r.uniform(14, 31))
        w, dd = r.uniform(13, 26), r.uniform(13, 26); o = put(box(w, hh, dd, 0), TW[r.integers(3)], smooth=False); o.location = (x, -z, Y); 
        if hh > 90 and r.random() < .7: q = put(tube([(x, Y + hh, z), (x, Y + hh + 14, z)], .3, 5), rail); put(lathe([(0, -.9), (.9, 0), (0, .9)], 6).move(x, Y + hh + 14, z), red)
    neon = [Mat('neon%d' % i) for i in range(4)]
    for m, c in zip(neon, ((1, .10, .32, 1), (.05, .75, .85, 1), (1, .42, .05, 1), (.45, .22, 1, 1))): m.b.inputs['Emission Color'].default_value = c; m.b.inputs['Emission Strength'].default_value = 5
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0].name[:2] in ('t1', 't2', 't3')]:
        if r.random() < .16: b = np.array(o.bound_box); hh = b[:, 2].max(); w, d_ = np.ptp(b[:, 0]), np.ptp(b[:, 1]); x, z = o.location.x, -o.location.y; sd = np.array([0 - x, 0 - z]); ax = abs(sd[0]) > abs(sd[1]); m = neon[r.integers(4)]; k = r.random() < .5; hs = hh * r.uniform(.25, .5) if k else 2.6; ws = 2.2 if k else (d_ if ax else w) * .8; y = Y + hh - hs - 1; q = box(.5, hs, ws, 0).move(x + np.sign(sd[0]) * (w / 2 + .4), y, z) if ax else box(ws, hs, .5, 0).move(x, y, z + np.sign(sd[1]) * (d_ / 2 + .4)); put(q, m)
    # one landmark: a tapering tower with a lit crown
    lm = tower('lm', [(0, '#ffd9a0'), (1, '#fff3dc')], .75, 2.6, 2.4, 3.4, '#1b2030'); lm.haze((.085, .070, .125), 1700, (700, .5)); crown = Mat('crown'); crown.b.inputs['Emission Color'].default_value = (1, .42, .14, 1); crown.b.inputs['Emission Strength'].default_value = 7
    for i, (w, h0, h1) in enumerate(((34, 0, 110), (27, 110, 190), (19, 190, 245))): o = put(box(w, h1 - h0, w, 0).rot(y=.5), lm, smooth=False); o.location = (-1010, 150, Y + h0); put(box(w + 1.5, 1.6, w + 1.5, 0).rot(y=.5).move(-1010, Y + h1, -150), crown)
    put(lathe([(5, 0), (3, 12), (.5, 34), (0, 60)], 10).move(-1010, Y + 246, -150), crown)
    wt = Mat('river'); wt.set('#05070c', .06, wt.noise(.25, 5, stretch=(1, 2.6, 1)), .6, .5, spec=.8); put(M([(-1500, Y + .5, -1500), (1500, Y + .5, -1500), (1500, Y + .5, 1500), (-1500, Y + .5, 1500)], [(3, 2, 1, 0)], None, '#ffffff', 'g'), wt)
    lights_ = [Mat('car%d' % i) for i in range(3)]
    for m, c, s in zip(lights_, ((1, .85, .6, 1), (1, .06, .03, 1), (1, .55, .2, 1)), (60, 40, 45)): m.b.inputs['Emission Color'].default_value = c; m.b.inputs['Emission Strength'].default_value = s
    dot = [put(lathe([(0, -.5), (.5, 0), (0, .5)], 6), m) for m in lights_]; [setattr(q, 'location', (0, 0, -90)) for q in dot]
    bz = 46; B1, B2 = -178, -48; put(box(B2 - B1, 1.4, 11, 0).move((B1 + B2) / 2, Y + 11, bz), con)
    for x in (B1 + 30, B2 - 30):
        put(box(4, 36, 3, .1).move(x, Y, bz - 5.5), con); put(box(4, 36, 3, .1).move(x, Y, bz + 5.5), con)
        for s in (-5.5, 5.5):
            for i in range(-7, 8):
                if i: put(tube([(x, Y + 35, bz + s), (x + i * 4.2, Y + 12.4, bz + s)], .10, 5), rail)
    for x in np.arange(B1, B2, 6): inst(dot[2], x, Y + 17, bz - 5, .8); inst(dot[2], x + 3, Y + 17, bz + 5, .8)
    for _ in range(70): x = r.uniform(B1, B2); s = r.random() < .5; inst(dot[0] if s else dot[1], x, Y + 13.2, bz + (2.4 if s else -2.4), .8)
    for x0 in (-60, -168):
        for z in np.arange(-500, 500, 13): inst(dot[2], x0 - .22 * z, Y + 7, z, .9)
    world('city', (-.6, .5), .1, ramp=[(.0, '#4a3550'), (.06, '#372f52'), (.2, '#1f2546'), (.6, '#0f1631'), (1., '#0a0f24')], cloud=(.45, .75), ccol=('#43344f', '#5a3f55'), camt=.7, power=.42)
    lamp((-4.6, 4.2, 5.2), '#ffbe86', 760, .25, 'SPOT', (-.5, .4, .3), 1.5); lamp((4.5, 5, 6), '#9fb4ff', 420, .5, 'SPOT', (.5, .8, 0), 1.3)
def yard():
    g = Mat('conc'); c = g.ramp(g.noise(1.1, 9), [(.3, '#6b6a66'), (.55, '#8d8b85'), (.75, '#a19e96')]); oil = g.rng(g.noise(.8, 6), .60, .68); c = g.mix(oil, c, '#3b3a38'); vo = g.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = .33; mpv = g.n('VectorMath', operation='ADD'); nn = g.n('TexNoise'); nn.inputs['Scale'].default_value = 1.7; g.L.new(g.geo.outputs['Position'], nn.inputs['Vector']); g.L.new(g.geo.outputs['Position'], mpv.inputs[0]); g.L.new(nn.outputs['Color'], mpv.inputs[1]); g.L.new(mpv.outputs[0], vo.inputs['Vector']); cr = g.rng(vo.outputs['Distance'], .0012, .0045); c = g.mix(cr, '#2d2b28', c); g.set(c, .85, g.math('ADD', g.noise(40, 6), g.math('MULTIPLY', cr, 1.5)), .008, .7); put(M([(-40, 0, -40), (40, 0, -40), (40, 0, 40), (-40, 0, 40)], [(3, 2, 1, 0)], None, '#ffffff', 'g'), g)
    def bricks(horizontal):
        b = Mat('brick'); p = b.xyz(b.geo.outputs['Position']); cv = b.n('CombineXYZ'); b.L.new(p[0 if horizontal else 1], cv.inputs[0]); b.L.new(p[2], cv.inputs[1]); br = b.n('TexBrick'); br.inputs['Scale'].default_value = 1.; br.inputs['Brick Width'].default_value = .235; br.inputs['Row Height'].default_value = .075; br.inputs['Mortar Size'].default_value = .006; br.inputs['Mortar Smooth'].default_value = .3; br.inputs['Color1'].default_value = (*srgb('#8a4a38'), 1); br.inputs['Color2'].default_value = (*srgb('#a4654c'), 1); br.inputs['Mortar'].default_value = (*srgb('#8f887c'), 1); b.L.new(cv.outputs[0], br.inputs['Vector']); st = b.noise(.7, 7, stretch=(1, 1, .35)); c = b.mix(b.rng(st, .48, .7), br.outputs['Color'], '#4c4039'); b.set(c, .9, b.math('ADD', br.outputs['Fac'], b.math('MULTIPLY', b.noise(30, 5), -.3)), -.008, .9); return b
    put(box(.3, 3.1, 24, .01).move(-4.9, 0, 3), bricks(False)); put(box(.40, .09, 24, .01).move(-4.9, 3.1, 3), g); put(box(30, 3.1, .3, .01).move(10, 0, -4.6), bricks(True)); put(box(30, .09, .4, .01).move(10, 3.1, -4.6), g)
    iron = Mat('iron'); wv = iron.noise(1.2, 8, stretch=(1, 1, .3)); iron.set(iron.ramp(wv, [(.35, '#7c8a8c'), (.55, '#8a7a6a'), (.7, '#7a4526')]), .6, metal=.3); q = sheet(lambda u, v: (5.2 + u * 6, v * 2.9, -4.25 + .035 * np.sin(u * 6 / .076)), 640, 1); put(q, iron)
    ru = Mat('rub'); ru.set('#1b1b1c', .75); ty = lambda: lathe([(.20, 0), (.29, .005), (.315, .03), (.32, .09), (.315, .15), (.29, .175), (.20, .18), (.19, .09), (.20, 0)], 40)
    for x, z, n in ((-4.0, -3.7, 5), (-3.25, -3.85, 3), (7.2, -3.4, 4)): [put(ty().move(x + R.normal(0, .03), i * .182, z + R.normal(0, .03)), ru) for i in range(n)]
    put(ty().rot(z=1.25).move(-4.35, .35, .55), ru); dr = Mat('drum'); dr.set(dr.ramp(dr.noise(2.5, 8), [(.45, '#2f5f7a'), (.6, '#6b3d24')]), .55, metal=.2); [put(lathe([(0, 0), (.29, 0), (.30, .02), (.29, .04), (.29, .29), (.30, .30), (.29, .31), (.29, .58), (.30, .59), (.29, .61), (.29, .86), (.30, .88), (.28, .88), (.27, .86), (0, .86)], 40).move(x, 0, z), dr) for x, z in ((3.4, -3.9), (4.1, -3.75))]
    pal = Mat('pallet'); pal.set(pal.ramp(pal.noise(3, 7, stretch=(1, 9, 9)), [(.3, '#6e5a44'), (.7, '#a68a66')]), .85); [put(box(.10, 1.2, .02, .003).move(1.2 + i * .15, .05, 0).rot(x=-.22).move(0, 0, -4.12), pal) for i in range(8)]; [put(box(1.2, .10, .04, .003).move(1.72, y, -.03).rot(x=-.22).move(0, 0, -4.12), pal) for y in (.1, .6, 1.1)]
    T_ = [put(tuft(s, 30, .2), vcol('w' + str(s), .7, .35), 'tuft') for s in range(3)]; [setattr(t, 'location', (0, 0, -50)) for t in T_]
    for _ in range(240): inst(T_[R.integers(3)], *((-4.7 + abs(R.normal(0, .12)), 0, R.uniform(-4.4, 9)) if R.random() < .4 else (R.uniform(-4.6, 14), 0, -4.4 + abs(R.normal(0, .12)))), R.uniform(.4, 1.5), R.uniform(0, 6))
    # the open side of the yard: old containers, sheds and a pylon or two, so there is something to see all the way round
    def tin(name, a, b): m = Mat(name); w = m.n('TexWave'); w.inputs['Scale'].default_value = 1.1; w.wave_profile = 'SIN'; w.bands_direction = 'X'; m.L.new(m.geo.outputs['Position'], w.inputs[0]); m.set(m.ramp(m.noise(.9, 9, stretch=(1, 1, .35)), [(.42, a), (.56, b), (.70, '#5a3420')]), .6, w.outputs['Fac'], .03, .5, metal=.2); return m
    tins = [tin('tin%d' % i, a, b) for i, (a, b) in enumerate((('#7c3f33', '#8a4a3a'), ('#3d5f70', '#4a6d7c'), ('#7a7f5a', '#8b8f69'), ('#a8a498', '#8f8b7f')))]
    for x, z, y, a, k in ((-7.5, 17, 0, .12, 0), (-6.9, 17.2, 2.6, .05, 1), (.5, 19, 0, -.08, 2), (8.5, 18, 0, .3, 3), (8.6, 18.1, 2.6, .22, 0), (17, 13, 0, 1.2, 1), (19, 5.5, 0, 1.5, 0), (19.2, 5.2, 2.6, 1.6, 2), (21, -2, 0, 1.4, 3)): put(box(6.06, 2.59, 2.44, .03).rot(y=a).move(x, y, z), tins[k])
    for x, z, w, h, d, k in ((-26, 44, 26, 8, 14, 3), (6, 52, 34, 7, 14, 1), (42, 36, 22, 9, 26, 3), (54, 2, 16, 7, 30, 2)):
        put(box(w, h, d, .02).move(x, 0, z), tins[k])
    for x, z in ((-14, 34), (16, 38), (36, 18)): put(tube([(x, 0, z), (x, 10.5, z)], .14, 8), tins[3]); put(tube([(x - 1.1, 9.8, z), (x + 1.1, 9.8, z)], .07, 6), tins[3])
    world('yard', (.3, .8), .9, ramp=[(.0, '#c9cdd0'), (.3, '#c2c7cc'), (1., '#aab2ba')], cloud=(.35, .7), ccol=('#a9afb5', '#d6d8d8'), cs=.5, sun=(.7, '#fff4e4'), soft=.5, power=.72)
LIGHT_ONLY = False
class Enough(Exception): pass
def scene(place):
    kit.MATS.clear()
    if not LIGHT_ONLY: return globals()[place]()
    # only the sun and the lamps
    src = __import__('inspect').getsource(globals()[place]).splitlines(); g = dict(globals()); [exec(l.strip(), g) for l in src if l.startswith('    world(') or l.startswith('    lamp(')]
