"""Replace the flat normals and blank speculars in GTNH-PBR-Fixes with real maps for the art in use.
- flat _n  -> LabPBR-style normal from the winning albedo's luminance (RG normal, B AO 255, A height), per frame.
- blank _s -> material carried over from the map it overrides (median smoothness, f0, porosity over its opaque
              pixels), modulated a little by albedo luminance; never emissive.
Usage: py -I regen_maps.py <.minecraft>
"""
import io, json, os, sys, zipfile
import numpy as np
from PIL import Image

mc = sys.argv[1]; rp = os.path.join(mc, 'resourcepacks'); fix = os.path.join(rp, 'GTNH-PBR-Fixes')
order = json.loads([l for l in open(os.path.join(mc, 'options.txt'), encoding='utf-8') if l.startswith('resourcePacks:')][0].split(':', 1)[1])
below = []
for p in reversed(order):
    if p == 'GTNH-PBR-Fixes': continue
    z = zipfile.ZipFile(os.path.join(rp, p)); below.append((z, {e.lower(): e for e in z.namelist()}))
mods = [os.path.join(os.environ['APPDATA'], 'PrismLauncher', 'libraries', 'com', 'mojang', 'minecraft', '1.7.10', 'minecraft-1.7.10-client.jar')]
mods += [os.path.join(r, f) for r, _, fs in os.walk(os.path.join(mc, 'mods')) for f in fs if f.lower().endswith('.jar')]
jars = []
for j in mods:
    try: z = zipfile.ZipFile(j); jars.append((z, {e.lower(): e for e in z.namelist()}))
    except Exception: pass
fixidx = {}
for r, _, fs in os.walk(fix):
    for f in fs: fixidx[os.path.relpath(os.path.join(r, f), fix).replace('\\', '/').lower()] = os.path.join(r, f)

def lower(k):
    for z, i in below:
        if k in i: return z.read(i[k])
def albedo(k):
    if k in fixidx: return open(fixidx[k], 'rb').read()
    for z, i in below + jars:
        if k in i: return z.read(i[k])
def rgba(d): return np.asarray(Image.open(io.BytesIO(d)).convert('RGBA'))
def frames(a):
    w = a.shape[1]; n = a.shape[0] // w if a.shape[0] % w == 0 and a.shape[0] >= w else 1
    return [a[i * w:(i + 1) * w] for i in range(n)] if n > 1 else [a]

def normal_from(f):
    lum = (f[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114])) / 255.0
    lum = np.where(f[..., 3] > 0, lum, lum[f[..., 3] > 0].mean() if (f[..., 3] > 0).any() else 0.5)
    p = np.pad(lum, 1, mode='wrap')
    gx = (p[1:-1, 2:] - p[1:-1, :-2]); gy = (p[2:, 1:-1] - p[:-2, 1:-1])
    s = 2.0  # bump strength, mild like the packs' own maps
    n = np.stack([-gx * s, -gy * s, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    out = np.zeros(f.shape, np.uint8)
    out[..., 0] = np.clip((n[..., 0] * 0.5 + 0.5) * 255, 0, 255); out[..., 1] = np.clip((n[..., 1] * 0.5 + 0.5) * 255, 0, 255)
    out[..., 2] = 255; out[..., 3] = np.clip(64 + lum * 191, 0, 255)
    return out

def spec_from(f, old):
    o = old.reshape(-1, 4); keep = o[(o[:, 0] > 0) | (o[:, 1] > 0)]
    if len(keep) == 0: return None
    r, g, b = [int(np.median(keep[:, c])) for c in range(3)]
    lum = (f[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114])) / 255.0
    out = np.zeros(f.shape, np.uint8); op = f[..., 3] > 0
    out[..., 0] = np.where(op, np.clip(r * (0.85 + 0.3 * lum), 0, 255), 0)
    out[..., 1] = np.where(op, g, 0); out[..., 2] = np.where(op, b, 0); out[..., 3] = 255   # 255 = no emission
    return out

done = {'n': 0, 's': 0}; skipped = []; locked = []
for k, path in fixidx.items():
    if not k.endswith(('_n.png', '_s.png')): continue
    cur = np.asarray(Image.open(path).convert('RGBA'))
    is_n = k.endswith('_n.png')
    if is_n and np.abs(cur[..., :2].astype(int) - 128).max() > 1: continue
    if not is_n and not (cur[..., :3].max() == 0 and ((cur[..., 3] > 0) & (cur[..., 3] < 255)).sum() == 0): continue
    old = lower(k)
    if old is None: continue
    ad = albedo(k[:-6] + '.png')
    if ad is None: skipped.append(k); continue
    A = rgba(ad)
    if is_n:
        out = np.concatenate([normal_from(f) for f in frames(A)], 0)
    else:
        oldf = frames(rgba(old))[0]
        parts = [spec_from(f, oldf) for f in frames(A)]
        if any(p is None for p in parts): skipped.append(k); continue
        out = np.concatenate(parts, 0)
    try:
        Image.fromarray(out, 'RGBA').save(path); done['n' if is_n else 's'] += 1
    except PermissionError:
        locked.append(k)
print('regenerated:', done, '| skipped:', len(skipped), '| locked by game:', len(locked))
open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), '..', 'regen-locked.txt'), 'w').write('\n'.join(locked))

