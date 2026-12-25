"""Quick pictures while modelling: python look.py OUT.png VIEW [width]"""
import sys, bpy, numpy as np, mathutils
from van import *
VIEWS = {'camp': ((-1.6, 1.55, 4.6), (-1.0, .75, 1.2), 42), 'far': ((-1.5, 2.2, -6.6), (0, 1.1, 0), 36), 'out': ((-3.3, 1.75, 6.2), (-.15, 1.2, .2), 36), 'front': ((4.6, 1.6, 4.6), (0, 1.1, 0), 36), 'rear': ((-5.2, 1.7, 3.0), (0, 1.1, 0), 34), 'in': ((.50, 1.50, -.10), (-2.4, 1.12, -.08), 84), 'side': ((.2, 1.5, 7.2), (-.1, 1.25, 0), 32), 'kit': ((.5, 1.75, 3.0), (.05, .9, .6), 45), 'eye': ((-.2, 1.55, 3.6), (-.3, 1.15, 0), 48)}
RGH = dict(chrome=(1, .08), brass=(1, .25), steel=(1, .35), body=(0, .22), glass=(0, .02), enamel=(0, .2), ceramic=(0, .2), rubber=(0, .7), leather=(0, .5), mirror=(1, .02), signface=(0, .3), rim=(0, .3), stone=(0, .3), wood=(0, .45), floor=(0, .4))
TINT = dict(duvet='#e9e4da', throw='#b8452c', cushion='#2f5d62', curtain='#efe3c8', cupboard='#2f5d62',  rim='#f1e6d2', shade='#f7e7c6', lens='#ffffff')
def show(out, view, w=900, opened=True, stage=9):
    clear(); s = build(); sc = bpy.context.scene
    for q in s:
        if q.st > stage or (q.st == -1 and stage > 0): continue
        q = q.copy() if False else q
        if q.m in TINT: q.c = np.tile(srgb(TINT[q.m]), (len(q.v), 1))
        if q.m == 'body': y = q.v[:, 1:2]; q.c = np.where(y > BELT + .003, srgb(CREAM), srgb(ORANGE))
        pose(q, opened); o = give(q, q.m); me = o.data; m = me.materials[0]; b = m.node_tree.nodes.get('Principled BSDF')
        if b and q.m in RGH: b.inputs['Metallic'].default_value, b.inputs['Roughness'].default_value = RGH[q.m]
        if b and q.m in ('bulb', 'lanternglass', 'strip'): b.inputs['Emission Color'].default_value = (1, .55, .22, 1); b.inputs['Emission Strength'].default_value = 9
        if q.m == 'glass': m.node_tree.nodes['Material Output']; nt = m.node_tree; g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .0; t = nt.nodes.new('ShaderNodeBsdfTransparent'); x = nt.nodes.new('ShaderNodeMixShader'); fr = nt.nodes.new('ShaderNodeFresnel'); nt.links.new(fr.outputs[0], x.inputs[0]); nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(g.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], nt.nodes['Material Output'].inputs[0])
        sm = q.smooth; me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); bpy.context.view_layer.objects.active = o; o.select_set(True)
        if sm < 180: bpy.ops.object.shade_smooth_by_angle(angle=np.radians(sm))
        o.select_set(False)
    g = give(M([(-30, 0, -30), (30, 0, -30), (30, 0, 30), (-30, 0, 30)], [(3, 2, 1, 0)], None, '#6d7a70', 'ground'), 'g'); sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True; wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; sk = nt.nodes.new('ShaderNodeTexSky'); sk.sun_elevation = .35; sk.sun_rotation = 2.4; sk.sun_intensity = .25; nt.links.new(sk.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .22
    e, t, fov = VIEWS[view]; cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; P = lambda p: mathutils.Vector((p[0], -p[2], p[1])); co.location = P(e); co.rotation_euler = (P(t) - P(e)).to_track_quat('-Z', 'Y').to_euler(); cam.angle = np.radians(fov); cam.clip_start = .02; sc.render.resolution_x = w; sc.render.resolution_y = int(w * .72); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
def pose(q, opened):
    if not opened: return
    if q.node in ('doorF', 'doorN'):
        s = -1 if q.node == 'doorF' else 1; h = np.array([-L - .01, 0, s * RW]); a = s * 1.95; q.v = q.v - h; q.rot(y=a); q.v = q.v + h
    if q.node == 'slide': q.move(-1.12, 0, .075)
    if q.node in ('kitchen', 'leg1', 'leg2'): q.move(0, dict(leg1=-.265, leg2=-.518).get(q.node, 0), .60)
    if q.node == 'rail': q.move(0, 0, .30)
if __name__ == '__main__': show(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 900, *( [bool(int(sys.argv[4])), int(sys.argv[5])] if len(sys.argv) > 5 else []))
