"""라이트맵(.npy, 선형 RGB) → sRGB 8bit WebP. 값 = (texel^2.2 근사 sRGB)*RANGE. python encode.py RANGE in.npy out.webp [size]..."""
import os, sys, cv2, numpy as np
R = float(sys.argv[1]); rng = np.random.default_rng(1)
for src, dst, size in zip(sys.argv[2::3], sys.argv[3::3], sys.argv[4::3]):
    a = np.load(src).astype(np.float32); size = int(size); lum = a.mean(2); m = lum > 1e-4
    print(os.path.basename(src), a.shape, 'p50 %.3f p90 %.3f p99 %.3f max %.2f' % (*np.percentile(lum[m], (50, 90, 99)), lum.max()), 'RGB p50', np.round(np.median(a[m], 0), 3))
    if a.shape[0] != size: a = cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA)
    v = np.clip(a / R, 0, 1); s = np.where(v <= .0031308, v*12.92, 1.055*np.power(np.maximum(v, 1e-9), 1/2.4) - .055)*255
    s = s + (rng.random(s.shape[:2])[..., None] - .5) * .9
    cv2.imwrite(dst, np.clip(np.round(s), 0, 255)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88 if 'items' in dst else 94]); print('  →', dst, os.path.getsize(dst)//1024, 'KB')
