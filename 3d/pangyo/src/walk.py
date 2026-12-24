"""걸어 다닐 수 있는 칸을 장면에서 자동으로 뽑는다: blender -b scene.blend -P walk.py -- walk.json
칸 값: 0=못 감, 1=거실·주방·복도·현관, 2~6=방(ROOMS 순서). 바닥이 있고 .12~1.6m 높이에 물건이 없는 칸만 남긴 뒤 몸 반경만큼 물린다."""
import bpy, sys, json, re, math
import numpy as np
OUT = sys.argv[sys.argv.index('--')+1]; R = json.loads(bpy.context.scene['ROOMS'])
X0, Y0, ST, W, H = -.8, -5.0, .06, 206, 226
FL = {'floor', 'bfloor', 'gtile', 'rug', 'krug', 'bear', 'thresh', 'btile', 'groutl', 'line', 'cement', 'stone'}
def raster(g, P):
    lo = np.floor((P.min(0)-(X0, Y0))/ST).astype(int); hi = np.ceil((P.max(0)-(X0, Y0))/ST).astype(int); lo = np.maximum(lo, 0); hi = np.minimum(hi, (W, H))
    if (hi <= lo).any(): return
    xs, ys = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); c = np.stack([X0+(xs+.5)*ST, Y0+(ys+.5)*ST], -1); ok = np.ones(xs.shape, bool); a = np.cross(P[1]-P[0], P[2]-P[0])
    if abs(a) > 1e-9:
        for i in range(3): p, q = P[i], P[(i+1) % 3]; ok &= (np.cross(q-p, c-p)*np.sign(a)) >= -1e-9
        g[ys[ok], xs[ok]] = True
    for i in range(3):  # 얇은 벽은 변을 따라 찍는다
        p, q = P[i], P[(i+1) % 3]; n = int(np.hypot(*(q-p))/ST*2)+2; t = np.linspace(0, 1, n)[:, None]; k = np.floor((p+(q-p)*t-(X0, Y0))/ST).astype(int); m = ((k >= 0) & (k < (W, H))).all(1); g[k[m, 1], k[m, 0]] = True
def shrink(o, r):
    n = int(math.ceil(r/ST)); d = o.copy()
    for i in range(-n, n+1):
        for j in range(-n, n+1):
            if (i*i+j*j)*ST*ST <= r*r: d |= np.roll(np.roll(o, i, 0), j, 1)
    return d
lab = np.zeros((H, W), np.uint8); blk = np.zeros((H, W), bool); info = {}; leaf = {}
for z, cs in enumerate([('A', 'B', 'G')]+[('R_'+r,) for r in R], 1):
    fl = np.zeros((H, W), bool)
    for c in cs:
        for o in bpy.data.collections[c].objects:
            if o.type != 'MESH': continue
            me = o.data; V = np.array([o.matrix_world @ v.co for v in me.vertices]); me.calc_loop_triangles(); T = np.array([t.vertices for t in me.loop_triangles]); mats = [m.name for m in me.materials]
            if re.match(r'd[1-5]r?_(leaf|gap|g|hr|hl|hs)$', o.name): leaf.setdefault(o.name[:2], []).append([V.min(0).round(3).tolist(), V.max(0).round(3).tolist()]) if o.name.endswith('leaf') else None; continue
            if len(T) == 0: continue
            mi = [t.material_index for t in me.loop_triangles]
            for t, m in zip(T, mi):
                P = V[t]; lo, hi = P[:, 2].min(), P[:, 2].max()
                if hi < .12 and mats[m] in FL and abs(np.cross(P[1]-P[0], P[2]-P[0])[2]) > 1e-7: raster(fl, P[:, :2]); info.setdefault(z, []).append(P[:, :2])
                elif hi > .12 and lo < 1.6 and mats[m] not in ('leaf', 'leaf2') and not o.name.startswith(('glass_leaf', 'pend')): raster(blk, P[:, :2])
    lab[fl & (lab == 0)] = z
free = lab*np.where(lab >= 5, ~shrink(blk, .13), ~shrink(blk, .20))  # 욕실은 좁아서 몸을 덜 물린다
q = [(int((2.4-Y0)/ST), int((5.6-X0)/ST))]; seen = np.zeros_like(blk); seen[q[0]] = True  # 거실과 이어지지 않은 섬은 버린다
while q:
    y, x = q.pop()
    for j, i in ((y+1, x), (y-1, x), (y, x+1), (y, x-1)):
        if 0 <= j < H and 0 <= i < W and free[j, i] and not seen[j, i]: seen[j, i] = True; q.append((j, i))
free = free*seen
np.save(OUT.replace('.json', '.npy'), np.stack([lab, blk, free]))
json.dump({'leaf': leaf, 'box': {k: [np.concatenate(v).min(0).round(3).tolist(), np.concatenate(v).max(0).round(3).tolist()] for k, v in info.items()}}, open(OUT.replace('.json', '_info.json'), 'w'))
s = ''; f = free.ravel(); i = 0  # 줄 길이 부호화: 값(한 자리)+개수(36진) 를 쉼표로
out = []
while i < len(f):
    j = i
    while j < len(f) and f[j] == f[i]: j += 1
    out.append(f'{f[i]}{np.base_repr(j-i, 36).lower()}'); i = j
json.dump({'x': X0, 'y': Y0, 's': ST, 'w': W, 'h': H, 'g': ','.join(out)}, open(OUT, 'w')); print('WALK', [int((free == k).sum()) for k in range(1, 7)], len(','.join(out)), 'chars')
