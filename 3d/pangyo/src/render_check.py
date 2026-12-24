import bpy, sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lights
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--')+1:]; out, mode, views = a[0], a[1], a[2:]
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cameras.json'))); SZ = dict(D['size']); SZ.update({'living-03': [1500, 1000], 'living-15': [1500, 1000], 'index-hero-02': [1500, 1000], 'entrance-05': [1000, 1500], 'kitchen-12': [1000, 1500]})
s = bpy.context.scene; lights.cycles(int(os.environ.get("SPP", "32"))); RM = json.loads(s['ROOMS'])
def only(room):
    lights.setup(mode, room)
    for c in bpy.data.collections: c.hide_render = c.name[0] == 'G' or (c.name not in ('X', 'R_'+room) if room else c.name.startswith('R_'))
    e = bpy.data.materials['led'].node_tree.nodes['Principled BSDF']; e.inputs['Emission Color'].default_value = (1, .95, .87, 1); e.inputs['Emission Strength'].default_value = 4 if room and (room[:2] == 'ba' or mode != 'day') else 0
    for n, st in (('panel', 3 if mode != 'day' else 1.2), ('glowstrip', 3)): b = bpy.data.materials[n].node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, .95, .87, 1); b.inputs['Emission Strength'].default_value = st
for o in bpy.data.objects:
    if o.name[0] == 'd' and o.name[2:4] == 'r_': o.hide_render = True  # 문을 열고 찍은 사진들
cur = 0
for m, tex, st in (('bg_forest', 'forest', 1.6), ('bg_kitchen', 'forest_k', 1.8), ('bg_foyer', None, 1.2)):
    mt = bpy.data.materials[m]; mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); lp = nt.nodes.new('ShaderNodeLightPath'); e = nt.nodes.new('ShaderNodeEmission'); mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = st * (.12 if mode != 'day' else 1); nt.links.new(lp.outputs['Is Camera Ray'], mm.inputs[0]); nt.links.new(mm.outputs[0], e.inputs[1]); nt.links.new(e.outputs[0], o.inputs[0])
    if tex: t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex', tex+'.webp')); nt.links.new(t.outputs[0], e.inputs[0])
s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.exposure = float(os.environ.get('EXP', '0'))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam
for v in views:
    rm = next((x for x in RM if v.startswith(x)), None)
    if rm != cur: only(rm); cur = rm
    c = D['cams'][v]; W, Hh = SZ[v]; cy, sy, cp, sp = math.cos(c[3]), math.sin(c[3]), math.cos(c[7]), math.sin(c[7])
    F = Vector((cy*cp, sy*cp, sp)); R = Vector((sy, -cy, 0)); U = R.cross(F); r = c[8]; R2 = R*math.cos(r) - U*math.sin(r); U2 = R*math.sin(r) + U*math.cos(r)
    cam.matrix_world = Matrix.Translation(c[:3]) @ Matrix((R2, U2, -F)).transposed().to_4x4()
    d = cam.data; d.sensor_fit = 'HORIZONTAL'; d.sensor_width = 36; d.lens = c[4]/W*36; d.shift_x = (W/2-c[5])/W; d.shift_y = (c[6]-Hh/2)/W; d.clip_start = .02
    k = 900/max(W, Hh); s.render.resolution_x = round(W*k); s.render.resolution_y = round(Hh*k); s.render.image_settings.file_format = 'JPEG'; s.render.filepath = f'{out}/{mode}_{v}.jpg'; bpy.ops.render.render(write_still=True)
