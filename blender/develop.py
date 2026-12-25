"""Turn a rendered plate into an ordinary picture, to look at: python develop.py IN.exr OUT.png [exposure]"""
import sys, numpy as np, OpenEXR
from PIL import Image
def exr(p): c = OpenEXR.File(p).channels(); k = next(k for k in c if 'RGB' in k) if any('RGB' in k for k in c) else None; return (c[k].pixels[..., :3] if k else np.stack([c[q].pixels for q in 'RGB'], -1)).astype('f4')
def agx(c):
    I = np.array([[.842479, .0784336, .0792237], [.0423283, .878469, .0791661], [.0423757, .0784336, .879143]]); O = np.array([[1.19687, -.0980209, -.0990297], [-.0528969, 1.1519, -.0989612], [-.0529716, -.0980434, 1.15107]]); c = np.clip(c, 0, None) @ I.T; x = np.clip((np.log2(np.maximum(c, 1e-10)) + 12.47393) / 16.5, 0, 1); x2 = x * x; x4 = x2 * x2; c = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232; c = np.clip(c, 0, None) ** 1.25; l = (c @ [.2126, .7152, .0722])[..., None]; return np.clip((l + (c - l) * 1.12) @ O.T, 0, 1)
if __name__ == '__main__': k = float(sys.argv[3]) if len(sys.argv) > 3 else 1; Image.fromarray((agx(exr(sys.argv[1]) * k) * 255 + .5).astype('u1')).save(sys.argv[2])
