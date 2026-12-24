"""라이트맵 UV 를 펴고(거실·주방 = shell/items, 침실·욕실 = 방마다 한 덩어리) 베이크용 .blend 와 웹용 .glb 들을 만든다
blender -b scene.blend -P prepare.py -- prep.blend <glb 폴더>"""
import bpy, os, sys, math, re, json
OUT = sys.argv[sys.argv.index('--')+1]; GD = sys.argv[sys.argv.index('--')+2]; RM = json.loads(bpy.context.scene['ROOMS'])
vl = bpy.context.view_layer
DOOR = ('leaf', 'm_h', 'm_h2'); CEIL = ('dl', 'led', 'smoke', 'spr', 'spr2', 'ac', 'ac_s', 'ac_d', 'pend', 'pend_c', 'pend_w', 'led_p', 'cl_f', 'cl_p', 'cl_o', 'fan', 'fan2', 'ch')
def part(n):
    m = re.match(r'd([1-5])(r?)_(leaf|gap|g|hr|hl|hs)$', n); return 10+int(m[1]) if m else 1 if n in DOOR else 2 if n in CEIL else 0
def join(col, name):
    obs = [o for o in bpy.data.collections[col].objects]
    for o in obs:
        at = o.data.attributes.new('part', 'INT', 'FACE'); n = o.name.split('.')[0]; v = part(n)
        at.data.foreach_set('value', [v]*len(o.data.polygons))
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    vl.objects.active = obs[0]; bpy.ops.object.join(); ob = vl.objects.active; ob.name = ob.data.name = name; return ob
def lm(ob, margin):
    me = ob.data; l = me.uv_layers.new(name='LM'); me.uv_layers.active = l
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); vl.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=.3, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=margin, margin_method='FRACTION', rotate=True, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT')
    import numpy as np
    a = np.empty(len(me.loops)*2, 'f'); me.uv_layers['LM'].data.foreach_get('uv', a); a = a.reshape(-1, 2); A3 = sum(p.area for p in me.polygons); t = 0
    for p in me.polygons: q = a[list(p.loop_indices)]; t += abs(sum(q[i][0]*q[i-1][1]-q[i-1][0]*q[i][1] for i in range(len(q))))/2
    print(f'LM {ob.name}: 면적 {A3:.1f}m2, UV 사용률 {t:.2f}, 4096 기준 {math.sqrt(t*4096**2/A3):.0f}px/m, tris {sum(len(p.vertices)-2 for p in me.polygons)}')
A = join('A', 'shell'); lm(A, .0012); B = join('B', 'items'); lm(B, .0008)
ROOM = {}
for r in RM: ROOM[r] = join('R_'+r, r); lm(ROOM[r], .0012)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
# ── 웹 내보내기: 문짝(11~15)·중문(1)·천장 기구(2)는 따로 뗀다
def split(B, val, name):
    part_ = [d.value for d in B.data.attributes['part'].data]
    if val not in part_: return None
    bpy.ops.object.select_all(action='DESELECT'); B.select_set(True); vl.objects.active = B
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for q, v in zip(B.data.polygons, part_): q.select = v == val
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    o = [o for o in vl.objects.selected if o != B][0]; o.name = name
    for x in (o, B): vl.objects.active = x; bpy.ops.object.material_slot_remove_unused()
    return o
def export(obs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True); o.data.name = o.name
        if 'part' in o.data.attributes: o.data.attributes.remove(o.data.attributes['part'])
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_image_format='NONE', export_materials='EXPORT', export_animations=False, export_yup=True, export_apply=False)
    print('GLB', os.path.basename(path), os.path.getsize(path)//1024, 'KB', sum(sum(len(q.vertices)-2 for q in o.data.polygons) for o in obs), 'tris')
X = list(bpy.data.collections['X'].objects); main = [A, B, split(B, 2, 'ceilfix'), split(B, 1, 'door')] + [split(B, 10+k, f'd{k}') for k in (1, 2, 3, 4)] + X
for o in list(bpy.data.collections['G'].objects): o.name = 'door_glass' if o.name.startswith('glass_leaf') else o.name; main.append(o)
export([o for o in main if o], os.path.join(GD, 'room.glb'))
for r in RM:
    o = ROOM[r]; L = [o, split(o, 2, r+'_ceil')]
    for k in range(1, 6): q = split(o, 10+k, f'd{k}' if r == 'bed-a' and k == 5 else f'd{k}r'); L.append(q)
    export([x for x in L if x] + list(bpy.data.collections['G_'+r].objects if 'G_'+r in bpy.data.collections else ()), os.path.join(GD, r+'.glb'))
