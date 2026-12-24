"""blender -b prepared.blend -P bake.py -- <shell|items|방 이름> <day|evening> <해상도> <샘플> <출력.exr>"""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lights
obn, mode, res, spp, out = sys.argv[sys.argv.index('--')+1:]; res, spp = int(res), int(spp)
s = bpy.context.scene; room = obn if obn not in ('shell', 'items') else None; lights.setup(mode, room); lights.cycles(spp, False)
for c in bpy.data.collections: c.hide_render = c.name[0] in 'GX' or (c.name != 'R_'+room if room else c.name[:2] == 'R_')
ob = bpy.data.objects[obn]; img = bpy.data.images.new('LM_'+obn, res, res, alpha=False, float_buffer=True); img.colorspace_settings.name = 'Linear Rec.709'
for m in bpy.data.materials:
    if not m.node_tree: continue
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Metallic'].default_value = 0
    if m.name in [x.material.name for x in ob.material_slots if x.material]:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; m.node_tree.nodes.active = t; t.select = True
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; ob.data.uv_layers.active = ob.data.uv_layers['LM']
t0 = time.time(); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=max(3, res//680), margin_type='EXTEND', use_clear=True, target='IMAGE_TEXTURES', uv_layer='LM')
img.file_format = 'OPEN_EXR'; img.filepath_raw = out; img.save(); print(f'BAKED {obn} {mode} {res} {spp}spp {time.time()-t0:.1f}s')
