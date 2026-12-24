"""판교원9단지 거실/주방/현관 — 사진 역산 치수로 공간을 만든다 (Blender 5.x)
좌표: X=0 거실창 → 주방(+), Y=0 TV벽 → 소파벽(+), Z=바닥 0 / 단위 m"""
import bpy, bmesh, json, math, os, random
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, '..', 'tex')
MATS = json.load(open(os.path.join(HERE, 'materials.json')))
H = 2.28
# ── 역산된 평면 치수 ──────────────────────────────────────────
Xcol, Ycol = .57, .36            # 창 옆 기둥
Xs, Xp, Yp = 3.742, 4.736, .217  # TV벽이 튀어나온 구간
Xj, Ycl = 5.627, .182            # 복도2 끝 / 흰 붙박이장 면
Xd, Yd1, Yd2 = 6.39, 1.568, .186 # 유리 중문
Xls, Ys = 4.864, 3.778           # 소파벽
Xg, Yg = 6.395, 4.371            # 회색 패널벽
Xt, Xbk, Xw2 = 9.655, 10.667, 11.05
Yc, Ytw, Zc = 2.339, 1.644, .896 # 싱크대 앞면 / 주방 타일벽 / 상판 높이
Yh1, Yh2 = 5.60, -1.16
Xo, Xo2, Xf = 6.90, 7.12, 8.35   # 현관 개구부 앞/뒤, 현관 안쪽 벽
Yf0, Yf1 = -.22, 1.29
random.seed(4)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
def srgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]; return [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c]
def make_mat(name):
    d = MATS[name]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    c = srgb(d['color']); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = d.get('rough', .5); b.inputs['Metallic'].default_value = d.get('metal', 0)
    if 'tex' in d:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, d['tex'] + '.webp'), check_existing=True)
        uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/d['size'][0], 1/d['size'][1], 1)
        nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*c, 1)
        nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    if 'tile' in d:  # 줄눈(뷰어에서는 셰이더가 같은 규칙으로 그린다)
        w, h, j, jc, bond = d['tile']; bk = nt.nodes.new('ShaderNodeTexBrick'); bk.offset = bond; bk.offset_frequency = 2; bk.squash = 1; bk.inputs['Scale'].default_value = 1; bk.inputs['Color1'].default_value = bk.inputs['Color2'].default_value = (1, 1, 1, 1); bk.inputs['Mortar'].default_value = (*srgb(jc), 1); bk.inputs['Mortar Size'].default_value = j/2; bk.inputs['Mortar Smooth'].default_value = 0; bk.inputs['Brick Width'].default_value = w; bk.inputs['Row Height'].default_value = h
        nt.links.new(uv.outputs[0], bk.inputs[0]); m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MULTIPLY'; m2.inputs[0].default_value = 1; nt.links.new(mx.outputs[2], m2.inputs[6]); nt.links.new(bk.outputs[0], m2.inputs[7]); nt.links.new(m2.outputs[2], b.inputs['Base Color'])
    if name in ('sheer', 'shade'):  # 속이 비치는 천
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (*c, 1); tp = nt.nodes.new('ShaderNodeBsdfTransparent'); a1 = nt.nodes.new('ShaderNodeMixShader'); a1.inputs[0].default_value = .5; a2 = nt.nodes.new('ShaderNodeMixShader'); a2.inputs[0].default_value = d.get('open', 0)
        nt.links.new(b.outputs[0], a1.inputs[1]); nt.links.new(tr.outputs[0], a1.inputs[2]); nt.links.new(a1.outputs[0], a2.inputs[1]); nt.links.new(tp.outputs[0], a2.inputs[2]); nt.links.new(a2.outputs[0], nt.nodes['Material Output'].inputs[0])
    if name in ('curtain', 'lampshade', 'blind', 'drape', 'drapeb'):
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (*c, 1); ms = nt.nodes.new('ShaderNodeMixShader'); ms.inputs[0].default_value = .5
        nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(tr.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], nt.nodes['Material Output'].inputs[0])
    return m
mats = {k: make_mat(k) for k in MATS}
for k in ('glass', 'glassdoor', 'vaseglass'):
    m = bpy.data.materials.new(k); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['Roughness'].default_value = 0; b.inputs['IOR'].default_value = 1.01; mats[k] = m
cols = {}
ROOM = None  # build_rooms.py 가 방을 지을 때 방 이름 → 그 방 전용 묶음으로 모은다
def link(ob, grp):
    if ROOM and grp != 'X': grp = ('G_' if grp == 'G' else 'R_') + ROOM
    if grp not in cols: cols[grp] = bpy.data.collections.new(grp); scene.collection.children.link(cols[grp])
    cols[grp].objects.link(ob)
def boxuv(me, off=(0, 0, 0), swap=False):
    uv = (me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')).data
    for p in me.polygons:
        n = p.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co; c = (c[0]-off[0], c[1]-off[1], c[2]-off[2])
            u, v = ((c[1], c[2]), (c[0], c[2]), (c[0], c[1]))[a]
            uv[li].uv = (v, u) if swap else (u, v)
def add(name, verts, faces, mat, grp='B', smooth=False, off=(0, 0, 0), swap=False, M=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.validate(); me.update()
    boxuv(me, off, swap)
    if M is not None: me.transform(M)
    me.materials.append(mats[mat]); 
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    ob = bpy.data.objects.new(name, me); link(ob, grp); return ob
def bm_ob(name, bm, mat, grp='B', smooth=False, off=(0, 0, 0), swap=False, M=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.update()
    boxuv(me, off, swap)
    if M is not None: me.transform(M)
    me.materials.append(mats[mat])
    if smooth:
        me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(40))
    ob = bpy.data.objects.new(name, me); link(ob, grp); return ob
def box(name, x0, x1, y0, y1, z0, z1, mat, grp='B', bev=0, seg=2, skip='', M=None, swap=False, off=None):
    """skip: 안 보이는 면 생략 (예: 'zy' 가 아니라 '-z+y' 형식)"""
    bm = bmesh.new(); v = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    F = {'-x': (0, 1, 3, 2), '+x': (4, 6, 7, 5), '-y': (0, 4, 5, 1), '+y': (2, 3, 7, 6), '-z': (0, 2, 6, 4), '+z': (1, 5, 7, 3)}
    sk = [skip[i:i+2] for i in range(0, len(skip), 2)]
    for k, f in F.items():
        if k not in sk: bm.faces.new([v[i] for i in f])
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2], offset=bev, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    if sk or not bev:
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.update(); boxuv(me, off or (x0, y0, z0), swap)
        if M is not None: me.transform(M)
        me.materials.append(mats[mat])
        if bev: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(35))
        ob = bpy.data.objects.new(name, me); link(ob, grp); return ob
    return bm_ob(name, bm, mat, grp, True, off or (x0, y0, z0), swap, M)
def wall(name, ax, at, a0, a1, side, mat='wall', z0=0, z1=H, holes=(), grp='A', off=(0, 0, 0)):
    """ax='x': x=at 평면(폭=y), ax='y': y=at 평면(폭=x). side=+1/-1 법선 방향. holes=(a0,a1,z0,z1)"""
    A = sorted({a0, a1, *[h[i] for h in holes for i in (0, 1)]}); Z = sorted({z0, z1, *[h[i] for h in holes for i in (2, 3)]})
    idx = {}; V = []; F = []
    def vi(a, z):
        if (a, z) not in idx: idx[a, z] = len(V); V.append((at, a, z) if ax == 'x' else (a, at, z))
        return idx[a, z]
    for i in range(len(A)-1):
        for j in range(len(Z)-1):
            ca, cz = (A[i]+A[i+1])/2, (Z[j]+Z[j+1])/2
            if any(h[0] < ca < h[1] and h[2] < cz < h[3] for h in holes): continue
            f = [vi(A[i], Z[j]), vi(A[i+1], Z[j]), vi(A[i+1], Z[j+1]), vi(A[i], Z[j+1])]
            if (ax == 'x') != (side > 0): f.reverse()
            F.append(f)
    return add(name, V, F, mat, grp, off=off)
def slab(name, rects, z, up, mat, grp='A', off=(0, 0, 0)):
    X = sorted({r[i] for r in rects for i in (0, 1)}); Y = sorted({r[i] for r in rects for i in (2, 3)}); idx = {}; V = []; F = []
    def vi(x, y):
        if (x, y) not in idx: idx[x, y] = len(V); V.append((x, y, z))
        return idx[x, y]
    for i in range(len(X)-1):
        for j in range(len(Y)-1):
            cx, cy = (X[i]+X[i+1])/2, (Y[j]+Y[j+1])/2
            if any(r[0] < cx < r[1] and r[2] < cy < r[3] for r in rects):
                f = [vi(X[i], Y[j]), vi(X[i+1], Y[j]), vi(X[i+1], Y[j+1]), vi(X[i], Y[j+1])]
                if not up: f.reverse()
                F.append(f)
    return add(name, V, F, mat, grp, off=off)
def tube(name, pts, r, mat, grp='B', n=8, cap=True, r1=None):
    pts = [Vector(p) for p in pts]; bm = bmesh.new(); rings = []; up = None
    for i, p in enumerate(pts):
        d = ((pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)])).normalized()
        if up is None: up = d.orthogonal().normalized()
        s = d.cross(up).normalized(); up = s.cross(d).normalized(); rr = r if r1 is None else r + (r1-r)*i/max(1, len(pts)-1)
        rings.append([bm.verts.new(p + (math.cos(a)*up + math.sin(a)*s)*rr) for a in [2*math.pi*k/n for k in range(n)]])
    for a, b in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k+1) % n], b[(k+1) % n], b[k]))
    if cap: bm.faces.new(rings[0]); bm.faces.new(rings[-1])
    return bm_ob(name, bm, mat, grp, True)
def lathe(name, prof, cx, cy, mat, grp='B', n=32, M=None):
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((cx, cy, z))] if r < 1e-5 else [bm.verts.new((cx + r*math.cos(2*math.pi*k/n), cy + r*math.sin(2*math.pi*k/n), z)) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: bm.faces.new((a[0], b[k], b[(k+1) % n]))
            elif len(b) == 1: bm.faces.new((a[k], b[0], a[(k+1) % n]))
            else: bm.faces.new((a[k], b[k], b[(k+1) % n], a[(k+1) % n]))
    return bm_ob(name, bm, mat, grp, True, M=M)
def cyl(name, cx, cy, z0, z1, r, mat, grp='B', n=32, bev=.0):
    p = [(0, z0), (r, z0), (r, z1), (0, z1)] if not bev else [(0, z0), (r, z0), (r, z1-bev), (r-bev*.3, z1-bev*.3), (r-bev, z1), (0, z1)]
    return lathe(name, p, cx, cy, mat, grp, n)
def prism(name, poly, axis, a0, a1, mat, grp='B', bev=0, seg=3, M=None, off=(0, 0, 0)):
    """단면 poly[(d,z)] 를 axis 방향으로 a0..a1 압출. axis='y' → (d,a,z), axis='x' → (a,d,z)"""
    bm = bmesh.new(); f = (lambda d, a, z: (d, a, z)) if axis == 'y' else (lambda d, a, z: (a, d, z))
    A = [bm.verts.new(f(d, a0, z)) for d, z in poly]; B = [bm.verts.new(f(d, a1, z)) for d, z in poly]; n = len(poly)
    ca, cb = bm.faces.new(A), bm.faces.new(B)
    for i in range(n): bm.faces.new((A[i], A[(i+1) % n], B[(i+1) % n], B[i]))
    if bev: bmesh.ops.bevel(bm, geom=list(set(ca.edges) | set(cb.edges)), offset=bev, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    return bm_ob(name, bm, mat, grp, True, off=off, M=M)
def outline(name, ax, at, a0, a1, z0, z1, w=.004, d=.0012, side=1, mat='line'):
    """벽면 얇은 이음선 사각형"""
    for (p, q, r, s) in ((a0, a1, z0, z0+w), (a0, a1, z1-w, z1), (a0, a0+w, z0, z1), (a1-w, a1, z0, z1)): strip(name, ax, at, p, q, r, s, side, d, mat)
def strip(name, ax, at, a0, a1, z0, z1, side=1, d=.0012, mat='line'):
    wall(name, ax, at + d*side, a0, a1, side, mat, z0, z1, grp='B')

# ══ 1. 골조 ═══════════════════════════════════════════════════
FO = (5.995, 3.83, 0)  # 타일 줄눈 원점 (사진 6장에서 측정)
main = [(0, Xw2, 0, Ys), (Xg, Xw2, Ys, Yg)]
hall1, hall2 = (Xls, Xg, Ys, Yh1), (Xp, Xj, Yh2, 0)
fl = [(0, Xcol, Ycol, Ys), (Xcol, Xs, 0, Ys), (Xs, Xd, Yp, Ys), (Xd, Xo2, Yf1, Ytw), (Xd, Xw2, Ytw, Yg), (Xg, Xbk, Ys, Yg), hall1, (Xp, Xj, Yh2, Ycl+.05), (Xp, Xd, Ycl, Yp+.01), (Xd, Xo2, Ycl, Yd1),
      (Xls-.112, Xls, 4.15, 5.13), (Xg, Xg+.112, 4.66, 5.49), (Xp-.112, Xp, -1.02, -.28), (4.84, 5.49, Yh2-.052, Yh2)]
slab('floor', fl, 0, True, 'floor', off=FO)
slab('floor_foyer', [(Xo2, Xf, Yf0, Yf1)], -.1, True, 'floor', off=(6.42, 3.9, 0)); wall('step', 'x', Xo2, Yf0, Yf1, 1, 'floor', -.1, 0)
slab('ceiling', fl + [(Xo, Xf, Yf0, Yf1)], H, False, 'ceiling')
wall('w_col_x', 'x', Xcol, 0, Ycol, 1); wall('w_col_y', 'y', Ycol, 0, Xcol, 1)
wall('w_tv', 'y', 0, Xcol, Xs, 1); wall('w_step', 'x', Xs, 0, Yp, -1); wall('w_prot', 'y', Yp, Xs, Xp, 1)
wall('w_sofa', 'y', Ys, 0, Xls, -1)
def doorway(name, ax, at, side, a0, a1, zt, hinge, dep=.11, hy=None, z0=0):
    """벽 안쪽으로 물러난 문짝 + 문선 + 손잡이. side=복도쪽 법선"""
    back = at - side*dep; o = 'y' if ax == 'x' else 'x'
    wall(name+'_leaf', ax, back, a0, a1, side, 'door', z0, zt, grp='B', off=(a0, a0, z0))
    lo, hi = sorted((at, back)); wall(name+'_j0', o, a0, lo, hi, 1, 'door', z0, zt); wall(name+'_j1', o, a1, lo, hi, -1, 'door', z0, zt)
    slab(name+'_jt', [(lo, hi, a0, a1) if ax == 'x' else (a0, a1, lo, hi)], zt, False, 'door')
    strip(name+'_gap', ax, back, a0, a1, z0, z0+.008, side, .002, 'dark')
    for e, s in ((a0, 1), (a1, -1)): strip(name+'_g', ax, back, min(e, e+s*.004), max(e, e+s*.004), z0, zt, side, .002, 'line')
    h = (a0+.07) if hinge > 0 else (a1-.07); s = 1 if hinge > 0 else -1; fx = lambda a, d, z: (back+side*d, a, z) if ax == 'x' else (a, back+side*d, z)
    p, q = fx(h-.03, 0, .94), fx(h+.03, .012, 1.0); box(name+'_hr', *[v for i in range(3) for v in sorted((p[i], q[i]))], 'handle', bev=.003)
    p, q = fx(h, .035, .96), fx(h+s*.12, .05, .98); box(name+'_hl', *[v for i in range(3) for v in sorted((p[i], q[i]))], 'handle', bev=.003)
    p, q = fx(h-.012, .012, .958), fx(h+.012, .04, .982); box(name+'_hs', *[v for i in range(3) for v in sorted((p[i], q[i]))], 'handle')
# 복도1 (소파벽 뒤)
wall('h1_l', 'x', Xls, Ys, Yh1, 1, holes=[(4.15, 5.13, 0, 2.13)]); doorway('d1', 'x', Xls, 1, 4.15, 5.13, 2.13, -1)
wall('h1_e', 'y', Yh1, Xls, Xg, -1); wall('h1_r', 'x', Xg, Yg, Yh1, -1, holes=[(4.66, 5.49, 0, 2.14)]); doorway('d2', 'x', Xg, -1, 4.66, 5.49, 2.14, -1)
# 복도2 (TV벽 뒤)
wall('h2_r', 'x', Xp, Yh2, Yp, 1, holes=[(-1.02, -.28, 0, 2.13)]); doorway('d3', 'x', Xp, 1, -1.02, -.28, 2.13, -1)
wall('h2_e', 'y', Yh2, Xp, Xj, 1, holes=[(4.84, 5.49, 0, 2.06)]); doorway('d4', 'y', Yh2, 1, 4.84, 5.49, 2.06, -1, dep=.05); wall('h2_l', 'x', Xj, Yh2, Ycl, -1)
outline('d4_case', 'y', Yh2, 4.80, 5.53, -.05, 2.10, .03, .006, 1, 'base')
# 회색 패널벽 (0.8m x 4 + 히든 도어 + 수납장)
wall('w_gray', 'y', Yg, Xg, 10.37, -1, 'gpanel')
for x in (7.196, 7.998, 8.796, 9.594, 9.98, 10.368): strip('gl', 'y', Yg, x-.0018, x+.0018, 0, H, -1)
outline('acc1', 'y', Yg, 7.52, 7.87, 1.42, 1.745, side=-1); outline('acc2', 'y', Yg, 8.0, 8.35, .32, .635, side=-1)
strip('gtop', 'y', Yg, 9.594, 10.37, H-.012, H, -1, .002, 'dark'); box('stor_h', 9.945, 9.962, Yg-.028, Yg, .99, 1.08, 'steel', bev=.003)
# 수납장 니치
Xn = 10.89
wall('n_face', 'y', Yg, 10.37, Xw2, -1, 'white', holes=[(10.385, Xn-.015, 1.17, 1.90)])
slab('n_b', [(10.385, Xn-.015, Yg, Yg+.42)], 1.17, True, 'white', 'B'); slab('n_t', [(10.385, Xn-.015, Yg, Yg+.42)], 1.90, False, 'white', 'B')
wall('n_l', 'x', 10.385, Yg, Yg+.42, 1, 'white', 1.17, 1.90, grp='B'); wall('n_r', 'x', Xn-.015, Yg, Yg+.42, -1, 'white', 1.17, 1.90, grp='B'); wall('n_k', 'y', Yg+.42, 10.385, Xn-.015, -1, 'white', 1.17, 1.90, grp='B')
box('n_sh', 10.385, Xn-.015, Yg+.004, Yg+.42, 1.56, 1.58, 'white'); strip('n_ln', 'y', Yg, 10.37, Xn, 1.908, 1.912, -1); strip('n_ln2', 'y', Yg, Xn, Xn+.003, 1.17, H, -1)
box('toaster', 10.44, 10.80, Yg+.05, Yg+.34, 1.60, 1.81, 'plastic', bev=.02, seg=3); box('toaster_w', 10.52, 10.71, Yg+.046, Yg+.06, 1.67, 1.76, 'blackglass', bev=.004)
lathe('rice', [(0, 1.18), (.13, 1.18), (.15, 1.22), (.15, 1.33), (.135, 1.38), (.06, 1.40), (0, 1.40)], 10.62, Yg+.2, 'plastic'); lathe('rice2', [(.152, 1.235), (.153, 1.32)], 10.62, Yg+.2, 'steel')
# 주방 창가 알코브
wall('k_win', 'x', Xw2, 2.78, Yg, -1, 'wall', holes=[(3.13, 4.30, 1.30, 2.25)]); wall('k_colx', 'x', Xbk, Ytw, 2.78, -1); wall('k_coly', 'y', 2.78, Xbk, Xw2, 1)
outline('k_acc', 'x', Xbk, 2.42, 2.68, .30, .62, side=-1)
wall('k_tile', 'y', Ytw, 6.93, Xbk, 1, 'gtile'); 
for x in (8.13, 9.33): strip('kj', 'y', Ytw, x-.001, x+.001, Zc, H, 1, .001)
strip('kjh', 'y', Ytw, 6.93, Xt, 1.489, 1.491, 1, .001)
# 유리창이 난 얇은 벽 (주방 ↔ 현관)
box('k_trim', 6.87, 6.93, Yf1+.26, Ytw+.004, 0, H, 'white', 'A', skip='-z+z'); box('k_post', Xd+.005, 6.45, Yd1, 1.657, 0, H, 'wall', 'A', skip='-z+z')
box('k_low', 6.45, 6.87, 1.555, Ytw, 0, Zc-.01, 'wall', 'A', skip='-z')
# 붙박이장 면 (복도2 끝 → 현관 안쪽까지)
wall('closet', 'y', Ycl, Xj+.085, Xo, 1, 'white', 0, H); wall('closet_j', 'y', Ycl, Xj, Xj+.085, 1, 'wall')
strip('cl_top', 'y', Ycl, Xj+.085, Xo, H-.012, H, 1, .002, 'dark'); strip('cl_bot', 'y', Ycl, Xj+.085, Xo, 0, .025, 1, .002, 'line')
for x in (Xj+.085, 6.055, Xd-.004, 6.88): strip('cl', 'y', Ycl, x-.002, x+.002, .025, H, 1)
box('cl_h', 6.045, 6.063, Ycl, Ycl+.025, .99, 1.08, 'plastic', bev=.003)
# 현관
wall('e_open', 'x', Xo, Ycl, 1.555, -1, 'cement', holes=[(.35, Yf1, 0, 2.115)]); wall('e_open2', 'x', Xo2, Yf0, Yf1, 1, 'cement', -.1, H, holes=[(.35, Yf1, -.1, 2.115)])
wall('e_j0', 'y', .35, Xo, Xo2, 1, 'cement', 0, 2.115); wall('e_j1', 'y', Yf1, Xo, Xf, -1, 'cement', -.1, H); slab('e_jt', [(Xo, Xo2, .35, Yf1)], 2.115, False, 'cement')
wall('e_nook', 'y', 1.555, Xd, 6.87, -1, 'wall', 0, H, holes=[(6.45, 6.87, Zc-.01, H)]); wall('e_nook2', 'y', 1.555, 6.87, Xo, -1, 'wall')
wall('e_back', 'x', Xf, Yf0, Yf1, -1, 'cement', -.1, H, holes=[(.17, .86, .58, 2.2)]); wall('e_side', 'y', Yf0, Xo2, Xf, 1, 'cement', -.1, H, holes=[(7.95, 8.30, -.1, 2.0)])
wall('e_door', 'y', Yf0-.05, 7.95, 8.30, 1, 'door', -.1, 2.0, grp='B'); box('e_doorh', 8.02, 8.07, Yf0-.05, Yf0+.0, .85, 1.17, 'blackmetal', bev=.006)
for e in (7.95, 8.30): wall('e_dj', 'x', e, Yf0-.05, Yf0, 1 if e < 8 else -1, 'frame', -.1, 2.0, grp='B')
# 걸레받이
for a in (('y', Ys, .02, Xls, -1), ('y', 0, Xcol, Xs, 1), ('y', Yp, Xs, Xp, 1), ('x', Xcol, 0, Ycol, 1), ('y', Ycol, .02, Xcol, 1), ('x', Xls, Ys, 4.15, 1), ('x', Xls, 5.13, Yh1, 1), ('y', Yh1, Xls, Xg, -1), ('x', Xg, Yg, 4.66, -1), ('x', Xp, -.28, Yp, 1), ('x', Xj, Yh2, Ycl, -1), ('x', Xbk, Yc, 2.78, -1)):
    ax, at, p, q, s = a; lo, hi = sorted((at, at+s*.009))
    box('bb', *((lo, hi, p, q) if ax == 'x' else (p, q, lo, hi)), 0, .045, 'base', skip='-z')

# ══ 2. 거실 창 ════════════════════════════════════════════════
wall('win_sill', 'x', 0, Ycol, Ys, 1, 'wall', 0, .155)
def fr(n, y0, y1, z0, z1, d0=-.10, d1=0, mat='frame'): box(n, d0, d1, y0, y1, z0, z1, mat, bev=.004, seg=1)
fr('fb', Ycol, Ys, .155, .215); fr('ft', Ycol, Ys, 2.262, H); fr('fl', Ycol, .435, .215, 2.262); fr('frr', 3.70, Ys, .215, 2.262)
for y0, y1, d in ((.435, 1.245, -.02), (2.87, 3.70, -.02), (1.20, 2.915, -.055)):
    g = .075; z0, z1 = (.175, 2.262) if d == -.02 else (.17, 2.262)
    fr('s', y0, y1, z0, z0+.078, d-.045, d); fr('s', y0, y1, z1-.02, z1, d-.045, d); fr('s', y0, y0+g, z0+.078, z1-.02, d-.045, d); fr('s', y1-g, y1, z0+.078, z1-.02, d-.045, d)
    for (a, b, c, e) in ((y0+g, y1-g, z0+.078, z0+.084), (y0+g, y0+g+.006, z0+.078, z1-.02), (y1-g-.006, y1-g, z0+.078, z1-.02), (y0+g, y1-g, z1-.028, z1-.02)): box('gk', d-.03, d-.018, a, b, c, e, 'dark')
    add('glass_win', [(d-.025, y0+g, z0+.07), (d-.025, y1-g, z0+.07), (d-.025, y1-g, z1-.02), (d-.025, y0+g, z1-.02)], [(0, 1, 2, 3)], 'glass', 'G')
for y in (.47, 3.665): box('wh', -.02, -.004, y-.012, y+.012, 1.10, 1.20, 'steel', bev=.003); box('wh2', -.004, .022, y-.009, y+.009, 1.0, 1.17, 'steel', bev=.004)
# 난간 (고딕 아치)
def railing(Rx, ya, yb, k0, posts, pt=.1165):
    box('r_top', Rx-.03, Rx+.03, ya, yb, 1.255, 1.29, 'rail', bev=.008); box('r_mid', Rx-.018, Rx+.018, ya, yb, 1.115, 1.142, 'rail', bev=.004); box('r_bot', Rx-.018, Rx+.018, ya, yb, .13, .16, 'rail')
    for y in posts: box('r_post', Rx-.022, Rx+.022, y-.022, y+.022, 0, 1.26, 'rail')
    for i in range(math.ceil((ya-k0+pt/2)/pt), math.floor((yb-k0-pt/2)/pt)+1):
        y = k0 + i*pt; tube('r_b', [(Rx, y, .15), (Rx, y, .985)], .0075, 'rail', n=6, cap=False)
        for s in (-1, 1): tube('r_a', [(Rx, y + s*pt*(1-math.cos(t)), .975 + .14*math.sin(t)) for t in [math.pi/2*j/5 for j in range(6)]], .0055, 'rail', n=5, cap=False)
railing(-.38, -.05, 4.15, 1.575, (.28, 1.49, 2.70, 3.91))
box('balc', -.5, -.1, -.05, 4.15, -.05, .1, 'frame')
# 시스템 에어컨 (천장형)
box('ac', .42, .76, 1.36, 2.80, H-.016, H, 'plastic', bev=.006); box('ac_s', .47, .70, 1.50, 2.66, H-.020, H-.012, 'frame', bev=.004); box('ac_d', .47, .50, 1.50, 2.66, H-.0215, H-.016, 'line')
# 커튼
def curtain(y0, y1, x=.10, amp=.026, per=.052):
    n = int((y1-y0)/per*8); V = []; F = []
    for i in range(n+1):
        t = i/n; y = y0 + (y1-y0)*t; ph = t*(y1-y0)/per*2*math.pi
        for z, a in ((.015, amp), (1.0, amp*.95), (2.262, amp*.75)): V.append((x + a*math.sin(ph + .15*math.sin(z)), y + a*.25*math.cos(ph*2), z))
    for i in range(n):
        for j in range(2): F.append((i*3+j, (i+1)*3+j, (i+1)*3+j+1, i*3+j+1))
    add('curtain', V, F, 'curtain', 'B', True)
curtain(.385, .72); curtain(3.30, 3.765)

# ══ 3. 벽 부착물 ═════════════════════════════════════════════
def outlet(ax, at, a, z, side):
    lo, hi = sorted((at, at+side*.009)); b = (lo, hi, a-.04, a+.04) if ax == 'x' else (a-.04, a+.04, lo, hi); box('ol', *b, z-.062, z+.062, 'plastic', bev=.003, skip=('-' if side > 0 else '+')+ax)
    for dz in (-.028, .028):
        d = at+side*.0098
        for da in (-.009, .009): strip('oh', ax, d, a+da-.003, a+da+.003, z+dz-.003, z+dz+.003, side, .0003, 'dark')
def switch(ax, at, a0, a1, z0, z1, side, split=()):
    lo, hi = sorted((at, at+side*.011)); b = (lo, hi, a0, a1) if ax == 'x' else (a0, a1, lo, hi); box('sw', *b, z0, z1, 'plastic', bev=.003, skip=('-' if side > 0 else '+')+ax)
    for s in split: strip('sl', ax, at+side*.011, *s, side, .0004)
box('wpad', 4.45, 4.79, Ys-.024, Ys, 1.345, 1.585, 'plastic', bev=.006, skip='+y'); box('wpad_s', 4.51, 4.735, Ys-.0252, Ys-.02, 1.405, 1.555, 'screen', bev=.001); box('wpad_b', 4.455, 4.785, Ys-.0255, Ys-.02, 1.35, 1.376, 'blackmetal', bev=.001)
box('thermo', 4.522, 4.602, Ys-.016, Ys, 1.07, 1.195, 'plastic', bev=.004, skip='+y'); box('thermo_s', 4.532, 4.592, Ys-.0168, Ys-.012, 1.135, 1.185, 'screen')
switch('y', Ys, 4.642, 4.768, 1.072, 1.198, -1, [(4.704, 4.706, 1.072, 1.198), (4.642, 4.768, 1.134, 1.136)])
outlet('y', Ys, 4.68, .375, -1); outlet('y', Ys, 2.01, .375, -1); outlet('y', 0, .70, .375, 1)
switch('y', Yg, 6.52, 6.605, 1.11, 1.232, -1, [(6.52, 6.605, 1.17, 1.172)]); outlet('y', Yg, 7.055, .38, -1); switch('y', Yg, 9.42, 9.505, 1.12, 1.242, -1)
box('kol', 7.39, 7.52, Ytw, Ytw+.009, 1.02, 1.10, 'plastic', bev=.003)
for a in (7.425, 7.485):
    for da in (-.009, .009): strip('oh', 'y', Ytw+.0098, a+da-.003, a+da+.003, 1.057, 1.063, 1, .0003, 'dark')
switch('x', Xj, -.62, -.55, 1.08, 1.2, -1)

# ══ 4. 주방 ═══════════════════════════════════════════════════
box('ct_top', Xd+.008, Xt, Ytw, Yc+.005, Zc-.012, Zc, 'counter', bev=.0015, seg=1)
box('ct_end', Xd+.010, Xd+.028, Ytw+.012, Yc+.002, 0, Zc-.012, 'white', skip='-z'); box('ct_core', Xd+.03, Xt, Ytw+.02, Yc-.045, .0, Zc-.012, 'white', skip='-z-y')
fx = [Xd+.032, 6.617, 7.045, 7.472, 8.03, 8.572, 9.10, Xt-.002]
for i, (a, b) in enumerate(zip(fx, fx[1:])):
    for z0, z1 in (((.098, .468), (.502, .842)) if i in (3, 6) else ((.098, .842),)): box('ct_f', a+.0015, b-.0015, Yc-.02, Yc, z0, z1, 'white', bev=.0012, seg=1)
box('ct_toe', Xd+.03, Xt, Yc-.06, Yc-.044, 0, .098, 'white', skip='-z'); box('ct_grip', 6.93, 7.30, Yc-.03, Yc-.018, .078, .094, 'blackmetal')
box('hob', 6.66, 7.47, 1.74, 2.225, Zc, Zc+.006, 'blackglass', bev=.002)
for i in range(15): box('hobg', 7.02+i*.0155, 7.029+i*.0155, 1.80, 2.16, Zc+.006, Zc+.018, 'blackmetal', skip='-z')
# 언더 싱크볼
sx0, sx1, sy0, sy1 = 8.12, 8.90, 1.83, 2.23
box('sink_r', sx0, sx1, sy0, sy1, Zc+.0004, Zc+.0012, 'sinkmetal', skip='-z'); box('sink_i', sx0+.02, sx1-.02, sy0+.02, sy1-.02, Zc+.0012, Zc+.0018, 'dark', skip='-z')
tube('fct', [(8.52, 1.755, Zc), (8.52, 1.755, 1.19), (8.52, 1.765, 1.215), (8.52, 1.80, 1.225), (8.52, 1.98, 1.228)], .014, 'steel', n=12); cyl('fct_b', 8.52, 1.755, Zc, Zc+.12, .022, 'steel'); tube('fct_l', [(8.52, 1.755, 1.0), (8.44, 1.76, 1.06)], .007, 'steel')
tube('pur', [(8.86, 1.755, Zc), (8.86, 1.755, 1.12), (8.86, 1.80, 1.135), (8.86, 1.87, 1.12)], .010, 'steel', n=10); cyl('pur_b', 8.86, 1.755, 1.10, 1.18, .024, 'steel')
cyl('bottle', 6.505, 1.72, Zc, Zc+.125, .022, 'amber', n=20, bev=.006); cyl('bottle_c', 6.505, 1.72, Zc+.125, Zc+.18, .015, 'blackmetal', n=16)
# 키큰장 + 냉장고 자리
box('tall', Xt, Xt+.02, Ytw, Yc+.004, 0, H-.004, 'white', skip='-z'); box('tall_u', Xt+.02, Xbk-.002, Ytw, Yc+.002, 1.90, H-.004, 'white'); strip('tall_g', 'x', Xt, Ytw, Yc+.004, H-.006, H, -1, .001, 'dark')
box('fridge', Xt+.06, Xbk-.05, Ytw+.02, Yc-.03, .03, 1.86, 'plastic', bev=.008); strip('fr_l', 'y', Yc-.03, 10.158, 10.162, .03, 1.86, 1); box('fr_h', 10.12, 10.14, Yc-.03, Yc+.0, .95, 1.35, 'blackmetal', bev=.004)
# 세탁기 2대
box('plinth', 10.458, Xw2, 2.782, Yg-.002, 0, .1, 'floor', skip='-z'); box('w_sh', 10.505, Xw2, 2.782, Yg-.002, 1.128, 1.15, 'counter', bev=.002)
wall('w_dark', 'x', 11.0, 2.79, Yg-.01, -1, 'dark', .1, 1.128, grp='B')
def washer(y0, body, ringc):
    y1 = y0+.69; x = 10.49; c = (y0+y1)/2; zc = .545; R = Matrix.Translation((x, c, zc)) @ Matrix.Rotation(-math.pi/2, 4, 'Y')
    box('ws', x, x+.5, y0, y1, .115, 1.095, body, bev=.012)
    lathe('ws_r', [(.27, 0), (.272, .012), (.262, .026), (.235, .03)], 0, 0, ringc, M=R, n=48); lathe('ws_g', [(.236, .03), (.20, .034), (.12, .022), (0, .012)], 0, 0, 'blackglass', M=R, n=48)
    box('ws_p', x-.003, x+.01, y0+.035, y0+.27, 1.0, 1.05, 'blackglass', bev=.001); box('ws_d', x-.002, x+.01, y1-.21, y1-.03, .975, 1.07, body, bev=.002); box('ws_d2', x-.004, x+.01, y1-.19, y1-.05, .99, 1.005, 'line')
    lathe('ws_k', [(0, .02), (.028, .02), (.03, 0)], 0, 0, 'steel' if body == 'washd' else 'plastic', M=Matrix.Translation((x, c+.05, 1.025)) @ Matrix.Rotation(-math.pi/2, 4, 'Y'))
washer(3.645, 'washw', 'blackmetal'); washer(2.915, 'washd', 'blackmetal')
# 주방 창
def kfr(y0, y1, z0, z1, d0=0, d1=.09): box('kf', Xw2+d0, Xw2+d1, y0, y1, z0, z1, 'frame', bev=.003, seg=1)
kfr(3.13, 4.30, 1.30, 1.345); kfr(3.13, 4.30, 2.225, 2.25); kfr(3.13, 3.17, 1.345, 2.225); kfr(4.26, 4.30, 1.345, 2.225)
for y0, y1, d in ((3.17, 3.74, .02), (3.69, 4.26, .045)):
    kfr(y0, y1, 1.345, 1.40, d, d+.03); kfr(y0, y1, 2.195, 2.225, d, d+.03); kfr(y0, y0+.055, 1.40, 2.195, d, d+.03); kfr(y1-.055, y1, 1.40, 2.195, d, d+.03)
    add('glass_k', [(Xw2+d+.015, y0+.05, 1.39), (Xw2+d+.015, y0+.05, 2.2), (Xw2+d+.015, y1-.05, 2.2), (Xw2+d+.015, y1-.05, 1.39)], [(0, 1, 2, 3)], 'glass', 'G')
for y in (3.2, 4.23): box('kh', Xw2-.012, Xw2+.02, y-.009, y+.009, 1.70, 1.83, 'steel', bev=.004)

# ══ 5. 유리 중문 ══════════════════════════════════════════════
dx0, dx1 = Xd-.028, Xd+.012; Zt = 2.268
def mf(n, y0, y1, z0, z1, a=dx0, b=dx1, grp='B'): box(n, a, b, y0, y1, z0, z1, 'midframe', grp, bev=.002, seg=1, swap=(z1-z0) > (y1-y0))
mf('m_t', Yd2, Yd1, 2.238, Zt); mf('m_l', Yd2, Yd2+.022, 0, 2.238); mf('m_r', Yd1-.022, Yd1, 0, 2.238); mf('m_b', Yd2+.022, Yd1-.022, 0, .008)
def leaf(y0, y1, n):
    a, b = dx0+.006, dx1-.006; w = .03
    mf(n, y0, y1, 2.205, 2.235, a, b); mf(n, y0, y1, .012, .05, a, b); mf(n, y0, y0+w, .05, 2.205, a, b); mf(n, y1-w, y1, .05, 2.205, a, b)
    x = (a+b)/2; add('glass_'+n, [(x, y0+w, .05), (x, y1-w, .05), (x, y1-w, 2.205), (x, y0+w, 2.205)], [(0, 1, 2, 3)], 'glassdoor', 'G')
leaf(Yd2+.024, 1.138, 'leaf'); leaf(1.142, Yd1-.024, 'fix')
mf('m_h', 1.075, 1.142, .925, 1.09, dx0-.022, dx0+.006); mf('m_h2', 1.075, 1.142, .925, 1.09, dx1-.006, dx1+.02)
for y in (Yd2+.012, Yd1-.012):
    for z in (.03, 2.25): cyl('m_c', dx0+.002, y, z-.022, z+.018, .014, 'steel', n=14)
add('glass_kitchen', [(6.45, 1.60, Zc), (6.87, 1.60, Zc), (6.87, 1.60, H), (6.45, 1.60, H)], [(0, 1, 2, 3)], 'glass', 'G')
# 펜던트
lathe('pend', [(0, 1.955), (.022, 1.955), (.024, 1.95), (.024, 1.53), (.020, 1.528)], 6.63, 1.40, 'plastic', n=20); tube('pend_w', [(6.63, 1.40, 1.955), (6.63, 1.40, H)], .0015, 'dark', n=5); cyl('pend_c', 6.63, 1.40, H-.018, H, .05, 'plastic')
lathe('led_p', [(0, 1.5285), (.020, 1.5285)], 6.63, 1.40, 'led', n=16)
# 현관: 벤치, 거울, 창
bp = [(7.12, Yf0), (7.12, .19)] + [(7.12+t*.55, .19) for t in (.3, .6, .85)] + [(7.62+.36*math.sin(a), -.17+.36*math.cos(a)) for a in [math.pi/2*k/10 for k in range(1, 11)]] + [(7.98, Yf0)]
bm = bmesh.new(); A = [bm.verts.new((x, y, -.1)) for x, y in bp]; B = [bm.verts.new((x, y, .30)) for x, y in bp]; bm.faces.new(B); 
for i in range(len(bp)): bm.faces.new((A[i], A[(i+1) % len(bp)], B[(i+1) % len(bp)], B[i]))
bm_ob('bench', bm, 'oak', smooth=True)
MR = Matrix.Translation((7.60, Yf0+.012, 1.28)) @ Matrix.Rotation(-.16, 4, 'Y'); n = 56
sup = [(math.copysign(abs(math.cos(t))**.88, math.cos(t))*.42, math.copysign(abs(math.sin(t))**.92, math.sin(t))*.80) for t in [2*math.pi*k/n for k in range(n)]]
add('mirror', [(0, .012, 0)] + [(x, .012, z) for x, z in sup], [(0, (i+1) % n+1, i+1) for i in range(n)], 'mirror', 'B', M=MR); add('mirror_e', [(x, .012, z) for x, z in sup] + [(x*1.012, -.012, z*1.006) for x, z in sup], [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], 'dark', 'B', M=MR)
for a in ((.17, .86, .58, .62), (.17, .86, 2.17, 2.2), (.17, .20, .62, 2.17), (.83, .86, .62, 2.17)): box('ef', Xf-.012, Xf+.08, *a, 'frame', bev=.003, seg=1)
for i in range(32): z = .655+i*.048; add('bl', [(Xf+.02, .20, z-.012), (Xf+.02, .83, z-.012), (Xf+.055, .83, z+.018), (Xf+.055, .20, z+.018)], [(0, 1, 2, 3)], 'blind')
# 나뭇가지 화병
vx, vy = 6.62, 1.40
lathe('vase', [(.055, .012), (.058, .02), (.058, .42)], vx, vy, 'vaseglass', 'G', n=28)
for i, (dx, dy, z, r) in enumerate(((0, .012, .055, .042), (.012, -.01, .125, .045), (-.012, .006, .195, .042), (.008, .01, .27, .046), (-.004, -.006, .335, .036))):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts: v.co *= 1 + random.uniform(-.08, .08); v.co.z *= .82; v.co += Vector((vx+dx, vy+dy, z))
    bm_ob('stone', bm, 'stone', smooth=True)
def leafq(p, d, s, mat):
    d = Vector(d).normalized(); u = d.cross(Vector((0, 0, 1))); u = (u if u.length > .1 else Vector((1, 0, 0))).normalized(); nrm = u.cross(d); prof = ((0, .02), (.3, .16), (.62, .26), (.88, .17), (1, 0)); V = []; F = []
    for t, w in prof:
        c = Vector(p) + d*s*t - Vector((0, 0, 1))*s*.18*t*t; V += [c - u*s*w + nrm*s*.05*w*4, c, c + u*s*w + nrm*s*.05*w*4]
    for i in range(4):
        a = i*3; F += [(a, a+1, a+4, a+3), (a+1, a+2, a+5, a+4)]
    add('lf', V, F, mat, 'B', True)
def branch(pts, r0, r1, tips):
    P = [Vector((vx+a, vy+b, c)) for a, b, c in pts]; Q = []
    for i in range(len(P)-1):
        for k in range(3): Q.append(P[i].lerp(P[i+1], k/3) + Vector([random.uniform(-.006, .006) for _ in range(3)]))
    Q.append(P[-1]); tube('br', Q, r0, 'bark', n=6, r1=r1)
    for t in tips:
        p = Q[min(len(Q)-1, int(t*(len(Q)-1)))]; m0 = random.choice(('leaf', 'leaf2'))
        for k in range(random.randint(4, 5)):
            a = random.uniform(0, 6.28); leafq(p, (math.cos(a), math.sin(a), random.uniform(.15, .8)), random.uniform(.055, .08), m0)
branch([(0, 0, .30), (.01, -.02, .48), (.03, .0, .62), (0, .05, .72), (-.03, .07, .95), (-.02, .03, 1.12)], .013, .006, ())
branch([(-.02, .03, 1.12), (-.05, .06, 1.25), (-.10, .08, 1.36), (-.13, .10, 1.45)], .005, .002, (.6, 1)); branch([(-.03, .07, .95), (.05, .02, 1.10), (.04, -.04, 1.26), (.08, -.10, 1.38)], .005, .002, (.55, .8, 1))
branch([(-.02, .03, 1.12), (.06, .06, 1.24), (.13, .02, 1.33), (.17, -.04, 1.30)], .004, .002, (.7, 1)); branch([(0, .05, .72), (-.08, -.02, .86), (-.10, -.12, 1.02), (-.08, -.20, 1.18), (-.06, -.22, 1.27)], .005, .002, (.45, .65, 1))
branch([(.03, .0, .62), (-.04, -.10, .60), (-.08, -.20, .53), (-.09, -.26, .55)], .004, .002, (.75, 1)); branch([(-.08, -.02, .86), (.0, -.10, .92), (.05, -.17, .93)], .003, .002, (1,)); branch([(-.03, .07, .95), (-.12, .11, 1.10), (-.16, .09, 1.25)], .004, .002, (.5, 1))

# ══ 6. 거실 가구 ══════════════════════════════════════════════
rx0, rx1, ry0, ry1 = 3.05, 4.55, 1.07, 3.02
box('rug_b', rx0, rx1, ry0, ry1, .0005, .011, 'fabric', skip='-z+z')
me = add('rug', [(rx0, ry0, .011), (rx1, ry0, .011), (rx1, ry1, .011), (rx0, ry1, .011)], [(0, 1, 2, 3)], 'rug').data
for l, uv in zip(me.loops, ((0, 1.5), (0, 0), (1.95, 0), (1.95, 1.5))): me.uv_layers['UVMap'].data[l.index].uv = uv
def bolster(axis, back, sgn, a0, a1, r=.175, top=.70):
    """뒤가 곧은 롤 등받이. back=뒷면 좌표, sgn=앞 방향"""
    zc = top - r; P = [(0, .045), (0, zc)] + [(r - r*math.cos(t), zc + r*math.sin(t)) for t in [math.pi*k/14 for k in range(1, 15)]]
    P += [(r + r*math.cos(t), zc - r*math.sin(t)) for t in [math.pi*.42*k/6 for k in range(1, 7)]] + [(r*1.12, .36), (r*1.12, .045)]
    prism('bol', [(back + sgn*d, z) for d, z in P], axis, a0, a1, 'fabric', bev=.018, seg=3)
def seat(x0, x1, y0, y1, z1=.365): box('seat', x0, x1, y0, y1, .045, z1, 'fabric', bev=.028, seg=4); [cyl('ft', x, y, 0, .05, .018, 'dark', n=10) for x in (x0+.08, x1-.08) for y in (y0+.08, y1-.08)]
seat(2.36, 3.06, 2.05, 2.858); bolster('y', 2.19, 1, 2.05, 2.858)
seat(2.36, 3.10, 2.862, 3.60); bolster('y', 2.19, 1, 2.862, 3.745); bolster('x', 3.745, -1, 2.52, 3.10)
seat(3.70, 4.50, 2.93, 3.62); bolster('x', 3.755, -1, 3.70, 4.50)
def pillow(loc, w, h, d, rot, mat):
    n = 14; V = []; F = []
    for s in (1, -1):
        for i in range(n+1):
            for j in range(n+1):
                a, b = -1+2*i/n, -1+2*j/n; k = (1-abs(a)**3.2)*(1-abs(b)**3.2); pin = 1 - .07*(1-abs(a)**2)*(abs(b)**2); pin2 = 1 - .07*(1-abs(b)**2)*(abs(a)**2); V.append((a*w/2*pin2, s*d/2*max(0, k)**.55, b*h/2*pin))
    o = (n+1)**2
    for i in range(n):
        for j in range(n): q = (i*(n+1)+j, (i+1)*(n+1)+j, (i+1)*(n+1)+j+1, i*(n+1)+j+1); F += [q[::-1], tuple(x+o for x in q)]
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]; [bm.faces.new([vs[i] for i in f]) for f in F]; bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    M = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X'); bm_ob('pil', bm, mat, smooth=True, M=M)
pillow((2.74, 3.14, .555), .46, .44, .17, (-.42, .12, .95), 'dots'); pillow((2.80, 3.36, .575), .48, .46, .17, (-.36, -.08, .25), 'fabric'); pillow((4.10, 3.33, .475), .52, .28, .15, (-.5, 0, .02), 'fabric')
# 협탁 (월넛 서랍)
box('chest', 3.17, 3.64, 3.40, 3.765, .06, .53, 'walnut', bev=.006)
for i in range(4): z = .075+i*.114; box('ch_d', 3.185, 3.625, 3.388, 3.402, z, z+.104, 'walnut', bev=.003); box('ch_h', 3.185, 3.625, 3.380, 3.39, z+.092, z+.104, 'walnut')
for x in (3.21, 3.60): 
    for y in (3.44, 3.73): cyl('ch_l', x, y, 0, .062, .016, 'walnut', n=10)
# 이동형 TV
cyl('tv_b', 3.20, .175, .012, .04, .165, 'plastic', n=48, bev=.01); cyl('tv_p', 3.20, .12, .03, 1.0, .020, 'plastic', n=20); box('tv_t', 3.05, 3.35, .12, .30, .655, .672, 'plastic', bev=.006)
TM = Matrix.Translation((3.17, .19, 1.065)) @ Matrix.Rotation(-.06, 4, 'Z')
box('tv', -.482, .482, -.025, .012, -.285, .285, 'plastic', bev=.006, M=TM); me = add('tv_s', [(-.470, .0132, -.265), (.470, .0132, -.265), (.470, .0132, .273), (-.470, .0132, .273)], [(1, 0, 3, 2)], 'tv', M=TM).data
for l in me.loops: v = l.vertex_index; me.uv_layers['UVMap'].data[l.index].uv = ((1, 0), (0, 0), (0, 1), (1, 1))[v]
# 책상 + 의자 + 연필꽂이
tx0, tx1, ty0, ty1 = 1.36, 2.14, .055, .68
box('dk_t', tx0, tx1, ty0, ty1, .70, .725, 'beech', bev=.003); box('dk_w', tx0+.03, tx1-.03, ty0+.03, ty1-.03, .725, .7265, 'plastic')
for x in (tx0, tx1-.065):
    for y in (ty0, ty1-.065): box('dk_l', x, x+.065, y, y+.065, 0, .70, 'beech', bev=.004, swap=True)
box('dk_a', tx0+.06, tx1-.06, ty0+.01, ty0+.03, .635, .70, 'beech'); box('dk_a', tx0+.06, tx1-.06, ty1-.03, ty1-.01, .635, .70, 'beech'); box('dk_a', tx0+.01, tx0+.03, ty0+.06, ty1-.06, .635, .70, 'beech'); box('dk_a', tx1-.03, tx1-.01, ty0+.06, ty1-.06, .635, .70, 'beech')
box('cup', 1.80, 1.865, .13, .195, .7265, .82, 'orange', bev=.002)
for i in range(9): a = random.uniform(-.16, .16); b = random.uniform(-.16, .16); tube('pen', [(1.832+a*.1, .162+b*.1, .75), (1.832+a*.4, .162+b*.4, random.uniform(.85, .885))], .0035, random.choice(('bk0', 'bk1', 'bk3', 'bk4', 'dark', 'bk5')), n=6)
prism('ch_s', [(1.17, .425), (1.17, .44), (1.30, .43), (1.46, .432), (1.58, .445), (1.60, .438), (1.59, .428), (1.46, .416), (1.30, .414)], 'y', .16, .62, 'chair', bev=.004)
V = []; F = []; N = 16
for s in (0, .012):
    for i in range(N+1):
        a = math.pi*i/N; y = .39 - .215*math.cos(a); zt = .60 + .215*math.sin(a)**.8; bend = .035*(abs(math.cos(a))**2)
        for z in (.545 + .02*abs(math.cos(a)), zt): V.append((1.155 - (z-.44)*.16 + bend + s, y, z))
o = (N+1)*2
for i in range(N): a = i*2; F += [(a, a+2, a+3, a+1), (a+o, a+1+o, a+3+o, a+2+o), (a+1, a+3, a+3+o, a+1+o), (a, a+o, a+2+o, a+2)]
add('ch_b', V, F, 'chair', smooth=True)
for y in (.20, .56): tube('ch_l', [(1.19, y, 0), (1.18, y, .43), (1.145, y, .62)], .016, 'chair', n=10); tube('ch_l', [(1.55, y, 0), (1.55, y, .43)], .016, 'chair', n=10)
# 플로어 램프
lx, ly = .69, .28; cyl('lp_b', lx, ly, 0, .022, .13, 'plastic', n=40, bev=.006); cyl('lp_p', lx, ly, .02, 1.27, .009, 'plastic', n=12); lathe('lp_s', [(.185, 1.265), (.182, 1.30), (.165, 1.36), (.13, 1.41), (.08, 1.44), (0, 1.452)], lx, ly, 'lampshade', n=40); cyl('lp_k', lx, ly, 1.19, 1.25, .018, 'steel', n=14)
# 회전 책장
bx0, bx1, by0, by1 = .50, 1.06, 3.08, 3.64
for z in (.10, .41, .72, 1.03, 1.35): box('bs_s', bx0+.01, bx1-.01, by0+.01, by1-.01, z, z+.016, 'beech')
box('bs_base', .60, .96, 3.18, 3.54, 0, .06, 'plastic', bev=.01)
for a in ((bx0, bx0+.012, by0+.0, by0+.28), (bx1-.012, bx1, by1-.29, by1-.05), (bx0+.29, bx0+.52, by0, by0+.012), (bx0+.02, bx0+.27, by1-.012, by1), (bx1-.03, bx1-.015, by0+.02, by0+.03)): box('bs_p', *a, .09, 1.37, 'plastic', bev=.002)
box('bs_c', bx0+.27, bx0+.285, by0+.02, by1-.02, .1, 1.35, 'beech'); box('bs_c', bx0+.02, bx1-.02, by0+.275, by0+.29, .1, 1.35, 'beech')
def books(ax, at, a0, a1, z, side, dep=.17):
    a = a0
    while a < a1-.012:
        w = random.uniform(.010, .026); h = random.uniform(.20, .275); w = min(w, a1-a); d = dep - random.uniform(0, .03); lo, hi = sorted((at, at-side*d)); m = 'bk%d' % random.choice((0, 0, 1, 1, 2, 2, 3, 4, 4, 5)); s = at - side*random.uniform(0, .02); lo, hi = sorted((s, s-side*d))
        box('bk', *((lo, hi, a, a+w-.001) if ax == 'x' else (a, a+w-.001, lo, hi)), z, z+h, m, skip='-z'); a += w
for z in (.116, .426, .736, 1.046): books('x', bx1-.03, by0+.03, by0+.27, z, 1); books('y', by0+.03, bx0+.03, bx0+.27, z, -1); books('x', bx1-.03, by0+.30, by0+.33, z, 1)
# 식탁 (체리목, 살대 다리)
kx0, kx1, ky0, ky1 = 6.80, 8.30, 2.965, 3.67
box('kt_t', kx0, kx1, ky0, ky1, .70, .74, 'cherry', bev=.003); 
for x in (kx0+.03, kx1-.09):
    for y in (ky0+.02, ky0+.115, ky1-.175, ky1-.08): box('kt_l', x, x+.06, y, y+.06, 0, .66, 'cherry', bev=.003, swap=True)
    box('kt_b', x, x+.06, ky0+.02, ky1-.02, .64, .70, 'cherry', bev=.003); box('kt_b2', x+.005, x+.055, ky0+.03, ky1-.03, .03, .075, 'cherry', bev=.003)
box('kt_a', kx0+.08, kx1-.08, ky0+.05, ky0+.075, .64, .70, 'cherry'); box('kt_a', kx0+.08, kx1-.08, ky1-.075, ky1-.05, .64, .70, 'cherry')

# ══ 7. 조명기구 ═══════════════════════════════════════════════
DL = {'tv': [(4.07+i*.138, .46) for i in (-1, 0, 1)] + [(1.24+i*.135, .49) for i in (-1, 0, 1)], 'sofa': [(4.06+i*.14, 3.31) for i in (-1, 0, 1)] + [(1.20+i*.135, 3.31) for i in (-1, 0, 1)],
      'gray': [(6.71+i*.14, 4.10) for i in (-1, 0, 1)], 'kitchen': [(6.94, 2.11), (7.09, 2.11)] + [(8.53+i*.14, 2.10) for i in (-1, 0, 1)], 'hall1': [(5.65, 5.22), (5.65, 5.37)], 'hall2': [(5.18, -.45), (5.18, -.60)], 'foyer': [(7.75, .10), (7.45, .75)]}
for g, L in DL.items():
    for x, y in L: lathe('dl', [(.040, H-.001), (.040, H-.004), (.033, H-.004)], x, y, 'plastic', n=20); lathe('led', [(.0335, H-.0032), (0, H-.0032)], x, y, 'led', n=20)
for x, y in ((4.75, 1.905), (7.73, 3.06)): lathe('smoke', [(.052, H), (.052, H-.018), (.040, H-.034), (.018, H-.044), (0, H-.044)], x, y, 'plastic', n=28)
for x, y in ((5.16, .42), (8.23, 3.07), (5.63, 3.93), (3.06, .46), (3.2, 3.36), (6.92, 1.93)): cyl('spr', x, y, H-.004, H, .030, 'plastic', n=20); cyl('spr2', x, y, H-.02, H-.004, .008, 'dark', n=8)
scene['DL'] = json.dumps(DL)
# 배경 (베이크 제외)
def arc_bg(name, cx, cy, R, a0, a1, z0, z1, mat, ulen):
    m = bpy.data.materials.new(mat) if mat not in bpy.data.materials else bpy.data.materials[mat]; mats[mat] = m; n = 24; V = []; F = []
    for i in range(n+1): a = a0+(a1-a0)*i/n; V += [(cx+R*math.cos(a), cy+R*math.sin(a), z0), (cx+R*math.cos(a), cy+R*math.sin(a), z1)]
    for i in range(n): F.append((i*2, i*2+1, i*2+3, i*2+2))
    me = add(name, V, F, mat, 'X', True).data
    for l in me.loops: me.uv_layers['UVMap'].data[l.index].uv = ((l.vertex_index//2)/n*ulen, l.vertex_index % 2)
arc_bg('bg_forest', 4.0, 2.05, 10.5, math.pi*1.5, math.pi*.5, -1.55, 4.75, 'bg_forest', 1.0)
arc_bg('bg_kitchen', 9.5, 3.7, 4.2, -.6, .6, .3, 4.1, 'bg_kitchen', 1.0)
add('bg_foyer', [(Xf+.09, .15, .55), (Xf+.09, .15, 2.25), (Xf+.09, .9, 2.25), (Xf+.09, .9, .55)], [(0, 1, 2, 3)], 'white', 'X').data.materials[0] = bpy.data.materials.new('bg_foyer')
exec(compile(open(os.path.join(HERE, 'build_rooms.py')).read(), 'build_rooms.py', 'exec'))
# ── 면 방향 정리: 뒤집힌 면은 베이크가 0 으로 나와 새까맣게 보인다
for ob in [o for k, c in cols.items() if k == 'B' or k.startswith('R_') for o in c.objects]:
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); n = ob.name.split('.')[0]; flip = False
    if n == 'ch_b':
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); flip = True
    bm.normal_update()
    if all(e.is_manifold for e in bm.edges): inv = bm.calc_volume(signed=True) < 0
    else: inv = n in ('led', 'led_p') and sum(f.normal.z for f in bm.faces) > 0
    if inv: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if inv or flip: bm.to_mesh(me); me.update()
    bm.free()
bpy.ops.wm.save_as_mainfile(filepath=os.environ.get('OUT', '/tmp/scene.blend'))
print('OBJ', {k: len(c.objects) for k, c in cols.items()}, 'TRIS', sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
