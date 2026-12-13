import io, json, os, sys, zipfile
import numpy as np
from PIL import Image
mc, sj = sys.argv[1:3]; rp = os.path.join(mc, 'resourcepacks'); fix = os.path.join(rp, 'GTNH-PBR-Fixes')
z = zipfile.ZipFile(os.path.join(rp, 'KuraNeonExtrasGTNH-V1.1.zip')); zi = {e.lower(): e for e in z.namelist()}
def normal_from(f):
    lum = (f[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114])) / 255.0
    p = np.pad(lum, 1, mode='wrap'); gx = p[1:-1, 2:] - p[1:-1, :-2]; gy = p[2:, 1:-1] - p[:-2, 1:-1]
    n = np.stack([-gx * 2.0, -gy * 2.0, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    o = np.zeros(f.shape, np.uint8); o[..., 0] = np.clip((n[..., 0] * .5 + .5) * 255, 0, 255); o[..., 1] = np.clip((n[..., 1] * .5 + .5) * 255, 0, 255)
    o[..., 2] = 255; o[..., 3] = np.clip(64 + lum * 191, 0, 255); return o
n = 0
for m, pack, _ in json.load(open(sj))['bad_normal']:
    real = zi.get(m[:-6].lower() + '.png')
    if not real: print('no albedo', m); continue
    a = np.asarray(Image.open(io.BytesIO(z.read(real))).convert('RGBA'))
    out = os.path.join(fix, *(real[:-4] + '_n.png').split('/')); os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray(normal_from(a), 'RGBA').save(out); n += 1
print('Kura normals regenerated:', n)
