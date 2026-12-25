"""Turn the plates and baked light into the small files the page loads: python pack.py PLATES BAKES SITE"""
import sys, json, os, shutil, numpy as np
from PIL import Image
from develop import exr
P, K, S = sys.argv[1:4]; EYE = {'in': (-.05, 1.42, -.12), 'pano': (-.6, 1.3, 1.6), 'orbit': (-.1, 1.9, 0)}; AIM = {'in': np.pi, 'pano': 0, 'orbit': 0}; SPAN = {'in': (74, 17, 19), 'pano': (360, 90, 90), 'orbit': (360, 48, 62)}
[os.makedirs(f'{S}/{d}', exist_ok=True) for d in ('view/s', 'light/s', 'data')]
for p in ('yard', 'lake', 'snow', 'city'):
    if not all(os.path.exists(f'{P}/{p}-{k}.exr') for k in EYE): continue
    meta = {}
    for k in EYE:
        a = exr(f'{P}/{p}-{k}.exr')
        if k == 'pano': a = a[:, (np.arange(a.shape[1]) + 0) % a.shape[1]]
        m = float(np.clip(np.percentile(a.max(-1), 99.93), .5, 14)); w, u, d = np.radians(SPAN[k]); meta[k] = dict(k=round(m, 4), eye=EYE[k], span=[round(float(AIM[k]), 6), *[round(float(x), 6) for x in (w, u, d)]]); im = Image.fromarray((np.cbrt(np.clip(a / m, 0, 1)) * 255 + .5).astype('u1')); im.save(f'{S}/view/{p}-{k}.webp', quality=90, method=6)
        if k != 'pano': im.resize((im.width * 5 // 8, im.height * 5 // 8), Image.LANCZOS).save(f'{S}/view/s/{p}-{k}.webp', quality=89, method=6)
    json.dump(meta, open(f'{S}/view/{p}.json', 'w'), separators=(',', ':'))
for f in sorted(os.listdir(K)):
    if f.endswith('.png'): im = Image.open(f'{K}/{f}'); im.save(f'{S}/light/{f[:-4]}.webp', quality=93, method=6); im.resize((im.width * 5 // 8, im.height * 5 // 8), Image.LANCZOS).save(f'{S}/light/s/{f[:-4]}.webp', quality=93, method=6)
if os.path.exists(f'{K}/van.bin.gz'):
    shutil.copy(f'{K}/van.bin.gz', f'{S}/data/van.bin.gz'); L = json.load(open(f'{K}/light.json')); m = json.load(open(f'{K}/van.json')) if os.path.exists(f'{K}/van.json') else None
    if m: m['light'] = L; json.dump(m, open(f'{S}/data/van.json', 'w'), separators=(',', ':'))
if os.path.exists(f'{K}/extra.json'): [shutil.copy(f'{K}/extra.{e}', f'{S}/data/extra.{e}') for e in ('json', 'bin.gz')]
