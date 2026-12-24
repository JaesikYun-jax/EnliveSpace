import bpy, json, math
from mathutils import Vector
def clear():
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o, do_unlink=True)
def lamp(kind, name, loc, energy, color, look=None, **kw):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    for k, v in kw.items(): setattr(d, k, v)
    o = bpy.data.objects.new(name, d); o.location = loc
    if look is not None: o.rotation_euler = Vector(look).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o); return o
def area(name, loc, look, w, h, e, c, spread=math.pi):
    o = lamp('AREA', name, loc, e, c, look, shape='RECTANGLE', size=w, size_y=h); o.data.spread = spread; o.visible_camera = o.visible_glossy = False; return o
WARM = (1.0, .885, .765)
def rooms(mode, room):
    """방마다 따로 굽는다. 침실은 창빛(낮)/천장등(저녁), 욕실은 낮에도 등을 켠다"""
    s = bpy.context.scene; day = mode == 'day'; DLR = json.loads(s['DLR']); SKY, DUSK = (.93, .965, 1.0), (.62, .76, 1.0)
    dn = lambda n, x, y, z, e, c=WARM, r=.028, a=142, b=1: lamp('SPOT', n, (x, y, z-.018), e, c, (0, 0, -1), spot_size=math.radians(a), spot_blend=b, shadow_soft_size=r)
    if room == 'bed-a':
        area('win', (-.66, 5.46, 1.34), (1, 0, 0), 2.3, 2.3, 116 if day else 16, SKY if day else DUSK)
        area('cove', (.20, 5.46, 2.335), (-.5, 0, .85), 2.2, .015, 5 if day else 9, (1, .90, .78))
        for i, (x, y, z) in enumerate(DLR[room]): dn(f'd{i}', x, y, z, 13 if day else 27)
        area('fill', (2.9, 5.7, 2.2), (0, 0, -1), 2.6, 2.0, 7 if day else 9, (1, .965, .93))
    elif room == 'bed-b':
        area('win', (-.66, -1.36, 1.25), (1, 0, 0), 2.0, 2.3, 92 if day else 12, SKY if day else DUSK); area('panel', (2.40, -1.495, 2.208), (0, 0, -1), .5, .5, 0 if day else 40, (1, .95, .88)); area('fill', (2.6, -1.45, 2.2), (0, 0, -1), 3, 1.8, 6, (1, .97, .94))
    elif room == 'bed-c':
        area('win', (11.05, 6.42, 1.78), (-1, 0, 0), 1.6, 1.2, 92 if day else 7, (1, .985, .96) if day else DUSK); area('panel', (8.41, 6.14, 2.208), (0, 0, -1), .5, .5, 0 if day else 40, (1, .95, .88)); area('fill', (8.6, 6.1, 2.2), (0, 0, -1), 3, 2.2, 9, (1, .97, .94))
    else:
        for i, (x, y, z) in enumerate(DLR[room]): dn(f'd{i}', x, y, z, 25 if room == 'bath-a' else 21, (1, .975, .94), .034, 112, .55)
        if room == 'bath-b':
            for i, p in enumerate(json.loads(s['HALO'])): lamp('POINT', f'h{i}', p, .55, (1, .975, .94), shadow_soft_size=.012)
        area('fill', ((5.7, -1.75, 2.0) if room == 'bath-a' else (5.6, 6.9, 2.03)), (0, 0, -1), 1.4, .7, 13, (1, .985, .965))
def setup(mode, room=None):
    clear(); s = bpy.context.scene; w = s.world or bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0
    led = bpy.data.materials['led'].node_tree.nodes['Principled BSDF']; led.inputs['Emission Strength'].default_value = 0
    if room: return rooms(mode, room)
    DL = json.loads(s['DL'])
    if mode == 'day':
        area('win', (-.70, 2.07, 1.32), (1, 0, 0), 4.2, 2.4, 250, (.90, .955, 1.0))
        lamp('SUN', 'sun', (-5, 5, 5), 4.2, (1.0, .95, .88), (.80, -.50, -.58), angle=math.radians(1.2))
        area('kwin', (11.32, 3.7, 1.78), (-1, 0, -.12), 1.1, .9, 46, (.90, .96, 1.0)); area('fwin', (8.40, .52, 1.4), (-1, 0, 0), .62, 1.5, 26, (.95, .975, 1))
        area('fill', (5.2, 2.0, 2.2), (0, 0, -1), 6, 2.4, 12, (.97, .985, 1))
    else:
        area('win', (-.70, 2.07, 1.32), (1, 0, 0), 4.2, 2.4, 46, (.62, .76, 1.0)); area('kwin', (11.32, 3.7, 1.78), (-1, 0, -.12), 1.1, .9, 6, (.62, .76, 1.0))
        E = {'tv': 27, 'sofa': 32, 'gray': 27, 'kitchen': 27, 'hall1': 22, 'hall2': 18, 'foyer': 26}
        for g, L in DL.items():
            for i, (x, y) in enumerate(L): lamp('SPOT', f'{g}{i}', (x, y, 2.262), E[g], WARM, (0, 0, -1), spot_size=math.radians(140), spot_blend=1, shadow_soft_size=.028)
        lamp('SPOT', 'pend', (6.63, 1.40, 1.515), 9, (1.0, .74, .50), (0, 0, -1), spot_size=math.radians(110), spot_blend=.8, shadow_soft_size=.018)
        lamp('POINT', 'lamp', (.69, .28, 1.33), 9, (1.0, .78, .55), shadow_soft_size=.05)
        area('fill', (5.2, 2.0, 2.2), (0, 0, -1), 7, 2.6, 17, (1, .95, .90))
def cycles(samples, denoise=True):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.samples = samples; c.use_adaptive_sampling = False; c.use_denoising = denoise; c.max_bounces = 10; c.diffuse_bounces = 8; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 8
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    c.device = 'GPU'
