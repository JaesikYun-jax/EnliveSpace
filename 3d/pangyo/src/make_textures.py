"""판교원9단지 3D 둘러보기용 텍스처 생성. 사용: python make_textures.py <원본 창 사진> <원본 주방창 사진> <출력 폴더>"""
import sys, numpy as np, cv2
winp, kitp, out = sys.argv[1:4]
rng = np.random.default_rng(9)
def noise(n, scale, oct=4, m=None):
    """가로세로 모두 이어지는(tileable) 구름 노이즈 0..1"""
    m = m or n; a = np.zeros((m, n)); amp = 1
    for o in range(oct):
        k = scale * 2**o
        g = rng.random((max(1, k*m//n), k)); g = np.pad(g, 2, mode='wrap')
        px = n // k
        b = cv2.resize(g, None, fx=px, fy=px, interpolation=cv2.INTER_CUBIC)[2*px:2*px+m, 2*px:2*px+n]
        a += amp * b; amp *= .5
    return (a - a.min()) / (a.max() - a.min())
def col(h): return np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float)
def save(name, a, q=88): cv2.imwrite(f'{out}/{name}.webp', np.clip(a, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, q])
def tint(base, f): return col(base)[None, None] * f[..., None]

# 바닥: 800각 포세린 2x2장 (1.6m), 미세 테라조 입자 + 줄눈
n = 2048; f = 1 + (noise(n, 4) - .5) * .05
for (i, j) in np.ndindex(2, 2): f[i*1024:(i+1)*1024, j*1024:(j+1)*1024] *= 1 + rng.normal() * .008
sp = cv2.GaussianBlur((rng.random((n, n)) > .9988).astype(float), (0, 0), 1.0); sp /= sp.max()
lt = cv2.GaussianBlur((rng.random((n, n)) > .9985).astype(float), (0, 0), 1.0); lt /= lt.max()
f = f * (1 - .22 * np.clip(sp * 2, 0, 1)) + .07 * np.clip(lt * 2, 0, 1) + rng.normal(0, .008, (n, n))
a = tint('#d8d4cd', f)
for c in (0, 1024):
    for w, d in ((2, .74), (3, .9)):
        for s in (range(c - w, c + w)): a[s % n, :] = np.minimum(a[s % n, :], col('#d8d4cd') * d); a[:, s % n] = np.minimum(a[:, s % n], (col('#d8d4cd') * d)[None])
save('floor', a, 90)
# 벽지(엠보 도장지) / 천장
# 벽지: 고운 결만 남긴다 (1.5cm 보다 큰 얼룩은 멀리서 때처럼 보인다)
n = 1024; g = noise(n, 128, 3); g = np.pad(g, 64, mode='wrap'); g = (g - cv2.GaussianBlur(g, (0, 0), 7))[64:-64, 64:-64]
f = 1 + g / g.std() * .008; save('wall', tint('#eeedeb', f), 90)
# 회색 필름 패널
f = 1 + (noise(n, 3, 5) - .5) * .07 + rng.normal(0, .006, (n, n)); save('gpanel', tint('#c4c0ba', f), 85)
# 주방 벽 콘크리트 포세린 (1.2 x 0.6 이음)
f = 1 + (noise(n, 4, 6) - .5) * .09 + (noise(n, 32, 3) - .5) * .04
pit = cv2.GaussianBlur((rng.random((n, n)) > .9975).astype(float), (0, 0), .9); f *= 1 - .3 * np.clip(pit / pit.max() * 1.6, 0, 1); save('gtile', tint('#aeaba5', f), 88)
# 현관 미장
f = 1 + (noise(n, 3, 5) - .5) * .13; save('cement', tint('#d9d3cc', f), 85)
# 패브릭
n = 512; y, x = np.mgrid[:n, :n]; per = 8
w1 = np.sin(x * 2*np.pi / per) * .5 + .5; w2 = np.sin(y * 2*np.pi / per) * .5 + .5
ch = ((x // per + y // per) % 2); f = .86 + .16 * np.where(ch, w1, w2) + (cv2.resize(rng.random((n, 32)), (n, n)) - .5) * .08 + (cv2.resize(rng.random((32, n)), (n, n)) - .5) * .08 + rng.normal(0, .03, (n, n))
save('fabric', tint('#cfc8bd', f), 85)
# 원목
def wood(name, base, dark, freq, contrast):
    W, Hh = 1024, 1024; y, x = np.mgrid[:Hh, :W] / 1024
    warp = cv2.GaussianBlur(noise(W, 2, 2), (0, 0), 60) * .22; g = np.sin((y * freq * 4 + warp * freq * 3 + noise(W, 2, 2) * .6) * 2*np.pi) * .5 + .5
    fib = cv2.resize(rng.random((Hh, 10)), (W, Hh), interpolation=cv2.INTER_CUBIC); fib2 = cv2.GaussianBlur(rng.random((Hh, W)), (0, 0), sigmaX=22, sigmaY=.6); fib2 = (fib2 - fib2.min()) / np.ptp(fib2)
    t = np.clip(g * .22 + fib * .4 + fib2 * .5 - .12, 0, 1)[..., None] * contrast
    save(name, col(base)[None, None] * (1 - t) + col(dark)[None, None] * t, 86)
wood('oak', '#c6b093', '#a48c6c', 7, .75); wood('beech', '#dcc4a1', '#c7a67e', 6, .6); wood('walnut', '#9c6c4a', '#69432c', 6, .8); wood('cherry', '#a97b5b', '#835840', 9, .7)
# 러그: 창쪽 진회색 반원호 + 주방쪽 베이지 반원호 + 크림 골. (가로=y 1.95m, 세로=x 1.5m)
W, Hh = 1560, 1200; yy, xx = np.meshgrid(np.linspace(0, 1.95, W), np.linspace(0, 1.5, Hh))
a = np.ones((Hh, W, 3)) * col('#e6e0d5'); rid = (np.sin(yy * 2*np.pi / .03) > 0); a[rid] *= .955
def arcs(cx, cy, rx, ry, c, p=.045):
    global a
    r = np.hypot((xx - cx) / rx, (yy - cy) / ry); m = r < 1; band = (np.mod(r * ry, p) < p * .52)
    a[m] = col('#e6e0d5'); a[m & band] = col(c)
arcs(0, 1.18, .58, .76, '#8f8884'); arcs(1.5, 1.10, .80, .70, '#c9b9a4')
a *= (1 + rng.normal(0, .035, (Hh, W)))[..., None]; save('rug', cv2.GaussianBlur(a, (0, 0), .7), 86)

# 창밖 숲: 실제 촬영본 중앙 유리(가장 맑은 면)에서 난간을 지우고 살짝 아웃포커스, 좌우로 이어 붙인다
im = cv2.imread(winp); s = im.shape[1] / 1500; K = 2.0
im = cv2.resize(im, (3000, round(im.shape[0] / s * K)), interpolation=cv2.INTER_AREA)
x0, x1, y0, y1 = 564, 980, 192, 750; c = im[int(y0*K):int(y1*K), int(x0*K):int(x1*K)].copy(); m = np.zeros(c.shape[:2], np.uint8)
def rect(a0, a1, b0, b1):
    q = [int(max(0, v)) for v in ((b0-y0)*K, (b1-y0)*K, (a0-x0)*K, (a1-x0)*K)]; m[q[0]:q[1], q[2]:q[3]] = 255
rect(560, 990, 461, 480); rect(560, 990, 491, 552); rect(611, 631, 470, 760); rect(936, 956, 470, 760)
rect(586, 606, 500, 760)
for u in (568, 600, 641.5, 673, 704, 736, 768, 799, 830, 861, 893, 924, 967): rect(u - 5.5, u + 5.5, 540, 760); rect(u - 9, u + 9, 508, 560)
for k in range(28): rect(557 + k*15.7 - 5, 557 + k*15.7 + 5, 510, 548)
c = cv2.inpaint(c, m, 7, cv2.INPAINT_TELEA)[..., ::-1].astype(float); c = cv2.GaussianBlur(c, (0, 0), 4.5)
low = cv2.GaussianBlur(c, (0, 0), 140); c = (c - low) * 1.35 + low * .7 + low.mean((0, 1)) * .3
c = 255 * np.clip((c - 28) / 215, 0, 1) ** 1.02
F = 260; w = c.shape[1]; st = w - F; r = np.clip(np.linspace(0, 1, F), 0, 1)[None, :, None]; r = r*r*(3-2*r)
o = np.zeros((c.shape[0], st * 6, 3)); big = np.concatenate([o, np.zeros((c.shape[0], F, 3))], 1); win = np.ones((1, w, 1)); win[:, :F] = r; win[:, -F:] = 1 - r
for k in range(6): big[:, k*st:k*st + w] += c * win * (1 + .05 * np.sin(k * 2.1))
big[:, :F] += big[:, -F:]; c = big[:, :st*6]; save('forest', cv2.resize(c, (2048, round(2048 * c.shape[0] / c.shape[1]))), 84); print('forest aspect', c.shape[1] / c.shape[0])

# 주방 창밖
im = cv2.imread(kitp)[..., ::-1]; im = cv2.resize(im, (1182, 1500), interpolation=cv2.INTER_AREA)
c = np.concatenate([im[645:770, 370:436], im[645:770, 456:520]], 1).astype(np.uint8); save('forest_k', cv2.GaussianBlur(cv2.resize(c, (520, 500), interpolation=cv2.INTER_CUBIC), (0, 0), 3), 80)
# TV 화면(잔잔한 노을 그라디언트 — 실사진의 방송 화면은 쓰지 않는다)
y, x = np.mgrid[:360, :640] / 360; t = np.clip(y, 0, 1)[..., None]
a = col('#6f6796') * (1 - t) + col('#d9a48f') * t; a += (noise(640, 5, 5, 360)[..., None] - .5) * 60 * (1 - t)
ridge = .74 + .06 * np.sin(x * 3.1) + .03 * np.sin(x * 9 + 1); a[y > ridge] = col('#5b4a52'); ridge2 = .86 + .04 * np.sin(x * 4 + 2); a[y > ridge2] = col('#3f3540'); save('tv', a, 85)
# 물방울 쿠션
a = np.ones((512, 512, 3)) * col('#eee9e0'); 
for i in range(12):
    for j in range(12): cv2.circle(a, (int((i + .5 * (j % 2) + .25) * 42.7), int((j + .5) * 42.7)), 5, col('#7b6250').tolist(), -1)
save('dots', a, 85)
