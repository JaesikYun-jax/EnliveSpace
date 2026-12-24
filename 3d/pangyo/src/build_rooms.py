"""침실 3곳 + 욕실 2곳. build_scene.py 가 마지막에 exec 로 불러 도우미 함수와 좌표계를 그대로 쓴다.
치수는 전부 사진 21장을 역산한 값이고, 문(d1~d4)이 거실 쪽 치수와 만나는 자리로 방 위치를 정했다."""
import numpy as np
def begin(n): globals()['ROOM'] = n
def scaled_floor(name, rects, z, off, pitch, nominal, swap=False, mat='bfloor'):
    """타일 간격 실측값(pitch)을 공칭 크기(nominal)에 맞춰 UV 를 늘린다. swap: 긴 변이 y 방향"""
    me = slab(name, rects, z, True, mat).data; uv = me.uv_layers['UVMap'].data
    for l in me.loops:
        c = me.vertices[l.vertex_index].co; a, b = c[0]-off[0], c[1]-off[1]; a, b = (b, a) if swap else (a, b); uv[l.index].uv = (a/pitch[0]*nominal[0], b/pitch[1]*nominal[1])
def room_door(name, ax, back, face, a0, a1, zt, hinge, wallmat='wall', jamb='door', t=.038):
    """방 안쪽에서 본 문. back=복도쪽 문면 좌표, face=방 벽면 좌표. hinge: +1 이면 a0 쪽이 경첩"""
    s = 1 if face > back else -1; fr = back + s*t; bx = lambda n, d0, d1, p, q, z0, z1, m, **k: box(n, *((*sorted((d0, d1)), p, q) if ax == 'x' else (p, q, *sorted((d0, d1)))), z0, z1, m, **k)
    sk = ('-' if s > 0 else '+') + ax; P = name + 'r_'
    ob = bx(P+'leaf', back, fr, a0+.003, a1-.003, .008, zt-.003, 'door', skip=sk, off=(a0, a0, 0) if True else None)
    o = 'y' if ax == 'x' else 'x'; lo, hi = sorted((fr, face))
    if hi - lo > .004:
        wall(name+'j0', o, a0, lo, hi, 1, jamb, 0, zt); wall(name+'j1', o, a1, lo, hi, -1, jamb, 0, zt); slab(name+'jt', [(lo, hi, a0, a1) if ax == 'x' else (a0, a1, lo, hi)], zt, False, jamb)
    lo, hi = sorted((back, fr)) # 문 두께만큼의 문턱: 닫힌 채 구우면 새까매지는 자리라 밝기를 따로 준다
    wall(name+'k0', o, a0, lo, hi, 1, 'thresh', 0, zt); wall(name+'k1', o, a1, lo, hi, -1, 'thresh', 0, zt); slab(name+'kt', [(lo, hi, a0, a1) if ax == 'x' else (a0, a1, lo, hi)], zt, False, 'thresh'); slab(name+'kb', [(lo, hi, a0, a1) if ax == 'x' else (a0, a1, lo, hi)], .0005, True, 'thresh')
    h = (a1-.07) if hinge > 0 else (a0+.07); d = -1 if hinge > 0 else 1; b = fr
    bx(P+'hr', b, b+s*.012, h-.03, h+.03, .94, 1.0, 'handle', bev=.003); bx(P+'hl', b+s*.035, b+s*.05, min(h, h+d*.12), max(h, h+d*.12), .96, .98, 'handle', bev=.003); bx(P+'hs', b+s*.012, b+s*.04, h-.012, h+.012, .958, .982, 'handle')
def casing(ax, at, a0, a1, zt, side, w=.018, d=.008):
    for (p, q, z0, z1) in ((a0-w, a0, 0, zt+w), (a1, a1+w, 0, zt+w), (a0, a1, zt, zt+w)): lo, hi = sorted((at, at+side*d)); box('cs', *((lo, hi, p, q) if ax == 'x' else (p, q, lo, hi)), z0, z1, 'base', skip=('-' if side > 0 else '+')+ax)
def base(runs, h=.045, d=.009, mat='base'):
    for ax, at, p, q, s in runs: lo, hi = sorted((at, at+s*d)); box('bb', *((lo, hi, p, q) if ax == 'x' else (p, q, lo, hi)), 0, h, mat, skip='-z')
def crown(runs, z=H):
    for ax, at, p, q, s in runs: lo, hi = sorted((at, at+s*.007)); box('cw', *((lo, hi, p, q) if ax == 'x' else (p, q, lo, hi)), z-.016, z, 'base', skip='+z')
def dlight(x, y, z=H, r=.0335): lathe('dl', [(r+.0065, z-.001), (r+.0065, z-.004), (r, z-.004)], x, y, 'plastic', n=20); lathe('led', [(r, z-.0032), (0, z-.0032)], x, y, 'led', n=20)
def smoke(x, y, z=H): lathe('smoke', [(.052, z), (.052, z-.018), (.040, z-.034), (.018, z-.044), (0, z-.044)], x, y, 'plastic', n=28)
def spr(x, y): cyl('spr', x, y, H-.004, H, .030, 'plastic', n=20); cyl('spr2', x, y, H-.02, H-.004, .008, 'dark', n=8)
def aircon(x0, x1, y0, y1, s=1):
    box('ac', x0, x1, y0, y1, H-.022, H, 'plastic', bev=.008); a, b = (x0+.05, x1-.06) if s > 0 else (x0+.06, x1-.05); box('ac_s', a, b, y0+.14, y1-.14, H-.027, H-.018, 'frame', bev=.004); c = a if s > 0 else b-.03; box('ac_d', c, c+.03, y0+.14, y1-.14, H-.0285, H-.02, 'line')
def outline_z(x0, x1, y0, y1, z, w=.003):
    for r in ((x0, x1, y0, y0+w), (x0, x1, y1-w, y1), (x0, x0+w, y0, y1), (x1-w, x1, y0, y1)): slab('cl_o', [r], z, False, 'line')
def ceiling_light(x0, x1, y0, y1, z=2.212):
    box('cl_f', x0, x1, y0, y1, z, H, 'frame', bev=.004, seg=1, skip='+z'); slab('cl_p', [(x0+.034, x1-.034, y0+.034, y1-.034)], z-.0008, False, 'panel'); outline_z(x0+.034, x1-.034, y0+.034, y1-.034, z-.0012)
def drape(x, y0, y1, mat='drape', amp=.032, per=.085, z0=.02, z1=H+.06, lean=.0):
    n = max(8, int((y1-y0)/per*10)); V = []; F = []; r = random.Random(int(y0*1000)+7); ph0 = r.uniform(0, 6); nz = 5
    for i in range(n+1):
        t = i/n; y = y0+(y1-y0)*t; ph = ph0+(y1-y0)/per*2*math.pi*(t+.018*math.sin(9*t+ph0))
        for k in range(nz):
            zz = z0+(z1-z0)*k/(nz-1); a = amp*(1-.35*k/(nz-1))*(1+.25*math.sin(3.1*t*7+k)); V.append((x+a*math.sin(ph+.12*math.sin(zz*3)), y+a*.35*math.cos(ph*2), zz))
    for i in range(n):
        for k in range(nz-1): F.append((i*nz+k, (i+1)*nz+k, (i+1)*nz+k+1, i*nz+k+1))
    return add('curtain', V, F, mat, 'B', True)
def sliding(x, y0, y1, z0, z1, panes, s=1, dep=.10, handles=()):
    """미서기창. x=방쪽 틀 면, s=+1 이면 방이 +x 쪽. panes=(y0,y1,깊이) 유리문짝"""
    f = lambda n, a, b, c, d, d0=0, d1=dep: box(n, *sorted((x-s*d0, x-s*d1)), a, b, c, d, 'frame', bev=.004, seg=1)
    f('wf', y0, y1, z0, z0+.05); f('wf', y0, y1, z1-.03, z1); f('wf', y0, y0+.055, z0+.05, z1-.03); f('wf', y1-.055, y1, z0+.05, z1-.03)
    for a, b, d in panes:
        g = .068; za, zb = z0+.03, z1-.02; f('ws_', a, b, za, za+.075, d, d+.045); f('ws_', a, b, zb-.05, zb, d, d+.045); f('ws_', a, a+g, za+.075, zb-.05, d, d+.045); f('ws_', b-g, b, za+.075, zb-.05, d, d+.045); xm = x-s*(d+.025)
        for (p, q, r0, r1) in ((a+g, b-g, za+.075, za+.081), (a+g, a+g+.006, za+.075, zb-.05), (b-g-.006, b-g, za+.075, zb-.05), (a+g, b-g, zb-.056, zb-.05)): box('gk', *sorted((x-s*(d+.018), x-s*(d+.03))), p, q, r0, r1, 'dark')
        add('glass_win', [(xm, a+g, za+.07), (xm, b-g, za+.07), (xm, b-g, zb-.05), (xm, a+g, zb-.05)], [(0, 1, 2, 3)], 'glass', 'G')
    for y, z in handles: box('wh', *sorted((x, x+s*.014)), y-.012, y+.012, z, z+.11, 'steel', bev=.003); box('wh2', *sorted((x+s*.014, x+s*.036)), y-.009, y+.009, z-.10, z+.07, 'steel', bev=.004)
def cloth(name, x0, x1, y0, y1, z, mat, cols_, n=(64, 64), grow=.10, frames=46, seed=1, tilt=0, thick=.016, wr=.010, ws=5., rc=0, bend=.35):
    """이불: 매트리스 위로 천을 떨어뜨려 실제로 주름을 만든다"""
    r = np.random.default_rng(seed); nx, ny = n; V = []; F = []
    lf = [r.normal(0, 1, 6) for _ in range(3)]
    for i in range(nx+1):
        for j in range(ny+1):
            u, v = i/nx, j/ny; V.append((x0+(x1-x0)*u, y0+(y1-y0)*v, z+.05+tilt*u+.018*math.sin(7*u+lf[0][0]+3*v)+.018*math.sin(9*v+lf[1][1]-4*u)+.003*r.normal()))
    if rc:  # 둥근 모서리
        for q_, (x, y, zz) in enumerate(V):
            dx = max(x0+rc-x, x-x1+rc, 0); dy = max(y0+rc-y, y-y1+rc, 0)
            if dx > 0 and dy > 0: k = max(dx, dy)/math.hypot(dx, dy); V[q_] = (x+(1-k)*dx*(1 if x < (x0+x1)/2 else -1), y+(1-k)*dy*(1 if y < (y0+y1)/2 else -1), zz)
    for i in range(nx):
        for j in range(ny): a = i*(ny+1)+j; F.append((a, a+ny+1, a+ny+2, a+1))
    ob = add(name, V, F, mat, 'B', True); me = ob.data
    for l in me.loops: q = V[l.vertex_index]; me.uv_layers['UVMap'].data[l.index].uv = (q[0]-x0, q[1]-y0)
    C = []
    for b in cols_:
        c = box('_col', *b, 'plastic', bev=.03, seg=2); m = c.modifiers.new('c', 'COLLISION'); c.collision.thickness_outer = .012; c.collision.cloth_friction = 18; C.append(c)
    m = ob.modifiers.new('cl', 'CLOTH'); s = m.settings; s.quality = 7; s.mass = .35; s.tension_stiffness = 12; s.compression_stiffness = 12; s.shear_stiffness = 4; s.bending_stiffness = bend; s.air_damping = 2; s.shrink_min = -grow; m.collision_settings.use_self_collision = False; m.collision_settings.distance_min = .012; m.point_cache.frame_end = frames
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames
    for f in range(1, frames+1): sc.frame_set(f)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); co = np.array([v.co[:] for v in ev.data.vertices]); ob.modifiers.clear()
    G = co.reshape(nx+1, ny+1, 3)
    for _ in range(2): G[1:-1, 1:-1] = G[1:-1, 1:-1]*.6 + .1*(G[:-2, 1:-1]+G[2:, 1:-1]+G[1:-1, :-2]+G[1:-1, 2:])
    from mathutils import noise as NZ
    for i in range(1, nx):
        for j in range(1, ny):
            p = Vector((G[i, j, 0], G[i, j, 1], seed)); q = p*ws + Vector((NZ.noise(p*2.1), NZ.noise(p*2.1+Vector((7, 3, 1))), 0))*2.2; q.x *= 1.0; q.y *= .55; e = min(i, nx-i, j, ny-j)/6
            a = (1-abs(NZ.noise(q)))**5 + .55*(1-abs(NZ.noise(q*2.1+Vector((3, 9, 4)))))**6; dx, dy = G[i+1, j]-G[i-1, j], G[i, j+1]-G[i, j-1]; nn = np.cross(dx, dy); nn = nn/(np.linalg.norm(nn)+1e-9); G[i, j] += nn*(a-.45)*wr*min(1, e)
    me.vertices.foreach_set('co', G.reshape(-1)); me.update(); sc.frame_set(1)
    for c in C: bpy.data.objects.remove(c, do_unlink=True)
    # 가장자리를 안쪽으로 접어 두께가 보이게
    bm = bmesh.new(); bm.from_mesh(me); be = [e for e in bm.edges if e.is_boundary]; ex = bmesh.ops.extrude_edge_only(bm, edges=be); cen = Vector(((x0+x1)/2, (y0+y1)/2, 0))
    for v in [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]: d = cen - v.co; d.z = 0; v.co += d.normalized()*thick*1.6 - Vector((0, 0, thick*.4))
    bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); print('CLOTH', name, 'z', G[..., 2].min().round(3), G[..., 2].max().round(3)); return ob
def slotted(name, axis, at, th, a0, a1, z0, z1, slots, mat='birch', cut=None, r=.035):
    """세로 구멍이 뚫린 합판. slots=(시작, 간격, 개수, 폭, z0, z1), cut=아래 아치 (a0,a1,높이)"""
    n = 6; P = [(a0, z0)] if not cut else [(a0, z0), (cut[0], z0), (cut[0]+.03, z0+cut[2]), (cut[1]-.03, z0+cut[2]), (cut[1], z0)]
    P += [(a1, z0), (a1, z1-r)] + [(a1-r+r*math.cos(t), z1-r+r*math.sin(t)) for t in [math.pi/2*k/n for k in range(1, n+1)]] + [(a0+r-r*math.sin(t), z1-r+r*math.cos(t)) for t in [math.pi/2*k/n for k in range(0, n+1)]]
    H_ = []
    if slots:
        s0, pt_, cnt, w, za, zb = slots
        for i in range(cnt): c = s0+i*pt_; q = w/2; H_.append([(c+q*math.cos(t), (zb-q if t < math.pi else za+q)+q*math.sin(t)) for t in [2*math.pi*k/16+math.pi/16 for k in range(16)]])
    f = (lambda a, d, z: (at+d, a, z)) if axis == 'y' else (lambda a, d, z: (a, at+d, z))
    from mathutils.geometry import tessellate_polygon
    flat = [p for lp in [P]+H_ for p in lp]; tri = tessellate_polygon([[Vector((a, z, 0)) for a, z in lp] for lp in [P]+H_]); V = [f(a, 0, z) for a, z in flat] + [f(a, th, z) for a, z in flat]; m = len(flat); F = [tuple(t) for t in tri] + [tuple(i+m for i in t[::-1]) for t in tri]; k = 0
    for lp in [P]+H_:
        for i in range(len(lp)): F.append((k+i, k+(i+1) % len(lp), k+(i+1) % len(lp)+m, k+i+m))
        k += len(lp)
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for q in F:
        try: bm.faces.new([vs[i] for i in q])
        except ValueError: pass
    bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts, edges=bm.edges); return bm_ob(name, bm, mat, 'B', True)

# ══ 욕실 공용 기구 ════════════════════════════════════════════
def dshape(w, d, n=20, sq=3.2, back=.25):
    """뒤는 곧고 앞은 둥근 평면 (y 앞쪽 +)"""
    P = []; yb = d*back
    for k in range(n+1): t = math.pi*k/n; c, s = math.cos(t), math.sin(t); P.append((w/2*math.copysign(abs(c)**(2/sq), c), yb + (d-yb)*abs(s)**(2/2.3)))
    return P + [(-w/2, 0), (w/2, 0)]
def loft(name, rings, mat, M, cap0=False, cap1=False, sharp=40):
    bm = bmesh.new(); R_ = [[bm.verts.new(p) for p in r] for r in rings]; n = len(R_[0])
    for a, b in zip(R_, R_[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k+1) % n], b[(k+1) % n], b[k]))
    if cap0: bm.faces.new(R_[0])
    if cap1: bm.faces.new(R_[-1])
    return bm_ob(name, bm, mat, 'B', True, M=M)
def ring(w, d, z, y0=0, **k): return [(x, y+y0, z) for x, y in dshape(w, d, **k)]
def basin(M, w=.52, d=.42, top=.80, bot=.40):
    R_ = [ring(w*.60, d*.64, bot, .0), ring(w*.66, d*.70, bot+.006, .0), ring(w*.78, d*.82, bot+(top-bot)*.35), ring(w*.92, d*.95, bot+(top-bot)*.72), ring(w*.99, d*.995, top-.035), ring(w, d, top-.012), ring(w*.99, d*.995, top-.003), ring(w*.975, d*.985, top)]
    loft('basin', R_, 'porcelain', M, cap0=True); inn = lambda s, z, dy=0: ring((w-.05)*s, (d-.115)*s, z, .088+(d-.115)*(1-s)*.42+dy)
    loft('basin_i', [ring(w*.975, d*.985, top), inn(1, top-.001), inn(.985, top-.012), inn(.93, top-.05), inn(.78, top-.095), inn(.45, top-.118), inn(.12, top-.124)], 'porcelain', M, cap1=True)
    lathe('bs_d', [(.024, top-.121), (.024, top-.117), (.017, top-.114), (0, top-.113)], 0, .088+(d-.115)*.45, 'nickel', n=24, M=M)
    lathe('bs_o', [(0, .004), (.0135, .004), (.0135, 0)], 0, 0, 'nickel', n=20, M=M @ Matrix.Translation((0, .093, top-.045)) @ Matrix.Rotation(-math.pi/2, 4, 'X')); lathe('bs_o2', [(0, .0045), (.009, .0045)], 0, 0, 'dark', n=16, M=M @ Matrix.Translation((0, .093, top-.045)) @ Matrix.Rotation(-math.pi/2, 4, 'X'))
def tap(M, z=.80):
    box('tp_b', -.028, .028, .012, .066, z, z+.006, 'nickel', bev=.003, M=M); box('tp_c', -.021, .021, .018, .060, z+.006, z+.125, 'nickel', bev=.004, M=M)
    prism('tp_s', [(.05, z+.062), (.05, z+.100), (.145, z+.083), (.150, z+.070), (.146, z+.062), (.10, z+.066)], 'x', -.021, .021, 'nickel', bev=.003, M=M); prism('tp_h', [(.016, z+.128), (.016, z+.142), (.112, z+.160), (.114, z+.153), (.062, z+.130)], 'x', -.019, .019, 'nickel', bev=.003, M=M)
def toilet(M, w=.375, hs=1):
    dep = .66; lid = lambda s, z, dy=0: [(x*s, y*s+.17+(1-s)*.2+dy, z) for x, y in dshape(w, dep-.17, sq=2.6, back=.35)]
    loft('wc_b', [ring(w*.78, .55, 0, .045, sq=2.5), ring(w*.795, .56, .015, .04, sq=2.5), ring(w*.85, .585, .20, .03, sq=2.5), ring(w*.93, .62, .345, .01, sq=2.5), ring(w*.955, .635, .385, .005, sq=2.6), ring(w*.95, .63, .398, .005, sq=2.6)], 'porcelain', M, cap1=True)
    loft('wc_s', [lid(.97, .400), lid(.99, .404), lid(.99, .418), lid(.975, .421)], 'porcelain', M, cap0=True, cap1=True); loft('wc_l', [lid(.985, .423), lid(1.0, .427), lid(1.0, .440), lid(.985, .449), lid(.93, .452)], 'porcelain', M, cap0=True, cap1=True)
    box('wc_t', -w/2+.006, w/2-.006, .0, .178, .30, .672, 'porcelain', bev=.022, seg=4, M=M); box('wc_c', -w/2-.002, w/2+.002, -.004, .188, .674, .708, 'porcelain', bev=.012, seg=3, M=M); box('wc_h', -w/2-.03, -w/2+.01, .10, .125, .60, .612, 'nickel', bev=.003, M=M)
def drainp(x, y, s=.145, z=-.02):
    box('dr', x-s/2, x+s/2, y-s/2, y+s/2, z+.0005, z+.003, 'nickel', skip='-z')
    for i in range(9): a = x-s/2+.014+i*(s-.028)/8; box('dr_', a-.0035, a+.0035, y-s/2+.012, y+s/2-.012, z+.003, z+.0038, 'dark', skip='-z')
def shower(M, bar=(1.18, 1.80), zv=.93, dish=True):
    """벽면=y0, 앞쪽 +y. x=0 이 샤워바"""
    z0, z1 = bar; tube('sh_b', [(0, .052, z0), (0, .052, z1)], .0115, 'nickel', n=14)
    for z in (z0+.03, z1-.03): box('sh_m', -.014, .014, 0, .055, z-.016, z+.016, 'nickel', bev=.004, M=M) if False else None
    box('sh_m', -.013, .013, 0, .056, z0+.02, z0+.052, 'nickel', bev=.004); box('sh_m', -.013, .013, 0, .056, z1-.06, z1-.028, 'nickel', bev=.004)
    zc = z0+(z1-z0)*.50; box('sh_c', -.022, .022, .030, .095, zc-.022, zc+.022, 'nickel', bev=.007); tube('sh_g', [(.0, .10, zc), (.03, .125, zc+.075), (.055, .145, zc+.135)], .0105, 'chromew', n=12)
    HM = Matrix.Translation((.085, .165, zc+.185)) @ Matrix.Rotation(.50, 4, 'Y') @ Matrix.Rotation(1.0, 4, 'X'); box('sh_h', -.055, .055, -.055, .055, -.011, .011, 'chromew', bev=.010, seg=3, M=HM); box('sh_h2', -.046, .046, -.046, .046, -.013, -.0105, 'plastic', bev=.001, M=HM)
    if dish: box('sh_d', -.055, .055, .035, .150, z0+.13, z0+.142, 'nickel', bev=.005); box('sh_dc', -.016, .016, .028, .075, z0+.115, z0+.158, 'nickel', bev=.005)
    box('sv_b', -.085, .085, .045, .082, zv-.018, zv+.018, 'nickel', bev=.007, seg=3)
    for x in (-.075, .075): R1 = Matrix.Translation((x, 0, zv)) @ Matrix.Rotation(-math.pi/2, 4, 'X'); lathe('sv_f', [(.030, 0), (.030, .008), (.017, .012), (.015, .05)], 0, 0, 'nickel', n=22, M=R1)
    box('sv_s', -.018, .018, .075, .185, zv-.036, zv-.012, 'nickel', bev=.003); box('sv_h', -.017, .017, .060, .165, zv+.028, zv+.040, 'nickel', bev=.003); box('sv_n', -.016, .016, .048, .080, zv+.012, zv+.032, 'nickel', bev=.004)
    hose = [(0, .100, zv-.04), (.004, .105, zv-.14), (.01, .11, zv-.28), (.035, .115, zv-.36), (.066, .115, zv-.34), (.074, .11, zv-.22), (.066, .10, zv-.02), (.055, .09, zv+.22), (.045, .09, zv+.42), (.02, .10, zc-.05), (0, .10, zc-.015)]
    Q = []
    for i in range(len(hose)-1):
        p0, p1, p2, p3 = [Vector(hose[min(max(i+k, 0), len(hose)-1)]) for k in (-1, 0, 1, 2)]
        for t in [k/5 for k in range(5)]: Q.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    tube('sh_t', Q+[Vector(hose[-1])], .0068, 'nickel', n=8)
def placed(fn, M, *a, **k):
    """fn 이 만드는 물체를 전부 M 으로 옮긴다"""
    old = set(bpy.data.objects.keys()); fn(M, *a, **k)
    for n in set(bpy.data.objects.keys())-old: bpy.data.objects[n].data.transform(M)
def bottles(x, y, z, a=0):
    for dx, dy, r, h, neck in ((0, 0, .036, .135, .010), (.066*math.cos(a), .066*math.sin(a), .024, .085, .009)):
        lathe('bt', [(0, z), (r*.94, z), (r, z+.006), (r, z+h*.80), (r*.86, z+h*.90), (neck*1.3, z+h), (neck, z+h+.012)], x+dx, y+dy, 'amberd', n=24); lathe('bt_l', [(r+.0006, z+h*.18), (r+.0006, z+h*.70)], x+dx, y+dy, 'label', n=24); lathe('bt_t', [(r+.001, z+h*.44), (r+.001, z+h*.56)], x+dx, y+dy, 'blackmetal', n=24)
        if h > .1: cyl('bt_c', x+dx, y+dy, z+h+.008, z+h+.032, .0135, 'blackmetal', n=16); cyl('bt_c', x+dx, y+dy, z+h+.032, z+h+.050, .005, 'blackmetal', n=10); box('bt_c', x+dx-.007, x+dx+.030, y+dy-.007, y+dy+.007, z+h+.050, z+h+.058, 'blackmetal', bev=.002)
        else: cyl('bt_c', x+dx, y+dy, z+h+.008, z+h+.030, .012, 'blackmetal', n=16)
def cshelf(x, y, sx, sy, z0=.893, z1=.932, legs=(.25, .30)):
    a, b = legs; P = [(x, y), (x+sx*a, y), (x, y+sy*b)]; bm = bmesh.new(); A = [bm.verts.new((*p, z0)) for p in P]; B = [bm.verts.new((*p, z1)) for p in P]; bm.faces.new(A); bm.faces.new(B)
    for i in range(3): bm.faces.new((A[i], A[(i+1) % 3], B[(i+1) % 3], B[i]))
    bm_ob('csh', bm, 'btile')
TP = .55  # 욕실 벽타일 실측 간격
def tuv(ob, u0, v0, tp=None):
    """욕실 타일: 줄눈 위치를 사진에 맞춘다(실측 .55 → 공칭 .6)"""
    me = ob.data; uv = me.uv_layers['UVMap'].data
    for p in me.polygons:
        n = p.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co; q = ((c[1]-u0[1], c[2]-v0), (c[0]-u0[0], c[2]-v0), (c[0]-u0[0], c[1]-u0[1]))[a]; uv[li].uv = (q[0]/(tp or TP)*.6, q[1]/TP*.6)
    return ob
def bathwall(name, ax, at, a0, a1, side, z0, z1, uo, vo, holes=(), tp=None): return tuv(wall(name, ax, at, a0, a1, side, 'btile', z0, z1, holes=holes), uo, vo, tp)

# ══ 안방 (침실-A) ═════════════════════════════════════════════
begin('bed-a')
aX, aH, aX6, aE, aYb, aYh, aYz, aYf = .257, 1.493, 4.215, 4.70, 4.105, 4.625, 6.606, 7.402; aB = 8.03
scaled_floor('fl', [(.10, aX, 4.32, aYz), (aX, aH, aYb, aYz), (aH, aE, aYb, aYf), (aX6, aE, aYf, aB), (aE, 4.714, 4.15, 5.13), (aE, 4.90, 6.741, 7.368)], 0, (1.58, 4.48), (.785, .396), (.8, .4))
slab('ce', [(aX, aH, aYb, aYz), (aH, aE, aYb, aYf)], H, False, 'ceiling')
# 커튼 박스: 창 쪽 천장이 10cm 올라가고 그 안에 간접등
slab('cr_t', [(.02, aX, 4.32, aYz)], H+.10, False, 'ceiling'); wall('cr_f', 'x', aX, 4.32, aYz, -1, 'wall', H, H+.10); box('glow_a', aX-.022, aX-.006, 4.34, aYz-.02, H+.012, H+.026, 'glowstrip')
wall('w1', 'y', aYb, aX, aE, 1); wall('w2', 'x', aX, aYb, 4.32, 1); wall('w3', 'y', 4.32, .02, aX, 1, z1=H+.10); wall('w4', 'y', aYz, .02, aH, -1, z1=H+.10, holes=[(.60, 1.02, 0, 2.0)]); wall('w5', 'x', aH, aYz, aYf, 1)
wall('w6', 'x', aE, aYb, aYf, -1, holes=[(4.15, 5.13, 0, 2.13), (6.741, 7.368, 0, 2.10)]); wall('w7', 'x', .10, 4.32, aYz, 1, z0=0, z1=.17)
room_door('d1', 'x', Xls-.11, aE, 4.15, 5.13, 2.13, 1); casing('x', aE, 4.15, 5.13, 2.13, -1); casing('x', aE, 6.741, 7.368, 2.10, -1)
for a, s in ((6.741, 1), (7.368, -1)): wall('d5j', 'y', a, aE, 4.90, s, 'door', 0, 2.10)
slab('d5t', [(aE, 4.90, 6.741, 7.368)], 2.10, False, 'door')
wall('ut', 'y', aYz+.02, .60, 1.02, -1, 'door', 0, 2.0, off=(.60, 0, 0)); casing('y', aYz, .60, 1.02, 2.0, -1, .03)
sliding(.10, 4.32, aYz, .17, H+.09, [(4.385, 5.50, .02), (5.43, 6.545, .055)], handles=[(4.41, 1.02), (6.52, 1.02)])
base([('y', aYb, aX, aE-.02, 1), ('x', aX, aYb, 4.32, 1), ('y', aYz, .10, .57, -1), ('y', aYz, 1.05, aH, -1), ('x', aH, aYz, aYf, 1), ('x', aE, 5.15, 6.72, -1)]); crown([('y', aYb, aX, aE, 1), ('x', aE, aYb, aYf, -1), ('x', aH, aYz, aYf, 1)])
# 붙박이장: 문 7짝 + 스타일러 자리 + 위칸
S_ = [aH, 1.954, 2.401, 2.85, 3.297, 3.75, aX6]; box('cz', aH, aX6, aYf-.0, aYf+.5, .0, H, 'dark', skip='-z+z+y+x-x', off=(0, 0, 0))
for a, b in zip(S_, S_[1:]): box('cd', a+.0016, b-.0016, aYf-.020, aYf-.001, .035, H-.014, 'closet', bev=.0012, seg=1)
box('cd', aX6+.018, aE-.004, aYf-.020, aYf-.001, 1.846, H-.014, 'closet', bev=.0012, seg=1); box('cd_s', aX6, aX6+.016, aYf-.02, aB, 0, H-.014, 'closet', skip='-z')
box('cd_b', aH, aX6, aYf-.004, aYf-.002, 0, .034, 'line', skip='-z')
for x, s in ((1.954, -1), (2.85, -1), (3.75, 1)): box('cd_h', x+s*.014-.006, x+s*.014+.006, aYf-.044, aYf-.020, .985, 1.085, 'nickel', bev=.003)
wall('al_b', 'y', aB, aX6, aE, -1); wall('al_r', 'x', aE, aYf, aB, -1); slab('al_t', [(aX6+.016, aE, aYf-.001, aB)], 1.846, False, 'closet')
# 스타일러
box('sty', 4.248, 4.692, aYf+.012, aYf+.56, .02, 1.83, 'styb', bev=.006); box('sty_g', 4.256, 4.684, aYf-.008, aYf+.014, .035, 1.822, 'styg', bev=.004)
for x in (4.246, 4.678): box('sty_f', x, x+.016, aYf-.012, aYf+.014, .03, 1.828, 'chromew', bev=.004)
box('sty_f', 4.246, 4.694, aYf-.012, aYf+.014, 1.822, 1.834, 'chromew', bev=.003)
# 가벽(침대 헤드) + 뒤쪽 서랍장
box('hw', 1.465, aH, aYh, aYz, 0, 1.04, 'closet', skip='-z', bev=.002, seg=1); box('hw_e', 1.036, 1.465, aYh, aYh+.02, 0, 1.04, 'closet', skip='-z', bev=.002, seg=1)
box('ds', 1.056, 1.465, aYh+.02, aYz, 0, .845, 'closet', skip='-z'); box('ds_t', 1.036, 1.465, aYh+.02, aYz, .845, .857, 'counter', bev=.0015, seg=1); box('ds_g', 1.052, 1.0565, aYh+.02, aYz, .02, .845, 'line')
C_ = [aYh+.022, 5.308, 5.982, aYz-.002]; Z_ = [.03, .29, .577, .842]
for a, b in zip(C_, C_[1:]):
    for c, d in zip(Z_, Z_[1:]): box('ds_f', 1.036, 1.053, a+.0015, b-.0015, c+.0015, d-.0015, 'closet', bev=.0012, seg=1); m = (a+b)/2; box('ds_h', 1.020, 1.037, m-.045, m+.045, d-.010, d-.004, 'plastic', bev=.001); box('ds_h', 1.020, 1.023, m-.045, m+.045, d-.028, d-.004, 'plastic', bev=.001)
outline('hatch', 'x', aX, 4.13, 4.29, .03, .21); outlet('x', aX, 4.20, .40, 1); outlet('x', aH, 6.90, .29, 1); outlet('y', aYb, 2.16, .40, 1); switch('x', aE, 6.47, 6.545, 1.12, 1.25, -1, [(6.47, 6.545, 1.185, 1.187)])
aircon(.42, .89, 4.73, 5.94); smoke(2.27, 5.76); spr(3.08, 6.80)
drape(.165, 4.345, 4.92, 'drape', z1=H+.085); drape(.165, 5.98, 6.58, 'drape', z1=H+.085); drape(.135, 4.80, 6.10, 'sheer', .020, .062, z1=H+.085)
# 침대
bx0_, bx1_, by0_, by1_ = 1.505, 3.73, 4.775, 6.50
bm = bmesh.new(); r_ = .07; P = [(bx0_, by0_), (bx1_-r_, by0_)] + [(bx1_-r_+r_*math.sin(t), by0_+r_-r_*math.cos(t)) for t in [math.pi/2*k/6 for k in range(1, 7)]] + [(bx1_-r_+r_*math.cos(t), by1_-r_+r_*math.sin(t)) for t in [math.pi/2*k/6 for k in range(0, 7)]] + [(bx0_, by1_)]
A = [bm.verts.new((x, y, .262)) for x, y in P]; B = [bm.verts.new((x, y, .330)) for x, y in P]; fa, fb = bm.faces.new(A), bm.faces.new(B)
for i in range(len(P)): bm.faces.new((A[i], A[(i+1) % len(P)], B[(i+1) % len(P)], B[i]))
bmesh.ops.bevel(bm, geom=list(fb.edges), offset=.006, segments=2, profile=.5, affect='EDGES'); ob_ = bm_ob('bd_s', bm, 'teak', smooth=True)
for p in ob_.data.polygons:  # 널은 y 방향으로 놓인다: 윗면·앞면은 긴 결, 옆면(y 고정)은 널 끝
    a = max(range(3), key=lambda i: abs(p.normal[i]))
    for li in p.loop_indices: c = ob_.data.vertices[ob_.data.loops[li].vertex_index].co; ob_.data.uv_layers['UVMap'].data[li].uv = ((c[1], c[2]), (c[2]*.5, c[0]), (c[1], c[0]))[a]
for x, sx in ((1.80, -1), (3.50, 1)):
    for y, sy in ((by0_+.10, -1), (by1_-.10, 1)):
        bm = bmesh.new(); a = [bm.verts.new((x+dx*.055, y+dy*.050, .262)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b = [bm.verts.new((x+sx*.045+dx*.032, y+sy*.035+dy*.030, 0)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; bm.faces.new(a); bm.faces.new(b)
        for i in range(4): bm.faces.new((a[i], a[(i+1) % 4], b[(i+1) % 4], b[i]))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.005, segments=2, profile=.5, affect='EDGES'); bm_ob('bd_l', bm, 'teak', smooth=True, swap=True)
MT = (1.53, 3.44, 4.97, 6.38, .33, .555); box('bd_m', *MT, 'linen', bev=.05, seg=4, skip='')
cloth('bd_d', 1.98, 3.60, 4.70, 6.54, .58, 'linen', [MT, (bx0_, bx1_, by0_, by1_, .262, .332)], n=(84, 94), grow=.055, frames=60, seed=4, wr=.017, ws=4.2, rc=.16, bend=1.6)
for x, y, z, rot in ((1.70, 5.24, .665, (-1.18, 0, 1.57)), (1.70, 5.98, .665, (-1.18, 0, 1.57)), (1.89, 5.26, .665, (-.92, 0, 1.60)), (1.89, 5.97, .665, (-.92, 0, 1.54))): pillow((x, y, z), .66, .42, .17, (rot[0], 0, rot[2]), 'linen')
ADL = [(1.89, 4.49), (2.02, 4.49), (1.84, 7.10), (1.97, 7.10), (4.25, 7.06), (4.37, 7.06)]
for x, y in ADL: dlight(x, y)

railing(-.35, 4.30, 6.62, 4.412, (4.33, 5.46, 6.59)); box('balc', -.45, -.02, 4.30, 6.62, .02, .10, 'frame')
# ══ 침실-B ════════════════════════════════════════════════════
begin('bed-b')
bW, bL, bR, bD = .05, -2.751, -.15, 4.58
scaled_floor('fl', [(bW, bD, bL, bR), (bD, 4.588, -1.02, -.28)], 0, (.05, -.93), (.80, .388), (.8, .4), True)
slab('ce', [(.10+bW, bD, bL, bR), (bW, .15, bL, -2.41), (bW, .15, -.29, bR)], H, False, 'ceiling'); slab('cr_t', [(bW-.06, .15, -2.41, -.29)], H+.08, False, 'ceiling'); wall('cr_f', 'x', .15, -2.41, -.29, -1, 'wall', H, H+.08)
for y, s in ((-2.41, 1), (-.29, -1)): wall('cr_e', 'y', y, bW-.06, .15, s, 'wall', H, H+.08)
wall('w1', 'y', bL, bW, bD, 1); wall('w2', 'y', bR, bW, bD, -1); wall('w3', 'x', bW, bL, bR, 1, holes=[(-2.30, -.45, .09, H)]); wall('w3b', 'x', bW, -2.30, -.45, 1, z0=H, z1=H+.08); wall('w4', 'x', bD, bL, bR, -1, holes=[(-1.02, -.28, 0, 2.13)])
room_door('d3', 'x', Xp-.11, bD, -1.02, -.28, 2.13, 1); casing('x', bD, -1.02, -.28, 2.13, -1)
sliding(bW, -2.30, -.45, .09, H+.02, [(-2.24, -1.34, .02), (-1.41, -.51, .055)], handles=[(-2.215, 1.13), (-.535, 1.13)])
base([('y', bL, bW, bD, 1), ('y', bR, bW, bD, -1), ('x', bW, bL, bR, 1), ('x', bD, bL, -1.04, -1)]); crown([('y', bL, bW, bD, 1), ('y', bR, bW, bD, -1), ('x', bD, bL, bR, -1)])
aircon(.26, .73, -1.98, -.82); smoke(1.77, -1.58); spr(2.50, -.54); ceiling_light(2.09, 2.715, -1.80, -1.19)
outlet('y', bR, 1.43, .37, -1); outlet('y', bR, 1.54, .37, -1); outlet('y', bL, .44, .36, 1)
drape(.115, -2.46, -2.02, 'drapeb', .030, .075, z1=H+.07); drape(.115, -.88, -.28, 'drapeb', .030, .075, z1=H+.07); drape(.085, -2.10, -.80, 'sheer', .018, .058, z1=H+.07)
def kidbed(x0, x1, ys, yw, foot_n, side, flip=False):
    """자작합판 아이 침대. ys=바깥(방쪽) 옆판 y, yw=벽쪽 y, x1=발치"""
    s = 1 if yw > ys else -1; t = .024; w = abs(yw-ys)
    slotted('kb_f', 'y', x1-t, t, min(ys, yw), max(ys, yw), .0, .60, ((min(ys, yw)+(w-(foot_n-1)*.0926)/2, .0926, foot_n, .052, .24, .54)), cut=(min(ys, yw)+.13, max(ys, yw)-.13, .032))
    slotted('kb_h', 'y', x0, t, min(ys, yw), max(ys, yw), .0, .52, None, cut=(min(ys, yw)+.13, max(ys, yw)-.13, .032))
    slotted('kb_r', 'x', min(ys, ys+s*t), t, side[0], side[1], .150, .575, (side[0]+.09, .1047, side[2], .056, .178, .522)); box('kb_s', x0+t, x1-t, min(ys, ys+s*t), max(ys, ys+s*t), .032, .152, 'birch'); box('kb_s', x0+t, x1-t, min(yw, yw-s*t), max(yw, yw-s*t), .032, .30, 'birch')
    for z in (.09, .24, .40, .53): R1 = Matrix.Translation((x1, ys+s*.018, z)) @ Matrix.Rotation(math.pi/2, 4, 'Y'); lathe('kb_b', [(.009, 0), (.009, .002), (0, .003)], 0, 0, 'brass', n=12, M=R1); lathe('kb_b2', [(.004, .0032), (0, .0032)], 0, 0, 'dark', n=6, M=R1)
    m = (x0+t+.005, x1-t-.005, min(ys, yw)+t+.008, max(ys, yw)-t-.008, .10, .34); box('kb_m', *m, 'mattress', bev=.035, seg=3); return m
m = kidbed(.17, 2.60, -1.675, bL+.022, 10, (1.036, 2.545, 14))
cloth('kb_d', .62, 2.50, -2.72, -1.71, .36, 'kprint', [m, (m[0], m[1], bL+.02, bL+.05, 0, .60), (m[0], m[1], -1.70, -1.66, 0, .60), (2.56, 2.62, bL, -1.66, 0, .62)], n=(96, 56), grow=.16, seed=9, wr=.016, ws=7)
pillow((.44, -2.42, .47), .58, .40, .15, (-.62, 0, 1.45), 'kprint'); pillow((.46, -1.96, .46), .52, .36, .14, (-.66, 0, 1.70), 'kprint')
# 곰 러그
BO = [(2.40, -1.70), (2.41, -1.635), (2.24, -1.585), (2.08, -1.515), (2.17, -1.485), (2.27, -1.46), (2.35, -1.39), (2.385, -1.32), (2.40, -1.262), (2.37, -1.215), (2.30, -1.20), (2.21, -1.155), (2.11, -1.12), (2.06, -1.085), (2.12, -1.045), (2.22, -1.03), (2.33, -1.015), (2.39, -.95), (2.385, -.87), (2.35, -.825), (2.24, -.805), (2.12, -.81), (1.98, -.85), (1.83, -.905), (1.60, -.928), (1.38, -.905), (1.25, -.83), (1.12, -.775), (.97, -.757), (.835, -.775), (.815, -.86), (.835, -.955), (.97, -.985), (1.10, -1.08), (1.175, -1.12), (1.17, -1.20), (1.08, -1.205), (1.045, -1.27), (1.06, -1.345), (1.13, -1.39), (1.19, -1.395), (1.21, -1.49), (1.20, -1.60), (1.35, -1.67), (1.68, -1.70), (2.05, -1.69)]
bm = bmesh.new(); A = [bm.verts.new((x, y, .001)) for x, y in BO]; B = [bm.verts.new((x, y, .017)) for x, y in BO]; bm.faces.new(B)
for i in range(len(BO)): bm.faces.new((A[i], A[(i+1) % len(BO)], B[(i+1) % len(BO)], B[i]))
def photo_uv(ob, X0, X1, Y0, Y1):
    me = ob.data
    for l in me.loops: c = me.vertices[l.vertex_index].co; me.uv_layers['UVMap'].data[l.index].uv = ((c[0]-X0)/(X1-X0), (c[1]-Y0)/(Y1-Y0))
photo_uv(bm_ob('bear', bm, 'bear'), .75, 2.45, -1.76, -.70)
# 책상 · 의자 · 트로피
box('sd_t', 1.36, 2.57, -.61, bR-.004, .700, .724, 'plastic', bev=.002); 
for x in (1.38, 2.53): box('sd_s', x, x+.022, -.60, bR-.006, 0, .700, 'lwood', swap=True)
box('sd_b', 1.40, 2.53, bR-.03, bR-.012, .38, .70, 'lwood'); box('sd_d', 2.08, 2.528, -.595, bR-.03, .40, .698, 'lwood', bev=.002); 
for z in (.405, .552): box('sd_f', 2.084, 2.524, -.612, -.596, z, z+.140, 'plastic', bev=.002)
CM = Matrix.Translation((1.70, -.60, 0)) @ Matrix.Rotation(math.pi-.30, 4, 'Z')
PF = [(-.215, .452), (-.19, .468), (-.10, .462), (.0, .452), (.09, .450), (.155, .462), (.195, .498), (.217, .555), (.232, .63), (.246, .71), (.255, .785), (.250, .83)]
V = []; F = []; NT = 14; NP = len(PF)
for k in (0, 1):
    for i, (d, z) in enumerate(PF):
        w = .222-.045*max(0, (i-5)/6)**1.5-.03*max(0, (2-i)/2)**2; b_ = max(0, min(1, (i-4)/4)); (d0, z0_), (d1, z1_) = PF[max(0, i-1)], PF[min(NP-1, i+1)]; L_ = math.hypot(d1-d0, z1_-z0_); nd, nz_ = -(z1_-z0_)/L_, (d1-d0)/L_
        for j in range(NT+1): t = -1+2*j/NT; c = .050*abs(t)**2.6-k*.011; V.append((t*w, d+nd*c, z+nz_*c+(.0 if i < NP-1 else -.05*abs(t)**3)))
o_ = NP*(NT+1)
for i in range(NP-1):
    for j in range(NT): q = i*(NT+1)+j; F += [(q, q+1, q+NT+2, q+NT+1), (q+o_, q+o_+NT+1, q+o_+NT+2, q+o_+1)]
for i in range(NP-1):
    for j in (0, NT): q = i*(NT+1)+j; F.append((q, q+NT+1, q+NT+1+o_, q+o_) if j == 0 else (q, q+o_, q+NT+1+o_, q+NT+1))
for j in range(NT):
    for i in (0, NP-1): q = i*(NT+1)+j; F.append((q, q+o_, q+o_+1, q+1) if i == 0 else (q, q+1, q+o_+1, q+o_))
bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]; [bm.faces.new([vs[i] for i in f]) for f in F]; bm_ob('sc_s', bm, 'chairw', smooth=True, M=CM); lathe('sc_p', [(.024, .10), (.024, .30), (.017, .30), (.017, .45)], 0, 0, 'frame', n=16, M=CM)
for k in range(5): a = 2*math.pi*k/5; tube('sc_l', [Vector((0, 0, .10)), Vector((.13*math.cos(a), .13*math.sin(a), .085)), Vector((.265*math.cos(a), .265*math.sin(a), .062))], .012, 'frame', n=8, M=None) if False else box('sc_l', .0, .27, -.014, .014, .062, .092, 'frame', bev=.004, M=CM @ Matrix.Rotation(a, 4, 'Z')); lathe('sc_w', [(0, -.011), (.026, -.011), (.026, .011), (0, .011)], 0, 0, 'washd', n=18, M=CM @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((.262, 0, .027)) @ Matrix.Rotation(math.pi/2, 4, 'X'))
for x, y, k in ((1.93, -.33, 1), (1.80, -.27, .82), (2.05, -.24, .75)): box('tr_b', x-.036*k, x+.036*k, y-.036*k, y+.036*k, .724, .724+.085*k, 'blackmetal', bev=.003); lathe('tr', [(.012, .809), (.030, .82), (.010, .84), (.016, .90), (.034, .95), (.016, 1.0), (.012, 1.02), (.036, 1.05), (.042, 1.08), (.030, 1.115), (0, 1.125)], 0, 0, 'gold', n=20, M=Matrix.Translation((x, y, .724*(1-k))) @ Matrix.Diagonal((k, k, k, 1)))

railing(-.35, -2.44, -.30, -2.32, (-2.40, -1.36, -.33)); box('balc', -.45, -.06, -2.44, -.30, .02, .09, 'frame'); box('acu', -.33, -.10, -1.05, -.50, .10, .80, 'washd', bev=.01)
# ══ 침실-C ════════════════════════════════════════════════════
begin('bed-c')
cD, cW, cP, cL, cS, cR = 6.55, 10.758, 9.598, 7.719, 5.631, 4.5
scaled_floor('fl', [(cD, cP, cR, cL), (cP, cW, cS, cL), (6.543, cD, 4.66, 5.49)], 0, (9.99, 6.39), (.785, .3743), (.8, .4), True)
slab('ce', [(cD, cP, cR, cL), (cP, cW, cS, cL)], H, False, 'ceiling')
wall('w1', 'y', cL, cD, cW, -1); wall('w2', 'x', cW, cS, cL, -1, holes=[(5.65, 7.16, 1.20, H)]); wall('w3', 'y', cS, cP, cW, 1); wall('w4', 'x', cP, cR, cS, -1); wall('w5', 'y', cR, cD, cP, 1); wall('w6', 'x', cD, cR, cL, 1, holes=[(4.66, 5.49, 0, 2.14)])
room_door('d2', 'x', Xg+.11, cD, 4.66, 5.49, 2.14, 1); casing('x', cD, 4.66, 5.49, 2.14, 1)
sliding(cW, 5.65, 7.16, 1.20, H, [(5.70, 6.40, .02), (6.36, 7.11, .055)], s=-1, handles=[(5.72, 1.72), (7.09, 1.72)])
base([('y', cL, cD, cW, -1), ('x', cW, cS, cL, -1), ('y', cS, cP, cW, 1), ('x', cP, cR, cS, -1), ('y', cR, cD, cP, 1), ('x', cD, 5.51, cL, 1)]); crown([('y', cL, cD, cW, -1), ('y', cS, cP, cW, 1), ('x', cP, cR, cS, -1), ('y', cR, cD, cP, 1), ('x', cD, cR, cL, 1)])
aircon(10.10, 10.66, 6.08, 7.28, -1); ceiling_light(8.09, 8.73, 5.83, 6.45); smoke(8.94, 6.10); spr(8.20, 5.19)
outlet('y', cR, 8.83, .36, 1); outlet('y', cR, 8.97, .36, 1); outlet('y', cS, 10.42, .31, 1)
# 허니콤 블라인드
n = 46; V = []; F = []; y0, y1 = 5.655, 7.25
for i in range(n+1): z = H-.02-(H-.02-1.235)*i/n; x = cW-.045-(.012 if i % 2 else -.0); V += [(x, y0, z), (x, y1, z)]
for i in range(n): F.append((i*2, i*2+1, i*2+3, i*2+2))
add('shade', V, F, 'shade'); box('shade_b', cW-.065, cW-.035, y0, y1, 1.215, 1.237, 'frame', bev=.003); box('shade_t', cW-.068, cW-.03, y0, y1, H-.028, H, 'frame', bev=.003)
# 수납장 (흰 옆판 · 무늬목 문 · 서랍통)
kF, kT = 7.27, 1.17
box('kc_a', 8.750, 8.768, kF, cL-.004, 0, kT, 'plastic', skip='-z'); box('kc_t', 8.750, 9.352, kF, cL-.004, kT-.018, kT, 'plastic'); box('kc_i', 8.768, 9.352, kF+.022, cL-.004, .05, kT-.018, 'plastic', skip='+y'); box('kc_i', 10.196, cW-.004, kF+.022, cL-.004, .05, kT-.018, 'plastic', skip='+y'); box('kc_t', 10.190, cW-.004, kF, cL-.004, kT-.018, kT, 'plastic'); box('kc_k', 8.77, cW-.004, kF+.04, kF+.05, 0, .05, 'lwood')
for a, b in ((8.770, 9.058), (9.062, 9.350), (10.192, 10.470), (10.474, cW-.006)): box('kc_d', a, b, kF, kF+.019, .052, kT-.020, 'lwood', bev=.0015, seg=1, swap=True)
for x in (9.028, 9.092, 10.440, 10.504): lathe('kc_h', [(.008, 0), (.008, .012), (.017, .018), (.018, .028), (.012, .034), (0, .034)], 0, 0, 'orangew', n=20, M=Matrix.Translation((x, kF, .614)) @ Matrix.Rotation(math.pi/2, 4, 'X'))
for x in (9.354, 9.760, 10.172): box('kr_p', x, x+.018, kF+.004, cL-.004, 0, 1.153, 'lwood', swap=True, skip='-z')
box('kr_t', 9.354, 10.190, kF+.002, cL-.004, 1.153, kT, 'lwood'); box('kr_b', 9.372, 10.172, kF+.004, cL-.004, .060, .078, 'lwood'); box('kr_k', 9.372, 10.172, cL-.02, cL-.006, .078, 1.153, 'plastic')
for x0, x1 in ((9.376, 9.756), (9.782, 10.168)):
    for z0, z1, mt_ in ((.93, 1.075, 'binw'), (.775, .914, 'binw'), (.61, .752, 'binw'), (.446, .590, 'binp'), (.095, .425, 'binp')):
        prism('bin', [(x0+.018, z0), (x1-.018, z0), (x1-.004, z1-.02), (x1-.001, z1-.02), (x1-.001, z1), (x0+.001, z1), (x0+.001, z1-.02), (x0+.004, z1-.02)], 'y', kF+.008, cL-.05, mt_, bev=.004, seg=2) if False else box('bin', x0+.010, x1-.010, kF+.012, cL-.05, z0, z1-.018, mt_, bev=.010, seg=2); box('bin_r', x0+.001, x1-.001, kF+.002, cL-.05, z1-.020, z1, mt_, bev=.004)
box('toy1', 9.52, 9.66, 7.42, 7.53, kT, kT+.075, 'beech', bev=.003); box('toy2', 9.86, 10.0, 7.42, 7.52, kT, kT+.03, 'beech', bev=.003); cyl('toy3', 9.72, 7.46, kT, kT+.055, .022, 'orange', n=18, bev=.006); lathe('toy4', [(0, kT+.05), (.020, kT+.058), (.024, kT+.078), (.012, kT+.098), (0, kT+.10)], 9.72, 7.46, 'bk1', n=18)
box('clock', 9.05, 9.12, 7.46, 7.485, kT, kT+.09, 'plastic', bev=.006); box('clock_f', 9.058, 9.112, 7.4585, 7.461, kT+.022, kT+.080, 'bk2', bev=.001)
for x, c1, c2 in ((8.84, 'blackmetal', 'bk4'), (8.92, 'plastic', 'bk3'), (8.985, 'bk2', 'bk5')): lathe('doll', [(0, kT), (.028, kT+.004), (.032, kT+.03), (.018, kT+.056)], x, 7.45, c2, n=16); lathe('doll', [(0, kT+.05), (.022, kT+.058), (.028, kT+.078), (.018, kT+.10), (0, kT+.106)], x, 7.45, c1, n=16)
# 아이 침대
def bed_c(M):
    m = kidbed(.02, 1.90, 0, -1.07, 10, (.03, 1.16, 10))
    cloth('kb_d', .42, 1.86, -1.03, .012, .36, 'kprint', [m, (m[0], m[1], -1.06, -1.035, 0, .60), (.03, 1.16, -.026, .0, 0, .56), (1.86, 1.905, -1.07, 0, 0, .62)], n=(76, 60), grow=.16, seed=21, wr=.016, ws=7)
    pillow((.27, -.76, .46), .50, .36, .14, (-.62, 0, 1.45), 'kprint'); pillow((.28, -.32, .455), .50, .36, .14, (-.66, 0, 1.66), 'kprint')
placed(bed_c, Matrix.Translation((8.25, 7.705, 0)) @ Matrix.Rotation(-math.pi/2, 4, 'Z'))
# 러그 · 책상 · 의자
box('krug_b', 8.31, 10.68, 5.70, 7.265, .0005, .013, 'linen', skip='-z+z'); photo_uv(add('krug', [(8.31, 5.70, .013), (10.68, 5.70, .013), (10.68, 7.265, .013), (8.31, 7.265, .013)], [(0, 1, 2, 3)], 'krug'), 8.31, 10.68, 5.70, 7.33)
def rbox(name, x0, x1, y0, y1, z0, z1, r, mat, bev=0):
    P = [(cx+r*math.cos(t), cy+r*math.sin(t)) for cx, cy, a in ((x1-r, y1-r, 0), (x0+r, y1-r, 90), (x0+r, y0+r, 180), (x1-r, y0+r, 270)) for t in [math.radians(a+90*k/6) for k in range(7)]]
    bm = bmesh.new(); A = [bm.verts.new((*p, z0)) for p in P]; B = [bm.verts.new((*p, z1)) for p in P]; bm.faces.new(A); bm.faces.new(B)
    for i in range(len(P)): bm.faces.new((A[i], A[(i+1) % len(P)], B[(i+1) % len(P)], B[i]))
    return bm_ob(name, bm, mat, smooth=True)
rbox('kt', 9.15, 9.86, 6.19, 7.00, .480, .502, .07, 'birch'); rbox('kt_w', 9.153, 9.857, 6.193, 6.997, .502, .5035, .068, 'plastic')
for x, sx in ((9.22, -1), (9.79, 1)):
    for y, sy in ((6.26, -1), (6.93, 1)): tube('kt_l', [(x, y, .48), (x+sx*.018, y+sy*.018, .013)], .024, 'birch', n=12, r1=.017)
def kchair(x, y, a):
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, 'Z'); old = set(bpy.data.objects.keys())  # 앞=+y
    lathe('kh_s', [(0, .268), (.135, .268), (.145, .276), (.145, .286), (.140, .290), (0, .290)], 0, 0, 'birch', n=28); lathe('kh_w', [(.134, .2905), (0, .2905)], 0, 0, 'chairw', n=28)
    for sx in (-1, 1): tube('kh_l', [(sx*.105, .10, .275), (sx*.135, .135, .013)], .013, 'birch', n=10, r1=.010); tube('kh_b', [(sx*.150, -.150, .013), (sx*.142, -.128, .20), (sx*.137, -.120, .36), (sx*.128, -.125, .47), (sx*.105, -.135, .52)], .0135, 'birch', n=10)
    V = []; F = []; N = 12
    for s in (0, .012):
        for i in range(N+1): t = -1+2*i/N; yy = -.165+.055*t*t+s; V += [(t*.142, yy, .425), (t*.142, yy-.006, .535-.02*t*t)]
    o = (N+1)*2
    for i in range(N): q = i*2; F += [(q, q+1, q+3, q+2), (q+o, q+2+o, q+3+o, q+1+o), (q+1, q+1+o, q+3+o, q+3), (q, q+2, q+2+o, q+o)]
    F += [(0, o, o+1, 1), (N*2, N*2+1, N*2+1+o, N*2+o)]; add('kh_k', V, F, 'birch', smooth=True)
    for n_ in set(bpy.data.objects.keys())-old: bpy.data.objects[n_].data.transform(M)
kchair(9.13, 6.70, -1.45); kchair(9.45, 6.15, .10)
box('kd1', 9.30, 9.52, 6.42, 6.58, .5035, .513, 'bk4', bev=.002); box('kd2', 9.32, 9.53, 6.44, 6.585, .513, .520, 'plastic', bev=.002); box('kd3', 9.44, 9.58, 6.76, 6.90, .5035, .60, 'plastic', bev=.004); box('kd4', 9.60, 9.78, 6.62, 6.78, .5035, .512, 'beech', bev=.002); cyl('kd5', 9.40, 6.86, .5035, .585, .032, 'plastic', n=20)
for i in range(9): a = random.uniform(0, 6.28); tube('pen', [(9.40+.012*math.cos(a), 6.86+.012*math.sin(a), .52), (9.40+.034*math.cos(a), 6.86+.034*math.sin(a), random.uniform(.62, .66))], .0035, random.choice(('bk0', 'bk1', 'bk3', 'bk5', 'pink')), n=6)
# 낮은 책장
lx0, lx1, ly0, ly1 = 9.30, 9.590, 4.62, 5.61
for y in (ly0, 4.94, 5.27, ly1-.018): box('lb_v', lx0, lx1, y, y+.018, 0, .735, 'plastic'); box('lb_e', lx0-.002, lx0+.001, y, y+.018, 0, .735, 'birch')
for z in (.02, .405, .735): box('lb_h', lx0, lx1, ly0, ly1, z, z+.018, 'plastic'); box('lb_e', lx0-.002, lx0+.001, ly0, ly1, z, z+.018, 'birch')
box('lb_k', lx1-.006, lx1, ly0, ly1, .02, .74, 'plastic')
random.seed(12)
for i in range(6): box('lb_b', lx0+.02, lx1-.04, 5.30, 5.57, .040+i*.048, .040+i*.048+.045, 'kraft', bev=.002)
box('lb_b', lx0+.02, lx1-.04, 5.31, 5.56, .328, .365, 'bk5', bev=.003)
def row(y, y1, z, C):
    while y < y1: w = random.uniform(.008, .020); h = random.uniform(.17, .245); box('bk', lx0+.02+random.uniform(0, .02), lx1-.05, y, min(y+w-.001, y1), z, z+h, random.choice(C), skip='-z'); y += w
row(5.30, 5.40, .423, ('bk3', 'bk4', 'bk2')); row(5.45, 5.58, .423, ('pink', 'pink', 'bk3')); row(5.10, 5.26, .038, ('bk0', 'bk4', 'bk2', 'bk0')); row(4.97, 5.06, .038, ('bk4', 'bk2'))
box('pbx', lx0+.03, lx1-.05, 5.02, 5.235, .423, .545, 'pinkl', bev=.02, seg=3); tube('pbx_h', [(lx0+.12, 5.06+.135*k/8, .545+.045*math.sin(math.pi*k/8)) for k in range(9)], .007, 'pink', n=8)
for z in (.05, .175, .295): box('lb_c', lx0+.012, lx1-.03, 4.655, 4.925, z, z+.105, 'binw', bev=.012, seg=2)
box('lb_c', lx0+.02, lx1-.05, 4.68, 4.90, .423, .56, 'binp', bev=.01)
for i, (c1, c2) in enumerate((('bk1', 'bk1'), ('bk4', 'orangew'), ('bk3', 'bark'), ('bk1', 'dark'), ('bk5', 'bark'), ('bk0', 'orangew'))): y = 5.50-i*.085-(.10 if i else 0); lathe('doll', [(0, .753), (.016, .754), (.019, .778), (.010, .802)], 9.45, y, c1, n=14); lathe('doll', [(0, .798), (.014, .804), (.017, .818), (.010, .834), (0, .838)], 9.45, y, c2, n=14)

# ══ 거실 욕실 (욕실-A) ════════════════════════════════════════
begin('bath-a')
tR, tN, tP1, tP2, tS, tB, tF, tPf, tD, tH = 4.772, 5.368, 6.02, 6.081, 6.73, -2.338, -2.223, -1.844, -1.29, 2.034; zf = -.02; UO = (5.06, -1.89, 0); VO = .374
tuv(slab('fl', [(tR, tS, tB, tD), (4.84, 5.49, tD, -1.248)], zf, True, 'btile'), (5.62, -1.95), 0); slab('ce', [(tR, tS, tB, tD)], tH, False, 'bceil')
bathwall('w1', 'y', tB, tR, 6.05, 1, zf, tH, UO, VO); bathwall('w1b', 'y', tB, 6.05, tS, 1, zf, tH, (tS, 0, 0), VO, tp=.66); bathwall('w2', 'x', tR, tB, tD, 1, zf, tH, UO, VO); bathwall('w3', 'x', tS, tB, tD, -1, zf, tH, UO, VO); bathwall('w4', 'y', tD, tR, tS, -1, zf, tH, UO, VO, holes=[(4.84, 5.49, zf, 2.03)])
room_door('d4', 'y', -1.21, tD, 4.84, 5.49, 2.03, 1)
tuv(box('pt', tP1, tP2, tB, tPf, zf, tH, 'btile', skip='-z+z-y'), UO, VO)
tuv(box('lg', tN, tP1, tB, tF, zf, .923, 'btile', skip='-z-y+x'), UO, VO); tuv(box('lg2', tR, tN, tB, tF, .71, .923, 'btile', skip='-x-y+x'), UO, VO)
strip('lg_e', 'y', tF, tR, tP1, .917, .923, 1, .0008, 'groutl')
# 거울장
box('mc', 4.783, 6.009, tB, -2.186, 1.206, 1.77, 'steel', bev=.002, seg=1, skip='-y')
for i, (a, b) in enumerate(((4.785, 5.184), (5.187, 6.007))): add('mirror', [(a, -2.1835, 1.208), (b, -2.1835, 1.208), (b, -2.1835, 1.768), (a, -2.1835, 1.768)], [(3, 2, 1, 0)], 'mirror')
box('mc_g', 5.184, 5.187, -2.186, -2.1845, 1.207, 1.769, 'dark')
B1 = Matrix.Translation((5.725, tF, 0)); basin(B1); tap(B1); toilet(Matrix.Translation((5.080, -2.190, zf)))
box('ob', 4.862, 5.0, tB, tB+.028, .975, 1.062, 'nickel', bev=.006, seg=3, skip='-y'); box('ob2', 4.872, 4.990, tB+.027, tB+.031, .990, 1.047, 'nickel', bev=.002)
box('ph', tR, tR+.012, -2.02, -1.90, .47, .61, 'nickel', bev=.003, skip='-x'); box('ph2', tR+.0125, tR+.030, -2.005, -1.915, .53, .60, 'nickel', bev=.006)
tube('wv', [(tR, -2.12, .20), (tR+.05, -2.12, .20), (tR+.05, -2.12, .25)], .008, 'nickel'); tube('wv2', [(tR+.05, -2.12, .25), (tR+.055, -2.10, .33), (tR+.08, -2.10, .42), (tR+.115, -2.12, .43)], .006, 'nickel')
drainp(6.352, -1.952); drainp(5.872, -1.932); cshelf(tS, tB, -1, 1); bottles(6.672, -2.232, .932, 3.35)
placed(lambda M: shower(M, (1.163, 1.93), .69), Matrix.Translation((6.39, tB, 0)))
for a in ((5.04, 5.74, -1.90, -1.35),):
    for (p, q, r, s) in ((a[0], a[1], a[2], a[2]+.003), (a[0], a[1], a[3]-.003, a[3]), (a[0], a[0]+.003, a[2], a[3]), (a[1]-.003, a[1], a[2], a[3])): slab('ch', [(p, q, r, s)], tH-.0008, False, 'line')
smoke(5.60, -1.55, tH); TDL = [(6.38, -1.69), (5.73, -1.93), (5.05, -1.94)]
for x, y in TDL: dlight(x, y, tH, .038)

# ══ 안방 욕실 (욕실-B) ════════════════════════════════════════
begin('bath-b')
uD, uW, uF, uX, uS, uH = 4.90, 7.93, 7.806, 6.293, 5.994, 2.06; uN = 5.62; UO = (5.57, 7.24, 0); VO = .385
tuv(slab('fl', [(uD, uX, uS, uW)], zf, True, 'btile'), (5.70, 7.10), 0); wall('stp', 'x', uD, 6.741, 7.368, 1, 'groutl', zf, 0); slab('ce', [(uD, uX, uS, uW)], uH, False, 'bceil')
bathwall('w1', 'y', uW, uD, uX, -1, zf, uH, UO, VO); bathwall('w2', 'x', uX, 7.24, uW, -1, zf, uH, UO, VO); bathwall('w2b', 'x', uX, uS, 7.24, -1, zf, uH, UO, VO, tp=.70); bathwall('w3', 'y', uS, uD, uX, 1, zf, uH, (5.673, 0, 0), VO, tp=.64); bathwall('w4', 'x', uD, uS, uW, 1, zf, uH, UO, VO, holes=[(6.741, 7.368, zf, 2.02)])
tuv(box('lg', uD, uN, uF, uW, zf, .931, 'btile', skip='-z+y-x'), UO, VO); tuv(box('lg2', uN, uX, uF, uW, .709, .931, 'btile', skip='+y+x-x'), UO, VO)
# 문: 안방 쪽 면(열면 욕실 안으로 돈다)
def lever5(P, b, s): q = lambda d0, d1: sorted((b+s*d0, b+s*d1)); box(P+'hr', *q(0, .012), 7.268, 7.328, .94, 1.0, 'handle', bev=.003); box(P+'hl', *q(.035, .05), 7.178, 7.298, .96, .98, 'handle', bev=.003); box(P+'hs', *q(.012, .04), 7.286, 7.310, .958, .982, 'handle')
box('d5r_leaf', 4.862, uD, 6.744, 7.365, .008, 2.017, 'door', skip='-x', off=(6.741, 6.741, 0)); lever5('d5r_', uD, 1)
begin('bed-a'); wall('d5_leaf', 'x', 4.862, 6.744, 7.365, -1, 'door', .008, 2.017, off=(6.741, 6.741, 0)); lever5('d5_', 4.862, -1); begin('bath-b')
# 거울(타원 알약형) + 간접 조명
mx, mz0, mz1, mr = 5.210, 1.210, 1.945, .290; P = [(mx+mr*math.cos(t), mz1-mr+mr*math.sin(t)) for t in [math.pi*k/28 for k in range(29)]] + [(mx-mr*math.cos(t), mz0+mr-mr*math.sin(t)) for t in [math.pi*k/28 for k in range(29)]]; yM = uW-.042
add('mirror', [(x, yM, z) for x, z in P], [tuple(range(len(P)))], 'mirror'); add('mr_e', [(x, yM, z) for x, z in P]+[(mx+(x-mx)*.985, yM+.012, z+(1.577-z)*.012) for x, z in P], [(i, i+len(P), (i+1) % len(P)+len(P), (i+1) % len(P)) for i in range(len(P))], 'frame'); add('mr_g', [(mx+(x-mx)*.93, yM+.013, 1.577+(z-1.577)*.955) for x, z in P]+[(mx+(x-mx)*.93, uW-.002, 1.577+(z-1.577)*.955) for x, z in P], [(i, i+len(P), (i+1) % len(P)+len(P), (i+1) % len(P)) for i in range(len(P))], 'glowstrip')
HALO = [(mx+(x-mx)*1.0, uW-.018, z) for x, z in P[::4]]
box('wc', 5.623, 6.195, 7.796, uW, 1.211, 1.971, 'cream', bev=.002, seg=1, skip='+y'); 
for a, b in ((5.6245, 5.9015), (5.9035, 6.1935)): box('wc_d_', a, b, 7.776, 7.7945, 1.2125, 1.9695, 'cream', bev=.0015, seg=1)
B2 = Matrix.Translation((5.300, uF, 0)) @ Matrix.Rotation(math.pi, 4, 'Z'); basin(B2, w=.54, d=.40); tap(B2); toilet(Matrix.Translation((5.905, 7.80, zf)) @ Matrix.Rotation(math.pi, 4, 'Z'))
box('ob', uX-.028, uX, 7.615, 7.752, .705, .790, 'nickel', bev=.006, seg=3, skip='+x'); box('ph', uX-.006, uX, 7.165, 7.325, .695, .855, 'nickel', bev=.002, skip='+x'); box('ph1', uX-.0065, uX-.0055, 7.178, 7.312, .708, .775, 'dark'); box('ph2', uX-.020, uX-.0065, 7.178, 7.312, .775, .842, 'nickel', bev=.005)
box('tb', uX-.062, uX-.050, 6.62, 7.235, 1.372, 1.392, 'nickel', bev=.002); [box('tb_', uX-.055, uX, y-.012, y+.012, 1.370, 1.394, 'nickel', bev=.002) for y in (6.64, 7.215)]
drainp(5.575, 7.50); cshelf(uX, uS, -1, 1, legs=(.27, .30)); bottles(6.243, 6.108, .932, -2.48)
placed(lambda M: shower(M, (1.26, 1.91), .95), Matrix.Translation((5.885, uS, 0)))
for (p, q, r, s) in ((5.25, 6.06, 6.93, 6.933), (5.25, 6.06, 7.667, 7.67), (5.25, 5.253, 6.93, 7.67), (6.057, 6.06, 6.93, 7.67)): slab('ch', [(p, q, r, s)], uH-.0008, False, 'line')
box('fan', 6.02, 6.285, 6.10, 6.50, uH-.018, uH, 'plastic', bev=.006, skip='+z'); box('fan2', 6.05, 6.255, 6.13, 6.47, uH-.0195, uH-.017, 'washd'); 
UDL = [(5.27, 7.74), (6.14, 6.95), (5.40, 6.30)]
for x, y in UDL: dlight(x, y, uH, .038)
globals()['ROOM'] = None
# ── 전체 보기용 벽 윗면: 방이 아닌 자리를 채운다 ─────────────
RECTS = fl + [(Xo, Xf, Yf0, Yf1), (.02, aH, aYb, aYz), (aH, aE, aYb, aYf), (aX6, aE, aYf, aB), (bW-.1, bD, bL, bR), (cD, cP, cR, cL), (cP, cW, cS, cL), (tR, tS, tB, tD), (uD, uX, uS, uW), (-.1, .02, 4.32, aYz), (-.1, 0, Ycol, Ys), (cW, cW+.2, 5.65, 7.16), (Xw2, Xw2+.2, 3.13, 4.30), (Xls-.112, Xls, 4.15, 5.13)]
GX = sorted({-.12, 11.19, *[r[i] for r in RECTS for i in (0, 1)]}); GY = sorted({-2.90, 8.18, *[r[i] for r in RECTS for i in (2, 3)]}); CR = []
OUT_ = [(11.0, 12, 4.55, 5.45), (6.45, 12, 7.87, 9), (-1, 1.35, 6.75, 9), (6.88, 12, -3, -.40), (8.52, 12, -3, 1.50), (-1, 4.62, 8.18, 9)]  # 집 바깥
for i in range(len(GX)-1):
    for j in range(len(GY)-1):
        cx, cy = (GX[i]+GX[i+1])/2, (GY[j]+GY[j+1])/2; f = lambda R_: any(r[0] < cx < r[1] and r[2] < cy < r[3] for r in R_)
        if GX[i+1]-GX[i] > 1e-4 and GY[j+1]-GY[j] > 1e-4 and not f(RECTS) and not f(OUT_): CR.append((GX[i], GX[i+1], GY[j], GY[j+1]))
slab('cap', CR, H+.002, True, 'cap', 'X')
ROOMS = ['bed-a', 'bed-b', 'bed-c', 'bath-a', 'bath-b']; scene['ROOMS'] = json.dumps(ROOMS)
DLR = {'bed-a': [(x, y, H) for x, y in ADL], 'bath-a': [(x, y, tH) for x, y in TDL], 'bath-b': [(x, y, uH) for x, y in UDL]}; scene['DLR'] = json.dumps(DLR); scene['HALO'] = json.dumps(HALO)
