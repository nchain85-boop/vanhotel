"""Hotel Handbrake: the van, and the hotel inside it. build() gives every piece, tagged with the moving part (node) and the step of the makeover it arrives in (st)."""
import numpy as np
from body import *
SW, RW = (-1.76, -.52, 1.21, 1.68), .62            # rear side window; rear door half width
DOOR = (-.38, .74, .508, 1.795)                      # sliding door
AX = (1.42, -1.30); WR = .315
ORANGE, CREAM, OAK, OAK2, INK = '#d9622b', '#f1e6d2', '#c39a68', '#a97d4e', '#2a2320'
S = []
def add(q, st=0, node=None, w=None):
    if node is not None: q.node = node
    q.st = st; q.w = w
    if isinstance(q, M): S.append(q)
    return q
def rim(loop, side, r=.0105, node='', st=0):
    add(wire(loopline(loop, .003, side), r, node=node), st); add(wire(loopline(rounded_in(loop, .013), .0045, side), .0032, 'chrome', '#e8e8e8', 5, node), st)
def rounded_in(loop, d):
    p = np.array(loop); a = np.roll(p, 1, 0); b = np.roll(p, -1, 0); t = b - a; t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; n = np.c_[-t[:, 1], t[:, 0]]; c = p.mean(0); s = np.sign(((c - p) * n).sum(1).sum()); return p + n * d * s
def slab(x0, x1, y0, y1, z0, z1, r=.004, c=OAK, m='wood', k=1., along='x', n=2): return box(x1 - x0, y1 - y0, z1 - z0, r, n, c, m, k, along).move((x0 + x1) / 2, y0, (z0 + z1) / 2)
def shade_of(c, k): v = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) * k; return '#%02x%02x%02x' % tuple(int(min(255, max(0, a))) for a in v)
R = np.random.default_rng(4)

def shell():
    outer = solid_body(); inner = solid_body(.035, .50); q = cut(outer, [inner])
    side = rounded(rect(*SW), .07); cab = rounded([(.90, 1.21), (1.66, 1.21), (1.45, 1.69), (.90, 1.69)], [.06, .05, .08, .06]); dw = rounded(rect(-.22, .60, 1.21, 1.68), .07); wind = rounded(rect(-.70, .70, 1.20, 1.735), .11)
    fw = rounded(rect(-.36, .72, 1.21, 1.68), .07); bw = [rounded(rect(*sorted((s * .055, s * .55)), 1.20, 1.68), .06) for s in (-1, 1)]
    holes = [prism(side, 'z', -1.2, 1.2), prism(cab, 'z', -1.2, 1.2), prism(wind, 'x', 1.0, 3), prism(fw, 'z', -1.2, -.4)]
    arch = [prism(np.array([(ax + .385 * np.cos(t), WR + .385 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 44, endpoint=False)]), 'z', *z) for ax in AX for z in ((.52, 1.2), (-1.2, -.52))]
    grille = [prism(rounded(rect(-.30, .30, .80 + i * .052, .828 + i * .052), .012, 3), 'x', 1.9, 3) for i in range(4)]
    dhole = prism(rounded(rect(*DOOR), .06), 'z', .5, 1.2); dpart = prism(rounded(rect(DOOR[0] + .006, DOOR[1] - .006, DOOR[2] + .006, DOOR[3] - .006), .056), 'z', .5, 1.2)
    rhole = prism(rounded(rect(-RW, RW, .508, 1.80), .05), 'x', -3, -1.8); rp = [prism(rounded(rect(*sorted((s * .004, s * (RW - .006))), .514, 1.794), .03), 'x', -3, -1.8) for s in (-1, 1)]
    add(cut(q, holes + arch + grille + [dhole, rhole]), 0, '')
    add(cut(cut(q, [dpart], 'INTERSECT'), [prism(dw, 'z', .4, 1.2)]), 0, 'slide')
    for s, p, w in zip((-1, 1), rp, bw): add(cut(cut(q, [p], 'INTERSECT'), [prism(w, 'x', -3, -1.8)]), 0, 'doorF' if s < 0 else 'doorN')
    # glass that follows the body
    g = cut(solid_body(.014), [solid_body(.019, .4)]); G = lambda p, node='': (lambda k: (setattr(k, 'm', 'glass'), add(k, 0, node)))(cut(g, [p], 'INTERSECT'))
    for z in ((.4, 1.2), (-1.2, -.4)): G(prism(side, 'z', *z)); G(prism(cab, 'z', *z))
    G(prism(wind, 'x', 1.0, 3)); G(prism(fw, 'z', -1.2, -.4)); G(prism(dw, 'z', .4, 1.2), 'slide')
    for s, w in zip((-1, 1), bw): G(prism(w, 'x', -3, -1.8), 'doorF' if s < 0 else 'doorN')
    for s in (-1, 1): rim(side, s); rim(cab, s)
    rim(fw, -1); rim(dw, 1, node='slide')
    onrear = lambda p, off: np.c_[-(L - inset(p[:, 1]) + off), p[:, 1], p[:, 0]]; onfront = lambda p, off: np.c_[frontx(p[:, 1], p[:, 0]) + off, p[:, 1], p[:, 0]]
    for s, w in zip((-1, 1), bw): add(wire(onrear(w, .003), .010, node='doorF' if s < 0 else 'doorN')); add(wire(onrear(rounded_in(w, .012), .004), .003, 'chrome', '#e8e8e8', 5, 'doorF' if s < 0 else 'doorN'))
    dense = np.array([wind[i] * (1 - t) + wind[(i + 1) % len(wind)] * t for i in range(len(wind)) for t in np.linspace(0, 1, 8 if np.linalg.norm(wind[i] - wind[(i + 1) % len(wind)]) > .1 else 1, endpoint=False)]); add(wire(onfront(dense, .003), .013)); add(wire(onfront(rounded_in(dense, .016), .005), .004, 'chrome', '#e8e8e8', 5))
    # cab door, seen as a gap
    cd = rounded([(.84, .47), (1.02, .47), (1.12, .70), (1.38, .765), (1.68, .72), (1.80, .80), (1.80, 1.12), (1.51, 1.79), (.84, 1.79)], .05)
    for s in (-1, 1): add(wire(loopline(cd, -.001, s), .0042, 'black', '#050505', 5))
    # belt trim, gutter, sliding rail
    belt = ring(BELT + .004, -.004); hid = lambda p: (p[:, 2] > 0) & (p[:, 0] > DOOR[0]) & (p[:, 0] < DOOR[1]); rear = lambda p: (p[:, 0] < -1.9) & (np.abs(p[:, 2]) < RW)
    i0 = np.argmax(hid(belt) & ~np.roll(hid(belt), -1)) + 1; b2 = np.roll(belt, -i0, 0); runs, cur = [], []
    for p, h in zip(b2, hid(b2) | rear(b2)):
        if h:
            if len(cur) > 1: runs.append(np.array(cur))
            cur = []
        else: cur.append(p)
    if len(cur) > 1: runs.append(np.array(cur))
    for r in runs: add(wire(r, .0075, 'chrome', '#ececec', 6, loop=False))
    zz = lambda y, o=0: W - float(inset(y)) + o
    add(wire(np.array([(x, BELT + .004, zz(BELT + .004, .004)) for x in np.linspace(DOOR[0] + .01, DOOR[1] - .01, 6)]), .0075, 'chrome', '#ececec', 6, 'slide', False))
    for s, n in ((-1, 'doorF'), (1, 'doorN')): add(wire(np.array([(-(L - inset(BELT + .004) + .004), BELT + .004, s * z) for z in np.linspace(.012, RW - .012, 4)]), .0075, 'chrome', '#ececec', 6, n, False))
    gut = ring(SHOULD + .055, -.008); add(wire(gut, .008, 'body', '#ffffff', 6))
    add(slab(-1.72, -.36, .985, 1.012, zz(1, -.004), zz(1, .010), .004, '#dddddd', 'chrome')); add(slab(-1.70, -.38, .994, 1.003, zz(1, .008), zz(1, .0115), .001, '#0a0a0a', 'black'))
    # handles, hinges, fuel flap
    def handle(x, y, z, node='', turn=0):
        h = [slab(-.055, .055, -.012, .012, .020, .032, .005, '#e9e9e9', 'chrome')] + [slab(a - .008, a + .008, -.009, .009, -.004, .022, .003, '#e9e9e9', 'chrome') for a in (-.043, .043)] + [slab(-.066, .066, -.022, .022, -.003, .004, .003, '#cfcfcf', 'chrome')]
        for k in h: k.rot(y=turn); k.move(x, y, z); add(k, 0, node)
    handle(-.24, 1.03, zz(1.03), 'slide'); handle(.94, 1.03, zz(1.03)); handle(.94, 1.03, -zz(1.03), turn=np.pi); handle(-(L - .0), .98, .10, 'doorN', -np.pi / 2)
    for s, n in ((-1, 'doorF'), (1, 'doorN')):
        for y in (.66, 1.02, 1.62): add(tube([(-(L - inset(y)) - .008, y - .035, s * (RW - .004)), (-(L - inset(y)) - .008, y + .035, s * (RW - .004))], .009, 8, '#ffffff', 'body'), 0, '')
    fl = rounded(rect(-1.90, -1.74, .86, 1.0), .03); add(wire(loopline(fl, -.001, 1), .003, 'black', '#050505', 5))
    return dict(side=side, cab=cab, dw=dw, fw=fw, bw=bw)
def frontx(y, z):
    """Where the front of the van is, at this height and distance across."""
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); o = []
    for a, b in zip(y.ravel(), z.ravel()): r = ring(a); r = r[r[:, 0] > .9]; r = r[np.argsort(r[:, 2])]; o.append(np.interp(b, r[:, 2], r[:, 0]))
    return np.array(o).reshape(y.shape)
def face(q, x, y, z, a=0): return q.rot(z=-np.pi / 2).rot(y=a).move(x, y, z)       # turn a lathe to look forward (+x)
def outside():
    for s in (-1, 1):
        for y, r, kind in ((.875, .105, 'head'),):
            x = float(frontx(y, s * .54)) - .004; a = -s * .16
            add(face(lathe([(r + .022, -.03), (r + .024, .012), (r + .012, .026), (r, .022), (r - .004, .005)], 40, '#eeeeee', 'chrome'), x, y, s * .54, a)); add(face(lathe([(r - .002, .010), (r * .8, .026), (r * .45, .038), (0, .043)], 36, '#ffffff', 'lens'), x, y, s * .54, a)); add(face(lathe([(r - .002, .006), (r * .7, -.012), (0, -.028)][::-1], 30, '#dddddd', 'chrome'), x, y, s * .54, a))
        x = float(frontx(.70, s * .56)); add(face(lathe([(.036, -.01), (.038, .010), (.030, .022), (0, .028)], 24, '#f2a02a', 'amber'), x, .70, s * .56, -s * .2)); add(face(lathe([(.044, -.01), (.045, .006), (.038, .010)], 24, '#eeeeee', 'chrome'), x, .70, s * .56, -s * .2))
        # tail lights
        z = s * .735; xr = -(L - .0)
        for y0, y1, c, m in ((.78, .90, '#c4161c', 'tail'), (.905, .965, '#f2a02a', 'amber')): add(slab(-.02, .018, y0, y1, -.045, .045, .012, c, m, n=3).rot(y=s * .32).move(xr + .012, 0, z))
        add(slab(-.012, .010, .768, .977, -.055, .055, .010, '#e8e8e8', 'chrome').rot(y=s * .32).move(xr + .016, 0, z))
        # mirrors
        p = curve([(1.60, 1.24, s * .84), (1.66, 1.25, s * .93), (1.70, 1.31, s * .985)], 9); add(tube(p, .007, 8, '#e8e8e8', 'chrome')); add(slab(-.018, .018, 0, .19, -.055, .055, .016, '#e8e8e8', 'chrome', n=3).rot(y=s * .15).move(1.705, 1.28, s * 1.0)); add(slab(-.003, .003, .012, .178, -.045, .045, .002, '#8899a0', 'mirror').rot(y=s * .15).move(1.685, 1.28, s * 1.0))
        # wiper
        q = np.array([(1.22, s * .05 + .0), (1.25, s * .22), (1.30, s * .46)]); pp = np.c_[frontx(q[:, 0], q[:, 1]) + .016, q]; add(tube(curve(pp, 10), .0045, 6, '#15161a', 'black'))
    # badge: a key
    x = float(frontx(1.0, 0)); add(face(lathe([(.050, 0), (.052, .008), (.046, .012), (.0, .013)], 32, '#eeeeee', 'chrome'), x, 1.035, 0)); k = [tube([(0, .018 * np.cos(t) + .014, .018 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 18)], .004, 6, INK, 'black'), tube([(0, -.004, 0), (0, -.036, 0)], .004, 6, INK, 'black'), tube([(0, -.034, 0), (0, -.034, .012)], .0035, 6, INK, 'black'), tube([(0, -.024, 0), (0, -.024, .009)], .0035, 6, INK, 'black')]; [add(q.move(x + .015, 1.035, 0)) for q in k]
    add(slab(-.03, .0, .79, 1.0, -.31, .31, .004, '#0c0c0d', 'black').move(float(frontx(.9, 0)) - .045))
    # bumpers
    for front in (1, -1):
        r = ring(.44, -.045); keep = r[(r[:, 0] * front > 1.76)]; keep = keep[np.argsort(np.arctan2(keep[:, 2], keep[:, 0] * front - 1.4))]; q = tube(keep, .034, 12, '#efe9dc', 'enamel'); c = q.v[:, 1].mean(); q.v[:, 1] = c + (q.v[:, 1] - c) * 1.75; add(q)
        for s in (-1, 1): e = np.abs(keep[:, 2] - s * .42).argmin(); p = keep[e]; add(slab(-.022, .022, .375, .505, -.03, .03, .014, '#1a1a1c', 'rubber', n=3).move(p[0] + front * .032, 0, p[2]))
        add(slab(-.006, .006, .39, .49, -.215, .215, .004, '#eef0ea' if front > 0 else '#f3c53a', 'enamel').move(front * (abs(keep[:, 0]).max() + .040)))
        t = letters('ROOM 1', 'Overpass.ttf', .095, .002, INK, 'black', 1.1); t.rot(y=np.pi / 2 * front).move(front * (abs(keep[:, 0]).max() + .0475), .408, 0); add(t)
    # wheels
    for i, ax in enumerate(AX):
        for s in (-1, 1):
            tw = .088; P = [(.205, -tw * .85), (.225, -tw), (.285, -tw * .98), (.307, -tw * .80), (WR, -tw * .55), (WR, tw * .55), (.307, tw * .80), (.285, tw * .98), (.225, tw), (.205, tw * .85)]; W_ = [lathe(P, 56, '#191a1c', 'rubber')]
            for a in (-.045, -.015, .015, .045): W_.append(lathe([(WR + .0015, a - .004), (WR - .006, a), (WR + .0015, a + .004)], 48, '#08090a', 'black'))
            W_.append(lathe([(.212, -.08), (.212, .062), (.205, .070), (.196, .064), (.186, .036), (.150, .030), (.125, .046), (.085, .050), (.0, .050)], 48, '#ffffff', 'rim')); W_.append(lathe([(.098, .046), (.095, .062), (.075, .080), (.04, .090), (0, .093)], 36, '#eeeeee', 'chrome')); W_.append(lathe([(.236, .0885), (.262, .0892), (.262, .0875)], 56, '#e9e2d2', 'rubber'))
            for k in range(12): t = k / 12 * 6.2832; W_.append(lathe([(.013, 0), (0, .001)], 10, '#070708', 'black').move(.168 * np.cos(t), .0345, .168 * np.sin(t)))
            for w in W_: w.rot(x=np.pi / 2 * s).move(ax, WR, s * .745); add(w, 0, 'wheel')
    for ax in AX:
        for s in (-1, 1):
            t = np.linspace(-.22, np.pi + .22, 26); a = sheet(lambda u, v: (ax + .39 * np.cos(-.25 + u * (np.pi + .5)), WR + .39 * np.sin(-.25 + u * (np.pi + .5)), s * (.50 + v * .345)), 26, 2, '#101012', 'black'); add(solid(a, .006)); add(tube([(ax + .388 * np.cos(q), WR + .388 * np.sin(q), s * (W - .002)) for q in np.linspace(.02, np.pi - .02, 30)], .009, 8, '#ffffff', 'body'))
    add(slab(-1.95, 1.75, .27, .33, -.52, .52, .01, '#141416', 'black')); add(tube([(-1.5, .27, .35), (-2.12, .25, .35)], .022, 12, '#77736c', 'steel'))
    # step under the sliding door
    add(slab(-.30, .66, .30, .325, .82, .98, .008, '#26272a', 'rubber'))
def cab():
    sc = '#6b4a36'
    for z in (-.40, .40):
        for a in (slab(-.24, .22, .66, .80, -.23, .23, .05, sc, 'leather', n=4), slab(-.08, .05, .80, 1.32, -.22, .22, .05, sc, 'leather', n=4).rot(z=.0)): add(a.move(1.05, 0, z))
        add(slab(-.05, .04, 1.34, 1.50, -.12, .12, .035, sc, 'leather', n=4).move(1.02, 0, z)); add(slab(-.2, .2, .5, .67, -.2, .2, .01, '#1b1b1d', 'black').move(1.05, 0, z))
    add(slab(1.50, 1.86, .92, 1.15, -.74, .74, .05, '#ffffff', 'body', n=4)); add(slab(1.49, 1.51, .98, 1.10, -.60, -.22, .008, '#141416', 'black')); add(slab(.62, 1.9, .47, .505, -.78, .78, .004, '#33302c', 'rubber'))
    c = np.array([1.36, 1.08, -.40]); th = np.linspace(0, 2 * np.pi, 40); n = np.array([-.80, .60, 0]); u = np.array([.60, .80, 0]); w = np.array([0, 0, 1.]); add(tube([c + .185 * (u * np.cos(t) + w * np.sin(t)) for t in th], .012, 10, '#efe6d3', 'enamel', cap=False))
    for t in (.5, np.pi - .5, 1.5 * np.pi): add(tube([c - n * .02, c + .185 * (u * np.sin(t) + w * np.cos(t))], .008, 8, '#e8e8e8', 'chrome'))
    add(tube([c, c - n * .3], .018, 10, '#1a1a1c', 'black'))
def lining():
    """Step 2: timber floor, walls and ceiling."""
    z_ = lambda y, s, o=.05: s * (W - float(inset(y)) - o); T1 = .012
    for i in range(12):   # floor
        w = 1.60 / 12; z = -.80 + (i + .5) * w; b = -1.985 + (0 if i % 2 else .0); cuts = [b, -.9 + .35 * (i % 3), .78]
        for a, c in zip(cuts, cuts[1:]): add(slab(a + .0015, c - .0015, .500, .520, z - w / 2 + .001, z + w / 2 - .001, .0025, shade_of('#b48a5c', R.uniform(.86, 1.08)), 'floor'), 2)
    def board(x0, x1, y0, y1, s, c=OAK):
        q = slab(x0, x1, 0, 1, -T1 / 2, T1 / 2, .003, shade_of(c, R.uniform(.92, 1.06)), 'wood'); t = q.v[:, 1].copy(); y = y0 + t * (y1 - y0); lo, hi = z_(y0, s), z_(y1, s); q.v[:, 1] = y; q.v[:, 2] += lo + (hi - lo) * t; q.map(1.); return add(q, 2)
    pitch = .088
    for s in (-1, 1):
        x1 = .80 if s < 0 else DOOR[0] - .03
        for i in range(8): board(-1.99, x1, .522 + i * pitch, .522 + (i + 1) * pitch - .004, s)
        for wx in ((SW,) if s > 0 else (SW, (-.36, .72, 1.21, 1.68))):   # window surrounds: a deep oak tray
            loop = rounded(rect(wx[0] - .0, wx[1] + .0, wx[2], wx[3]), .07); a = np.c_[loop, [z_(y, s, .012) for y in loop[:, 1]]]; b = np.c_[loop, [z_(y, s, .066) for y in loop[:, 1]]]; big = rounded(rect(wx[0] - .035, wx[1] + .035, wx[2] - .035, wx[3] + .035), .09); c = np.c_[big, [z_(y, s, .066) for y in big[:, 1]]]; d = np.c_[big, [z_(y, s, .052) for y in big[:, 1]]]
            n = len(loop); f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(3) for i in range(n)]; q = M(np.vstack([a, b, c, d]), f if s > 0 else [t[::-1] for t in f], None, OAK2, 'wood', smooth=30).map(1.); add(q, 2)
        cols = [(-1.99, SW[0] - .03), (SW[1] + .03, (-.36 - .03) if s < 0 else x1)] + ([(.75, .80)] if s < 0 else [])
        for a, b in cols:
            if b - a > .02: [board(a, b, .522 + i * pitch, min(1.745, .522 + (i + 1) * pitch - .004), s) for i in range(8, 14)]
        board(-1.99, x1, 1.715, 1.775, s)
    # white cove, then ceiling slats
    for s in (-1, 1): add(solid(sheet(lambda u, v: (-1.99 + u * 2.79, 1.775 + .108 * np.sin(v * np.pi / 2), s * (z_(1.775, 1) - .15 * (1 - np.cos(v * np.pi / 2)))), 4, 8, '#f3ece0', 'enamel'), .006), 2)
    for i in range(10): w = 1.20 / 10; z = -.60 + (i + .5) * w; add(slab(-1.99, .80, 1.884, 1.896, z - w / 2 + .002, z + w / 2 - .002, .003, shade_of('#d3ae80', R.uniform(.94, 1.06)), 'wood'), 2)
    # rear door linings
    for s, n in ((-1, 'doorF'), (1, 'doorN')):
        for i in range(8): y0 = .50 + i * .084; add(slab(-2.048, -2.036, y0, y0 + .080, *sorted((s * .03, s * (RW - .04))), .003, shade_of(OAK, R.uniform(.92, 1.06)), 'wood', along='z'), 2, n)
    add(slab(-2.0, -1.985, .47, .5065, -.62, .62, .004, '#c9a24a', 'brass'), 2); add(slab(DOOR[0] + .02, DOOR[1] - .02, .47, .505, .795, .81, .004, '#c9a24a', 'brass'), 2)
    for s in (-1, 1): add(slab(-1.995, -1.96, .50, 1.80, *sorted((s * (RW - .005), s * (RW + .06))), .005, OAK2, 'wood', along='y'), 2)
    add(slab(-1.995, -1.96, 1.79, 1.85, -.68, .68, .005, OAK2, 'wood', along='z'), 2)
def over(under, top):
    """Keep the blanket on top of the duvet instead of inside it."""
    from scipy.interpolate import griddata
    n = len(under) // 2; u = under[:n]; h = griddata(u[:, [0, 2]], u[:, 1], top[:, [0, 2]], method='linear'); v = top.copy(); m = len(v) // 2; ok = ~np.isnan(h); need = np.zeros(m)
    lo = np.where(ok, h + .010, -9)[:m] - np.minimum(v[:m, 1], v[m:, 1]); lift = np.clip(lo, 0, None); lift = np.maximum(lift, 0); v[:m, 1] += lift; v[m:, 1] += lift; return v
BED = (-1.94, .06, -.765, .285)                    # x, x, z, z
def bed():
    x0, x1, z0, z1 = BED; P = []
    for i in range(3): a = x0 + .02 + i * (x1 - x0 - .04) / 3; b = a + (x1 - x0 - .04) / 3; add(slab(a + .004, b - .004, .56, .75, z1 - .035, z1 - .015, .005, shade_of(OAK, 1 + .03 * i), 'wood'), 3); q = lathe([(0, 0), (.010, 0), (.010, .012), (.016, .020), (.012, .028), (0, .030)], 16, '#c9a24a', 'brass').rot(x=np.pi / 2).move((a + b) / 2, .675, z1 - .015); add(q, 3)
    add(slab(x0, x1, .522, .775, z0, z1 - .035, .004, OAK2, 'wood'), 3)
    add(slab(x0, x1, .775, .80, z0, z1, .005, OAK, 'wood'), 3, 'bed'); m = box(x1 - x0 - .02, .15, z1 - z0 - .02, .035, 4, '#f4efe6', 'cotton', .3).move((x0 + x1) / 2, .80, (z0 + z1) / 2); add(m, 3, 'bed')
    import os
    p = HERE / 'sim/duvet.npz'
    if p.exists():
        d = np.load(p); q = M(d['v'], [tuple(f) for f in d['f']], d['uv'] , '#ffffff', 'duvet', smooth=180); add(q, 3, 'bedding'); q = M(over(d['v'], d['tv']), [tuple(f) for f in d['tf']], d['tuv'], '#ffffff', 'throw', smooth=180); add(q, 3, 'bedding')
    d = np.load(HERE / 'sim/pillow.npz'); f = [tuple(t) for t in d['f']]
    for (x, y, z, a, b, c, k) in ((-.14, 1.045, -.50, .12, 1.12, .04, (1.18, 1.0, .95)), (-.15, 1.045, .02, -.10, 1.10, -.05, (1.16, 1.0, .95)),):
        q = M(d['v'].copy() * [k[0], k[1], k[2]], f, d['uv'], '#ffffff', 'cotton', smooth=180); q.rot(y=np.pi / 2).rot(z=c).rot(z=b).rot(y=a).move(x, y, z); add(q, 3, 'bedding')
    q = M(d['v'].copy() * [.86, .72, .9], f, d['uv'], '#ffffff', 'cushion', smooth=180); q.rot(y=np.pi / 2).rot(z=.95).rot(y=.3).move(-.33, 1.045, -.22); add(q, 3, 'bedding')
CAB = (-1.93, -.44, .47, .775)
def cabinet():
    x0, x1, z0, z1 = CAB; add(slab(x0, x1, .522, 1.02, z0 + .015, z1, .004, OAK2, 'wood'), 3); add(slab(x0 - .005, x1 + .01, 1.02, 1.045, z0 - .01, z1, .006, '#e9e2d4', 'stone', .5, n=3), 3)
    for i in range(4): a = x0 + i * (x1 - x0) / 4; b = a + (x1 - x0) / 4; add(slab(a + .004, b - .004, .545, 1.005, z0, z0 + .017, .005, '#ffffff', 'cupboard'), 3); add(tube([((a + b) / 2 - .03, .95, z0 - .016), ((a + b) / 2 + .03, .95, z0 - .016)], .005, 8, '#c9a24a', 'brass'), 3); [add(tube([((a + b) / 2 + t, .95, z0), ((a + b) / 2 + t, .95, z0 - .016)], .004, 6, '#c9a24a', 'brass'), 3) for t in (-.024, .024)]
    y = 1.045
    # books, mug, plant, bell, little radio
    x = -.62
    for w, h, c in ((.022, .19, '#7d2f2a'), (.030, .17, '#e0b84e'), (.018, .20, '#34546b'), (.026, .18, '#efe6d3'), (.034, .165, '#6d7f4e')):
        add(slab(x - w, x, y, y + h, .60, .735, .003, c, 'label'), 3); add(slab(x - w + .003, x - .003, y + .003, y + h - .003, .605, .742, .001, '#efe8d8', 'paper'), 3); x -= w + .001
    add(mug('#efe6d3').move(-.86, y, .60), 3); [add(q.move(-1.72, y, .635), 3) for q in plant(.0, 26, .20)]
    add(slab(-1.40, -1.14, y + .008, y + .148, .60, .69, .014, '#c8512c', 'enamel', n=3), 3); add(slab(-1.385, -1.265, y + .025, y + .13, .596, .602, .003, '#2a2320', 'linen', .1), 3); add(lathe([(0, 0), (.022, 0), (.022, .010), (0, .012)], 20, '#e9ddc4', 'enamel').rot(x=-np.pi / 2).move(-1.20, y + .10, .600), 3); add(tube([(-1.16, y + .14, .66), (-1.05, y + .33, .70)], .0022, 5, '#dddddd', 'chrome'), 3)
def mug(c, r=.037, h=.082):
    q = lathe([(0, .004), (r * .8, 0), (r, .010), (r, h), (r - .004, h + .001), (r - .005, h - .004), (r - .006, .014), (0, .010)], 28, c, 'ceramic'); t = tube([(r - .003 + .028 * np.sin(a), h * .52 - .026 * np.cos(a), 0) for a in np.linspace(0, np.pi, 12)], .0048, 8, c, 'ceramic'); return join([q, t])
def plant(y, n, L_):
    pot = lathe([(0, 0), (.045, 0), (.060, .10), (.062, .105), (.056, .106), (.050, .09), (0, .088)], 28, '#b9603c', 'terracotta'); soil = lathe([(.052, .088), (0, .094)], 20, '#2c211a', 'terracotta'); r = np.random.default_rng(3); lv = []
    for i in range(n):
        a = i * 2.4; el = r.uniform(.5, 1.45); l = L_ * r.uniform(.7, 1.1); p = np.array([(0, .09, 0), (np.cos(a) * np.cos(el) * l * .5, .09 + np.sin(el) * l * .62, np.sin(a) * np.cos(el) * l * .5), (np.cos(a) * np.cos(el) * l, .09 + np.sin(el) * l * .85, np.sin(a) * np.cos(el) * l)]); c = curve(p, 8); lv.append(tube(c, .0014, 4, '#5c7a3a', 'leaf', cap=False))
        t = c[-1] - c[-3]; t /= np.linalg.norm(t); side = np.cross(t, [0, 1, 0]); side /= np.linalg.norm(side) + 1e-9; up = np.cross(side, t); s = r.uniform(.034, .05)
        lv.append(sheet(lambda u, v: c[-1] + t * (u * s * 1.7) + side * ((v - .5) * s * 1.5 * np.sin(np.pi * u ** .8) ** .8) + up * (abs(v - .5) * s * .35 - u * u * s * .5), 7, 4, shade_of('#55803f', r.uniform(.8, 1.2)), 'leaf'))
    return [pot, soil, join(lv)]
KIT = (-.31, .47, .30, .775)
def kitchen():
    x0, x1, z0, z1 = KIT; K = lambda q: add(q, 4, 'kitchen')
    add(slab(x0 - .02, x1 + .02, .505, .525, .30, .80, .004, '#3a3a3c', 'steel'), 4)
    K(slab(x0, x1, .53, .93, z0 + .015, z1 - .017, .004, OAK2, 'wood')); K(slab(x0 - .005, x1 + .005, .93, .955, z0, z1 + .006, .006, '#e9e2d4', 'stone', .5, n=3))
    for a, b, y0, y1 in ((x0, .06, .54, .92), (.06, x1, .54, .70), (.06, x1, .70, .92)): K(slab(a + .004, b - .004, y0 + .003, y1 - .003, z1 - .017, z1, .005, '#ffffff', 'cupboard')); K(tube([((a + b) / 2 - .045, y1 - .045, z1 + .018), ((a + b) / 2 + .045, y1 - .045, z1 + .018)], .005, 8, '#c9a24a', 'brass')); [K(tube([((a + b) / 2 + t, y1 - .045, z1 - .002), ((a + b) / 2 + t, y1 - .045, z1 + .018)], .004, 6, '#c9a24a', 'brass')) for t in (-.036, .036)]
    y = .955
    # stove
    K(slab(.10, .43, y, y + .022, .40, .70, .008, '#26272a', 'enamel', n=3))
    for x in (.185, .345):
        K(lathe([(.030, 0), (.030, .010), (.022, .014), (0, .014)], 24, '#3b3b3d', 'steel').move(x, y + .022, .54))
        for k in range(4): a = k * np.pi / 2 + .785; K(tube([(x + .018 * np.cos(a), y + .044, .54 + .018 * np.sin(a)), (x + .070 * np.cos(a), y + .044, .54 + .070 * np.sin(a)), (x + .070 * np.cos(a), y + .022, .54 + .070 * np.sin(a))], .0035, 6, '#151517', 'black'))
        K(lathe([(.013, 0), (.013, .014), (.010, .016), (0, .016)], 16, '#e8e8e8', 'chrome').rot(x=np.pi / 2).move(x, y + .011, .70))
    # kettle
    kx, ky, kz = .185, y + .047, .54; K(lathe([(0, 0), (.066, 0), (.074, .012), (.076, .05), (.062, .092), (.040, .108), (.036, .110)], 40, '#c22f27', 'enamel').move(kx, ky, kz)); K(lathe([(.040, .108), (.036, .116), (.012, .124), (.008, .128), (.011, .138), (0, .143)], 28, '#c22f27', 'enamel').move(kx, ky, kz)); K(tube(curve([(kx - .066, ky + .045, kz), (kx - .098, ky + .066, kz), (kx - .112, ky + .098, kz)], 10), np.linspace(.015, .008, 10), 10, '#c22f27', 'enamel')); K(tube(curve([(kx - .052, ky + .092, kz), (kx - .05, ky + .150, kz), (kx, ky + .178, kz), (kx + .05, ky + .150, kz), (kx + .052, ky + .092, kz)], 22), .0055, 8, '#1b1b1d', 'black'))
    # frying pan with an egg
    px, py = .345, y + .047; K(lathe([(0, 0), (.066, 0), (.082, .030), (.080, .031), (.064, .004), (0, .004)], 40, '#2a2b2d', 'steel').move(px, py, .54)); K(tube(curve([(px + .076, py + .024, .55), (px + .13, py + .038, .60), (px + .16, py + .042, .64)], 8), .008, 8, '#7a4a2a', 'wood'))
    r = np.random.default_rng(8); n = 30; e = [(0, .010, 0)] + [((.040 + .008 * np.sin(3 * t + 1) + .004 * np.sin(5 * t)) * k * np.cos(t), .004 + .006 * (1 - k ** 3), (.040 + .008 * np.sin(3 * t + 1)) * k * np.sin(t)) for k in (.5, .85, 1) for t in np.linspace(0, 6.2832, n, endpoint=False)]; f = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)] + [(1 + k * n + i, 1 + k * n + (i + 1) % n, 1 + (k + 1) * n + (i + 1) % n, 1 + (k + 1) * n + i) for k in range(2) for i in range(n)]; K(M(e, f, None, '#fbf7ee', 'egg', smooth=180).move(px, py + .001, .54)); K(lathe([(.017, 0), (.014, .008), (.007, .012), (0, .013)], 20, '#f0a01c', 'egg').move(px + .004, py + .009, .537))
    # sink, tap, board, mugs
    K(slab(-.27, -.02, y - .002, y + .003, .42, .68, .002, '#d6d8d8', 'chrome')); K(slab(-.255, -.035, y + .0005, y + .0042, .435, .665, .001, '#5e6466', 'steel')); K(tube(curve([(-.145, y, .385), (-.145, y + .15, .385), (-.145, y + .20, .43), (-.145, y + .175, .49)], 18), .008, 10, '#c9a24a', 'brass')); K(lathe([(.018, 0), (.016, .012), (0, .014)], 16, '#c9a24a', 'brass').move(-.145, y, .385))
    K(slab(.005, .085, y, y + .016, .36, .74, .006, '#b98552', 'wood', along='z')); [K(mug(c).rot(y=a).move(x, y, z)) for c, x, z, a in (('#efe6d3', -.235, .725, .5), ('#e0b84e', -.125, .730, 2.4))]
def curtains():
    for s, wx in ((1, SW), (-1, SW), (-1, (-.36, .72, 1.21, 1.68))):
        z = s * (W - float(inset(1.7)) - .085); add(tube([(wx[0] - .05, 1.70, z), (wx[1] + .05, 1.70, z)], .005, 8, '#c9a24a', 'brass'), 5)
        for a, d in ((wx[0] - .035, 1), (wx[1] + .035, -1)):
            def f(u, v): w = .20 * (1 - .22 * np.sin(v * np.pi) ** 2 * .6); p = u * 7 * 2 * np.pi; return (a + d * u * w, 1.705 - v * .52, z + s * .035 * (v ** 1.0) * -.0 + (.011 + .004 * v) * np.sin(p + .7 * np.sin(v * 4)) - s * .028 * v)
            q = sheet(f, 70, 12, '#ffffff', 'curtain', (.6, .52)); add(solid(q, .0016), 5)
BULBS = []
def lights():
    """Step 5: strip along the cove, bulbs round the back doors, two reading lamps."""
    for s in (-1, 1): add(slab(-1.95, .76, 1.868, 1.880, *sorted((s * .598, s * .612)), .003, '#ffffff', 'strip'), 5)
    r = np.random.default_rng(2); path = [(-1.945, y, .635) for y in np.linspace(.98, 1.74, 6)] + [(-1.945, 1.80 - .022 * np.sin((t * 6 % 1) * np.pi), .60 - 1.20 * t) for t in np.linspace(0, 1, 40)] + [(-1.945, y, -.635) for y in np.linspace(1.74, .98, 6)]
    p = curve(path, 150); p[:, 0] += .004 * np.sin(np.arange(150)); add(tube(p, .0022, 5, '#3b2f22', 'black'), 5)
    for i in range(4, 150, 7): q = p[i]; add(lathe([(.0055, 0), (.0055, -.012), (0, -.012)][::-1], 8, '#2c2620', 'black').move(*q), 5); add(lathe([(0, -.044), (.008, -.040), (.0125, -.030), (.0105, -.018), (.0055, -.011)], 10, '#ffffff', 'bulb').move(*q), 5); BULBS.append((q[0], q[1] - .028, q[2]))
    for s in (-1, 1):
        x = -.455; zw = s * (W - float(inset(1.45)) - .058); add(lathe([(.034, 0), (.034, .010), (.012, .016), (0, .016)], 24, '#c9a24a', 'brass').rot(x=-s * np.pi / 2).move(x, 1.42, zw), 5)
        a = np.array([x, 1.42, zw]); b = np.array([x, 1.46, zw - s * .11]); add(tube(curve([a, (x, 1.415, zw - s * .07), b], 12), .0055, 8, '#c9a24a', 'brass'), 5); n = 20
        def pleat(u, v): t = u * 2 * np.pi; k = .046 + .030 * v; k += .0028 * np.cos(t * 36) * (.6 + .4 * v); return (b[0] + k * np.sin(t), b[1] + .075 - v * .105, b[2] + k * np.cos(t))
        add(sheet(pleat, 144, 4, '#ffffff', 'shade'), 5); add(lathe([(0, .0), (.018, .012), (.022, .030), (.012, .048), (0, .05)], 14, '#ffffff', 'bulb').move(b[0], b[1] - .004, b[2]), 5)
def reception():
    """Step 6: a carpet, a bell, a clipped tree and somewhere to sit."""
    n = 40
    def f(u, v): z = .96 + v * 1.75; return (.18 + (u - .5) * .74, .012 + .006 * np.sin(v * 23 + u * 2) * np.sin(v * 7) + .004 * np.sin(u * 9 + v * 5), z)
    q = solid(sheet(f, 12, n, '#ffffff', 'carpet', (.74, 1.75)), .009); add(q, 6)
    for z in np.linspace(1.10, 2.64, 2):
        pass
    # bell on the kitchen counter's neighbour: a small stool
    sx, sz = -.62, 1.50; add(lathe([(0, 0), (.165, 0), (.17, .012), (.165, .024), (0, .024)], 40, OAK, 'wood').map(1.).move(sx, .56, sz), 6); [add(tube([(sx + .10 * np.cos(a), .56, sz + .10 * np.sin(a)), (sx + .165 * np.cos(a), .0, sz + .165 * np.sin(a))], np.array([.012, .016]), 10, OAK2, 'wood'), 6) for a in (.4, 2.5, 4.6)]
    by = .584; add(lathe([(0, 0), (.052, 0), (.054, .008), (.046, .013), (0, .013)], 32, '#2a2320', 'enamel').move(sx, by, sz), 6); add(lathe([(.048, .017), (.049, .022), (.042, .040), (.026, .052), (.008, .057), (0, .057)], 36, '#e2b64f', 'brass').move(sx, by, sz), 6, 'bell'); add(lathe([(.005, .055), (.005, .066), (.008, .069), (.007, .074), (0, .076)], 14, '#e2b64f', 'brass').move(sx, by, sz), 6, 'bell')
    # clipped tree in a pot
    for tx, tz in ((.98, 1.22),):
        add(lathe([(0, 0), (.115, 0), (.15, .24), (.158, .25), (.148, .255), (.138, .22), (0, .215)], 36, '#e9e2d4', 'ceramic').move(tx, 0, tz), 6); add(lathe([(.14, .222), (0, .23)], 24, '#2c211a', 'terracotta').move(tx, 0, tz), 6); add(tube([(tx, .22, tz), (tx + .006, .5, tz), (tx, .74, tz)], .012, 8, '#6b4c33', 'wood'), 6)
        r = np.random.default_rng(6); lv = []
        for i in range(1500):
            d = r.normal(0, 1, 3); d /= np.linalg.norm(d); p = d * .175 * r.uniform(.84, 1.03); a = np.cross(d, r.normal(0, 1, 3)); a /= np.linalg.norm(a); a = a * .8 + d * .6; b = np.cross(a, d); s = r.uniform(.011, .018); k = r.uniform(.7, 1.25); v = [p, p + (a + b * .55) * s, p + a * s * 2.1, p + (a - b * .55) * s]; lv.append(M(v, [(0, 1, 2, 3)], None, shade_of('#466f36', k), 'leaf', smooth=0))
        lv.append(lathe([(0, -.15)] + [(.15 * np.sin(t), -.15 * np.cos(t)) for t in np.linspace(.2, 2.9, 12)] + [(0, .15)], 20, '#22381c', 'leaf')); add(join(lv).move(tx, .88, tz), 6)
SIGN = []
def sign():
    """Step 7: the name on the roof, in bulbs, and painted on the side."""
    from skimage.morphology import skeletonize
    z0 = .05; y0 = 2.20
    for x in np.linspace(-1.22, .46, 5):
        for z in (-.16, .02): add(tube([(x, 1.985, z), (x, 2.17 if z < 0 else y0 + .55, z)], .011, 8, '#26272b', 'black'), 7)
        add(tube([(x, 1.99, -.16), (x, y0 + .45, .01)], .008, 6, '#26272b', 'black'), 7)
    for y, z in ((2.055, .02), (y0 + .50, .02), (2.055, -.16)): add(tube([(-1.30, y, z), (.54, y, z)], .011, 8, '#26272b', 'black'), 7)
    x = -1.20; size = .93
    for ch in 'HOTEL':
        q = letters(ch, 'Bungee-Regular.ttf', size, .10, '#ffffff', 'signface', bevel=.004); lo, hi = q.v.min(0), q.v.max(0); q.move(x - lo[0], y0 - lo[1], z0 + .05); w = hi[0] - lo[0]
        tris = [q.v[[f[0], f[k], f[k + 1]]] for f in q.f for k in range(1, len(f) - 1) if abs(np.cross(q.v[f[1]] - q.v[f[0]], q.v[f[2]] - q.v[f[0]])[2]) > 1e-9]; res = 260; from skimage.draw import polygon; im = np.zeros((int(.75 * res) + 40, int(w * res) + 40), bool)
        for t in tris: r, c = polygon((t[:, 1] - y0) * res + 20, (t[:, 0] - x) * res + 20, im.shape); im[r, c] = 1
        add(q, 7); sk = np.argwhere(skeletonize(im)); pts = []
        import scipy.ndimage as nd; dist = nd.distance_transform_edt(im); sk = sk[dist[sk[:, 0], sk[:, 1]] > .05 * res * .9]
        for p in sk[np.argsort(-dist[sk[:, 0], sk[:, 1]] + sk[:, 0] * .02)]:
            if all(np.hypot(*(p - k)) > .078 * res for k in pts): pts.append(p)
        for p in pts: X, Y = (p[1] - 20) / res + x, (p[0] - 20) / res + y0; add(lathe([(0.022, 0), (.022, .004), (.016, .006)], 12, '#c9a24a', 'brass').rot(x=np.pi / 2).move(X, Y, z0 + .1045), 7); add(lathe([(.012, .004), (.021, .017), (.020, .032), (.010, .043), (0, .045)], 12, '#ffffff', 'signbulb').rot(x=np.pi / 2).move(X, Y, z0 + .1045), 7); SIGN.append((X, Y, z0 + .12))
        x += w + .052
    print('sign ends at', x)
    # rack with luggage behind the sign
    for z in (-.60, -.24): add(tube([(-1.85, 2.055, z), (.7, 2.055, z)], .011, 8, '#26272b', 'black'), 7)
    for x in np.linspace(-1.8, .65, 6): add(tube([(x, 1.99, -.60), (x, 2.055, -.60), (x, 2.055, -.24), (x, 1.99, -.24)], .008, 6, '#26272b', 'black'), 7)
    def case(x, y, z, w, h, d, c, a=0):
        for q in (slab(-w / 2, w / 2, 0, h, -d / 2, d / 2, .022, c, 'leather', .3, n=3), slab(-w / 2 - .002, w / 2 + .002, h * .56, h * .56 + .006, -d / 2 - .002, d / 2 + .002, .001, INK, 'black'), *[slab(t - .012, t + .012, -.002, h + .003, -d / 2 - .003, d / 2 + .003, .002, '#8a5a34', 'leather') for t in (-w * .3, w * .3)], tube(curve([(-.05, h * .5, d / 2 + .0), (-.045, h * .5, d / 2 + .03), (.045, h * .5, d / 2 + .03), (.05, h * .5, d / 2)], 12), .006, 8, '#8a5a34', 'leather')): add(q.rot(y=a).move(x, y, z), 7)
    case(-1.52, 2.068, -.42, .58, .19, .36, '#7d3b2b', .04); case(-1.54, 2.262, -.43, .44, .15, .30, '#c79a55', -.08); case(.30, 2.068, -.42, .50, .24, .32, '#3f5a52', .02)
    t = letters('Handbrake', 'Bungee-Regular.ttf', .20, .0016, '#ffffff', 'lettering'); c = (t.v[:, 0].min() + t.v[:, 0].max()) / 2; t.v[:, 0] = .18 + (t.v[:, 0] - c) * .94 / np.ptp(t.v[:, 0]); t.move(0, .74, W + .0012); add(t, 7, 'slide')   # on the sliding door
def junk():
    q = lambda x: add(x, -1, 'junk'); r = np.random.default_rng(1)
    for x, y, z, w, h, d, a in ((-1.55, .50, -.42, .50, .36, .42, .1), (-1.50, .86, -.45, .36, .26, .34, -.25), (-.95, .50, -.50, .42, .30, .36, -.12)): q(box(w, h, d, .006, 2, shade_of('#b08a5c', r.uniform(.85, 1.05)), 'card', .4).rot(y=a).move(x, y, z)); q(box(w * .98, .002, .05, 0, 1, '#cdb48a', 'card').rot(y=a).move(x, y + h + .001, z))
    q(lathe([(0, 0), (.085, 0), (.087, .006), (.085, .19), (.088, .195), (.080, .197), (.078, .18), (0, .18)], 32, '#c8c8c4', 'steel').move(-1.1, .50, .30)); q(lathe([(.20, 0), (.30, .01), (.315, .08), (.30, .16), (.20, .17), (.19, .08), (.20, 0)], 40, '#1b1c1e', 'rubber').move(-.35, .50, -.42))
def build():
    S.clear(); BULBS.clear(); SIGN.clear(); shell(); outside(); cab(); lining(); bed(); cabinet(); kitchen(); curtains(); lights(); reception(); sign(); junk(); return S
if __name__ == '__main__':
    clear(); s = build(); print(len(s), 'pieces', sum(len(f) - 2 for q in s for f in q.f), 'triangles'); from collections import Counter; c = Counter()
    for q in s: c[q.st, q.m] += sum(len(f) - 2 for f in q.f)
    print(c.most_common(16))
