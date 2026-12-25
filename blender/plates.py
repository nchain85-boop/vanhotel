"""Pictures of each place, taken from where the page's camera stands: python plates.py lake OUT ext|in|pano [pixels per degree]"""
import sys, time, bpy, numpy as np, mathutils
place, OUT, kind = sys.argv[1:4]
from van import *
import van, scenery
from look import pose
EYE = {'ext': (-3.0, 1.55, 6.4), 'in': (-.05, 1.42, -.12), 'pano': (-.6, 1.3, 1.6)}
AIM = {'ext': np.arctan2(-6.4, 2.75), 'in': np.pi, 'pano': 0}                     # direction faced, as atan2(z, x)
SPAN = {'ext': (112, 46, 38), 'in': (74, 17, 19), 'pano': (360, 90, 90)}       # degrees across, up, down
def camera(kind, ppd):
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); sc.camera = o; c.type = 'PANO'; tgt = c if hasattr(c, 'panorama_type') else c.cycles; tgt.panorama_type = 'EQUIRECTANGULAR'; w, u, d = SPAN[kind]
    tgt.latitude_min, tgt.latitude_max = -np.radians(d), np.radians(u); tgt.longitude_min, tgt.longitude_max = -np.radians(w / 2), np.radians(w / 2); e = EYE[kind]; o.location = (e[0], -e[2], e[1]); a = AIM[kind]; o.rotation_euler = mathutils.Vector((np.cos(a), -np.sin(a), 0)).to_track_quat('-Z', 'Y').to_euler(); c.clip_start = .02; c.clip_end = 20000; sc.render.resolution_x = int(w * ppd); sc.render.resolution_y = int((u + d) * ppd)
def lightup(place):
    """The van's own lamps, so they fall on the ground outside."""
    if place == 'yard': return
    k = {'lake': 1., 'snow': 1., 'city': 1.}[place]
    for p in SIGN[::3]: scenery.lamp((p[0], p[1], p[2] + .05), '#ff9a4c', .55 * k, .03)
    for x in (-1.5, -.6, .3): scenery.lamp((x, 1.80, 0), '#ffa75a', 3.2 * k, .15)
if __name__ == '__main__':
    t = time.time(); ppd = float(sys.argv[4]) if len(sys.argv) > 4 else 24; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 48; clear(); s = build(); sc = bpy.context.scene
    for q in s:
        if (place == 'yard' and q.st > 0) or (place != 'yard' and q.st == -1) or q.m == 'glass': continue
        if q.m == 'body': q.c = np.where(q.v[:, 1:2] > BELT + .003, srgb(CREAM), srgb(ORANGE))
        if q.m == 'carpet': q.c = np.tile(srgb('#a3202a'), (len(q.v), 1))
        if place != 'yard' or q.node != 'kitchen': pose(q, place != 'yard')
        o = give(q, 'van'); o.visible_camera = False
    scenery.scene(place); lightup(place); camera(kind, ppd); sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.sample_clamp_indirect = 5; c.transparent_max_bounces = 4; sc.render.use_persistent_data = False
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'; sc.render.filepath = f'{OUT}/{place}-{kind}.exr'; bpy.ops.render.render(write_still=True); print(place, kind, round(time.time() - t), 's')
