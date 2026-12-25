"""Lay the van out flat, bake the light that reaches it in every place, and write the meshes: python bake.py OUT [size] [samples] [states...]
With EXTRA=1 it does the swappable wheels and roof loads instead, into extra.* beside the van."""
import os, sys, json, gzip, time, numpy as np, bpy
from collections import defaultdict
from van import *
import van, scenery, oidn
from look import pose, TINT
from PIL import Image
from scipy.ndimage import distance_transform_edt
OUT = sys.argv[1]; SZ = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 40; ONLY = sys.argv[4:]; t0 = time.time(); clear(); pieces = build(); EXTRA = bool(os.environ.get('EXTRA')); pieces += extras() if EXTRA else []; sc = bpy.context.scene; V = lambda *a: print(*a, round(time.time() - t0), 's', flush=True)
HULL = lambda q: q.st in (0, 2); LOOSE = ('slide', 'doorF', 'doorN'); TINY = {'black': .25, 'chrome': .3, 'bulb': .2, 'lanternglass': .2, 'glass': 0, 'leaf': .45, 'brass': .4, 'strip': .3, 'rubber': .4, 'lens': .3, 'steel': .4, 'mirror': .2}
def bmat():
    m = bpy.data.materials.new('b'); m.use_nodes = True; nt = m.node_tree; a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; d = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(a.outputs[0], d.inputs[0]); nt.links.new(d.outputs[0], nt.nodes['Material Output'].inputs[0]); t = nt.nodes.new('ShaderNodeTexImage'); t.name = 'T'; nt.nodes.active = t; return m
BM = bmat(); groups = {'hull': [], 'goods': []}; VAR = lambda q: getattr(q, 'var', None)
for q in pieces:
    q.big = 'extra' if VAR(q) else 'hull' if HULL(q) else 'goods'; q.rest = q.v.copy()
    c = q.copy(); c.st = q.st
    if q.m in TINT: c.c = np.tile(srgb(TINT[q.m]), (len(q.v), 1))
    if q.m == 'body': c.c = np.where(q.v[:, 1:2] > BELT + .003, srgb(CREAM), srgb(ORANGE))
    if q.st >= 0: pose(c, True)
    o = give(c, q.m); q.o = o; me = o.data; me.materials.clear(); me.materials.append(BM); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    if q.smooth <= 0: bpy.ops.object.shade_flat()
    elif q.smooth < 180: bpy.ops.object.shade_smooth_by_angle(angle=np.radians(q.smooth))
    n = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', n); q.nl = len(me.loops); w = n.reshape(-1, 3); q.nm = np.stack([w[:, 0], w[:, 2], -w[:, 1]], 1)
    if q.st >= 0 and q.node in ('doorF', 'doorN'):     # back to the closed door's own directions
        s = -1 if q.node == 'doorF' else 1; r = M(q.nm, [], None).rot(y=-s * 1.95); q.nm = r.v
    me.uv_layers.new(name='light'); me.uv_layers.active = me.uv_layers['light']; groups.setdefault(q.big, []).append(q)
V('built', len(pieces))
bake_obs = {}
for g, qs in groups.items():
    if EXTRA and g != 'extra': continue
    obs = [q.o for q in qs]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=np.radians(66), island_margin=0, area_weight=.4); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for q in qs: u = q.o.data.uv_layers['light'].data; a = np.empty(len(u) * 2, 'f4'); u.foreach_get('uv', a); u.foreach_set('uv', a * np.float32(TINY.get(q.m, 1) * (1.35 if q.m in ('duvet', 'cotton', 'cushion', 'throw') else 2 if q.node == 'kitchen' and q.m in ('enamel', 'ceramic', 'egg') else 1)))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.0022, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    for q in qs: u = q.o.data.uv_layers['light'].data; a = np.empty(len(u) * 2, 'f4'); u.foreach_get('uv', a); q.ul = a.reshape(-1, 2)
    V('laid out', g)
# ---- write the meshes
bag = defaultdict(list); [bag[(q.big, q.st, q.node, q.m)].append(q) for q in pieces if not EXTRA or VAR(q)]; blob = bytearray(); meta = {'meshes': [], 'light': {}, 'bulbs': np.round(BULBS, 4).tolist(), 'lantern': np.round(LANTERN, 4).tolist()}
def add_(a):
    while len(blob) % 4: blob.append(0)
    o = len(blob); blob.extend(np.ascontiguousarray(a).tobytes()); return o
def indoors(p):
    """Inside the van's skin, allowing for its rounded corners."""
    d = inset(p[:, 1]) + .02; a, b = L - d, W - d; x = p[:, 0] + np.where(p[:, 0] > 0, nose(p[:, 1]) * ss(.5, 1.95, p[:, 0]), 0); r = np.where(x > 0, .30, .13)
    u, w = np.abs(x) - (a - r), np.abs(p[:, 2]) - (b - r); corner = (u > 0) & (w > 0); return (p[:, 1] > .497) & (p[:, 1] < 1.93) & np.where(corner, np.hypot(u, w) < r - .003, (u < r) & (w < r))
def tuck(p):
    """Keep the lining inside the rounded back corners."""
    d = inset(p[:, 1]) + .012; r = .138; cx, cz = -(L - d - r), W - d - r; u, w = cx - p[:, 0], np.abs(p[:, 2]) - cz; h = np.hypot(u, w); k = np.where((u > 0) & (w > 0) & (h > r), r / np.maximum(h, 1e-6), 1); q = p.copy(); far = k < 1; q[far, 0] = (cx - u * k)[far]; q[far, 2] = (np.sign(p[:, 2]) * (cz + w * k))[far]; return q
for (g, st, node, m), qs in bag.items():
    if st == 2:
        for q in qs: q.rest = tuck(np.asarray(q.rest))
    rows, tris, base = [], [], 0
    for q in qs:
        li = np.concatenate([np.array(f) for f in q.f]); uv = q.uv if q.uv is not None else np.zeros((len(q.v), 2)); c = q.c[li]; r = np.c_[q.rest[li], q.nm, uv[li], q.ul, c, indoors(q.rest)[li]]; k = 0; t = []
        for f in q.f: t += [(k, k + i, k + i + 1) for i in range(1, len(f) - 1)]; k += len(f)
        rows.append(r); tris.append(np.array(t) + base); base += len(r)
    a = np.vstack(rows); T = np.vstack(tris); lo, hi = a[:, :3].min(0), a[:, :3].max(0); sp = np.maximum(hi - lo, 1e-6); ulo = a[:, 6:8].min(0); us = np.maximum(a[:, 6:8].max(0) - ulo, 1e-6); w = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, 1) ** (1 / 2.4) - .055)
    pk = np.c_[(a[:, :3] - lo) / sp * 65535 + .5, np.clip(np.round(a[:, 3:6] * 127), -127, 127) + 128, (a[:, 6:8] - ulo) / us * 65535 + .5, np.clip(a[:, 8:10], 0, 1) * 65535 + .5, np.clip(w(a[:, 10:13]) * 255 + .5, 0, 255), a[:, 13] * 255].astype('i4'); pk, inv = np.unique(pk, axis=0, return_inverse=True); T = inv.ravel()[T]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    seen, order = np.unique(T.ravel(), return_index=True); seq = seen[np.argsort(order)]; back = np.empty(len(pk), 'i8'); back[seq] = np.arange(len(seq)); T = back[T]; pk = pk[seq]; n = len(pk); wide = n > 65535
    meta['meshes'].append(dict(g=g, st=int(st), node=node, m=m, n=n, i=int(T.size), lo=lo.round(5).tolist(), sp=sp.round(6).tolist(), ulo=ulo.round(5).tolist(), us=us.round(5).tolist(), p=add_(np.c_[pk[:, :3], np.zeros(n)].astype('u2')), q=add_(np.c_[pk[:, 3:6] - 128, np.zeros(n)].astype('i1')), u=add_(pk[:, 6:8].astype('u2')), b=add_(pk[:, 8:10].astype('u2')), c=add_(pk[:, 10:14].astype('u1')), x=add_(T.astype('u4' if wide else 'u2').ravel()), xw=4 if wide else 2))
NAME = 'extra' if EXTRA else 'van'; gzip.open(f'{OUT}/{NAME}.bin.gz', 'wb', 9).write(bytes(blob)); json.dump(meta, open(f'{OUT}/{NAME}.json', 'w'), separators=(',', ':')); V('mesh', len(blob) >> 10, 'KB', sum(e['n'] for e in meta['meshes']), 'points', sum(e['i'] for e in meta['meshes']) // 3, 'triangles')
# ---- light
def clean(a):
    k = max(1e-5, float(np.percentile(a, 99.9)) * 1.6); q = np.ascontiguousarray(np.sqrt(np.clip(a / k, 0, 1)), 'f4'); out = np.zeros_like(q); h, w = q.shape[:2]; d = oidn.NewDevice(); oidn.CommitDevice(d); f = oidn.NewFilter(d, 'RT'); oidn.SetSharedFilterImage(f, 'color', q, oidn.FORMAT_FLOAT3, w, h); oidn.SetSharedFilterImage(f, 'output', out, oidn.FORMAT_FLOAT3, w, h); oidn.CommitFilter(f); oidn.ExecuteFilter(f); assert out.any() or not a.any(), oidn.GetDeviceError(d); oidn.ReleaseFilter(f); oidn.ReleaseDevice(d); return out ** 2 * k
def surroundings(place):
    """The real scenery is slow to bounce light around in, so the van is lit by a round picture taken in the middle of it, the same sun and lamps, and the ground it stands on."""
    from develop import exr
    scenery.LIGHT_ONLY = True; scenery.scene(place); scenery.LIGHT_ONLY = False; keep_ = [o for o in bpy.data.objects if o.type == 'LIGHT']
    a = exr(f'{PANO}/{place}-pano.exr'); h, w = a.shape[:2]; im = bpy.data.images.new('sky', w, h, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; a = np.roll(a, w // 4 * 0, 1); im.pixels.foreach_set(np.concatenate([np.clip(a[::-1], 0, 20), np.ones((h, w, 1))], -1).astype('f4').ravel()); im.pack()
    wd = bpy.data.worlds.new('n'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = im; mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.vector_type = 'POINT'; mp.inputs['Rotation'].default_value = (0, 0, 0); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0]); wd.cycles.sampling_method = 'MANUAL'; wd.cycles.sample_map_resolution = 512
    give(M([(-9, 0, -7), (9, 0, -7), (9, 0, 9), (-9, 0, 9)], [(3, 2, 1, 0)], None, {'yard': '#8d8b85', 'lake': '#5f5f35', 'snow': '#eef2f8', 'city': '#242529'}[place], 'ground'), 'g')
    if place == 'yard': [give(b, 'wall') for b in (box(.3, 3.1, 24, 0, c='#96553f', m='wallside').move(-4.9, 0, 3), box(30, 3.1, .3, 0, c='#96553f', m='wallside').move(10, 0, -4.6))]
PANO = os.environ.get('PANO', '/home/user/work/pano')
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = SPP; cy.use_adaptive_sampling = False; cy.max_bounces = 6; cy.diffuse_bounces = 5; cy.sample_clamp_indirect = 5; cy.transparent_max_bounces = 4; sc.render.bake.margin = 0; sc.render.use_persistent_data = True
STATES = ('lamps', 'lantern', 'lake', 'yardbare', 'yard', 'snow', 'city')     # yard comes straight after yardbare, because it puts the colours back
LIGHT = 'extra-light' if EXTRA else 'light'; lib = json.load(open(f'{OUT}/{LIGHT}.json')) if ONLY and __import__('os').path.exists(f'{OUT}/{LIGHT}.json') else {}
def finish(im, g, state, t):
    global lib; a = np.empty(SZ * SZ * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(SZ, SZ, 4)[::-1]; d, ix = distance_transform_edt(a[..., 3] < .5, return_indices=True); a = np.where((d < 7)[..., None], a[ix[0], ix[1]][..., :3], 0).astype('f4'); bpy.data.images.remove(im); a = clean(a); m = a.max(-1); s = max(1e-4, float(np.percentile(m[m > 0], 99.5))); lib[f'{g}-{state}'] = round(s, 5); Image.fromarray((np.sqrt(np.clip(a / s, 0, 1)) * 255 + .5).astype('u1')).save(f'{OUT}/{g}-{state}.png'); V(g, state, round(s, 3), 'took', round(time.time() - t))
    json.dump(lib, open(f'{OUT}/{LIGHT}.json', 'w'))
for state in STATES:
    if ONLY and state not in ONLY: continue
    keep = set(bpy.data.objects); place = state.replace('bare', ''); bare = state == 'yardbare'
    if state in ('lamps', 'lantern'):
        wd = bpy.data.worlds.new('n'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[1].default_value = 0; gm = bpy.data.materials.new('g'); gm.use_nodes = True; o = give(M([(-9, 0, -9), (9, 0, -9), (9, 0, 9), (-9, 0, 9)], [(3, 2, 1, 0)], None, '#6a6a64', 'ground'), 'g')
        if state == 'lamps':
            for s in (-1, 1):
                l = scenery.lamp((-.6, 1.858, s * .60), '#ffffff', 7, kind='AREA', to=(-.6, 0, s * .45)); l.data.shape = 'RECTANGLE'; l.data.size = .02; l.data.size_y = 2.6; l.rotation_euler = (0, 0, np.pi / 2)
                scenery.lamp((-.455, 1.462, s * (W - .062 - .055 - .11)), '#ffffff', 1.5, .02)
            for p in BULBS: scenery.lamp(p, '#ffffff', .11, .012)
        else: [scenery.lamp(p, '#ffffff', 5., .035) for p in van.LANTERN]
    else: surroundings(place)
    for q in pieces:     # before the makeover the van is a tired white, inside and out
        if q.m == 'body' and (bare or state == 'yard'):
            c = np.tile(srgb('#b4ae9f'), (len(q.v), 1)) if bare else np.where(q.v[:, 1:2] > BELT + .003, srgb(CREAM), srgb(ORANGE)); q.o.data.color_attributes['Col'].data.foreach_set('color', np.c_[c, np.ones(len(c))].astype('f4').ravel())
    # Flat copies, joined up. The still parts throw shadows on each other. The doors, and things that glow or are not there yet, only receive.
    flat = {}
    for g in ('hull', 'goods'):
        for kind in ('still', 'loose'):
            cps = []
            for q in groups[g]:
                q.o.hide_render = True
                off = q.m in ('glass', 'bulb', 'lanternglass', 'strip') or (q.st == -1 and not bare) or (q.st > 0 and bare) or (state == 'lamps' and q.m == 'shade') or q.node in LOOSE
                if q.m == 'glass' or off != (kind == 'loose') or EXTRA and (q.st == 7 or q.node == 'wheel'): continue
                k = q.o.copy(); k.data = q.o.data.copy(); sc.collection.objects.link(k); k.hide_render = False; k.data.uv_layers.active = k.data.uv_layers['light']; cps.append(k)
            if not cps: continue
            bpy.ops.object.select_all(action='DESELECT'); [k.select_set(True) for k in cps]; bpy.context.view_layer.objects.active = cps[0]; bpy.ops.object.join(); k = bpy.context.view_layer.objects.active; k.visible_shadow = k.visible_diffuse = kind == 'still'; k.data.uv_layers.active = k.data.uv_layers['light']; flat[g, kind] = k
    if EXTRA:     # one choice at a time, so they do not shade each other
        if bare: [bpy.data.objects.remove(o) for o in set(bpy.data.objects) - keep]; scenery.kit.MATS.clear(); continue
        t = time.time(); im = bpy.data.images.new('b', SZ, SZ, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; BM.node_tree.nodes['T'].image = im; BM.node_tree.nodes.active = BM.node_tree.nodes['T']; [setattr(q.o, 'hide_render', True) for q in groups['extra']]
        for i, var in enumerate(dict.fromkeys(VAR(q) for q in groups['extra'])):
            bpy.ops.object.select_all(action='DESELECT'); cps = []
            for q in groups['extra']:
                if VAR(q) == var: k = q.o.copy(); k.data = q.o.data.copy(); sc.collection.objects.link(k); k.data.uv_layers.active = k.data.uv_layers['light']; cps.append(k)
            for o in cps: o.hide_render = False; o.select_set(True)
            bpy.context.view_layer.objects.active = cps[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.data.uv_layers.active = o.data.uv_layers['light']; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_clear=i == 0); o.hide_render = True
        finish(im, 'extra', state, t)
    for g in ('hull', 'goods'):
        if EXTRA or bare and g == 'goods': continue
        t = time.time(); im = bpy.data.images.new('b', SZ, SZ, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; BM.node_tree.nodes['T'].image = im; BM.node_tree.nodes.active = BM.node_tree.nodes['T']; bpy.ops.object.select_all(action='DESELECT'); [flat[g, k].select_set(True) for k in ('still', 'loose')]; bpy.context.view_layer.objects.active = flat[g, 'still']
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_clear=True); finish(im, g, state, t)
    for o in set(bpy.data.objects) - keep: bpy.data.objects.remove(o)
    scenery.kit.MATS.clear()
meta['light'] = lib; json.dump(meta, open(f'{OUT}/{NAME}.json', 'w'), separators=(',', ':')); V('DONE')
