"""Give every block texture that has a material (_s) map a bump (_n) map, in the fix pack.
Missing ones (mostly Neon-only default-art textures; Neon ships no _n) are generated from the winning albedo's
luminance, per frame; animated ones get the albedo's effective .mcmeta. KuraReflections _n maps sitting on Modernity
art (drawn for default art, so misaligned) are replaced by LabPBR's _n or a generated one.
Usage: py -I gen_normals.py <.minecraft>
"""
import io, json, os, sys, zipfile, collections
import numpy as np
from PIL import Image

mc = sys.argv[1]; rp = os.path.join(mc, 'resourcepacks'); fix = os.path.join(rp, 'GTNH-PBR-Fixes')
order = json.loads([l for l in open(os.path.join(mc, 'options.txt'), encoding='utf-8') if l.startswith('resourcePacks:')][0].split(':', 1)[1])
fixidx = {}
for r, _, fs in os.walk(fix):
    for f in fs: fixidx[os.path.relpath(os.path.join(r, f), fix).replace('\\', '/').lower()] = os.path.join(r, f)
layers = [('GTNH-PBR-Fixes', None, fixidx)]
for p in reversed(order):
    if p != 'GTNH-PBR-Fixes': z = zipfile.ZipFile(os.path.join(rp, p)); layers.append((p, z, {e.lower(): e for e in z.namelist()}))
for r, _, fs in os.walk(os.path.join(mc, 'mods')):
    for f in fs:
        if f.lower().endswith('.jar'):
            try: z = zipfile.ZipFile(os.path.join(r, f)); layers.append(('jar', z, {e.lower(): e for e in z.namelist()}))
            except Exception: pass
def read(l, k): return open(l[2][k], 'rb').read() if l[1] is None else l[1].read(l[2][k])
def winner(k):
    for l in layers:
        if k in l[2]: return l
def albedo(k):
    meta = None
    for l in layers:
        if meta is None and k + '.mcmeta' in l[2]: meta = read(l, k + '.mcmeta')
        if k in l[2]: return l, np.asarray(Image.open(io.BytesIO(read(l, k))).convert('RGBA')), meta
    return None, None, None

def normal_from(f):   # same generator as regen_maps.py
    lum = (f[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114])) / 255.0
    lum = np.where(f[..., 3] > 0, lum, lum[f[..., 3] > 0].mean() if (f[..., 3] > 0).any() else 0.5)
    p = np.pad(lum, 1, mode='wrap')
    gx = (p[1:-1, 2:] - p[1:-1, :-2]); gy = (p[2:, 1:-1] - p[:-2, 1:-1])
    n = np.stack([-gx * 2.0, -gy * 2.0, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    out = np.zeros(f.shape, np.uint8)
    out[..., 0] = np.clip((n[..., 0] * 0.5 + 0.5) * 255, 0, 255); out[..., 1] = np.clip((n[..., 1] * 0.5 + 0.5) * 255, 0, 255)
    out[..., 2] = 255; out[..., 3] = np.clip(64 + lum * 191, 0, 255)
    return out

s = set(); n = set()
for l in layers:
    if l[0] == 'jar': continue
    s |= {k[:-6] for k in l[2] if k.endswith('_s.png') and '/textures/blocks/' in k}
    n |= {k[:-6] for k in l[2] if k.endswith('_n.png') and '/textures/blocks/' in k}
todo = [(b, 'missing') for b in sorted(s - n)]
for b in sorted(s & n):
    w = winner(b + '_n.png')
    if w[0] == 'KuraReflectionsGTNH-V1.4.0.zip':
        al = winner(b + '.png')
        if al and al[0].lower().startswith('modernity'): todo.append((b, 'kura-on-modernity'))
stats = collections.Counter()
lab = next(l for l in layers if l[0] == 'Modernity-GTNH-LabPBR-Full-1.0.0.zip')
for b, why in todo:
    out = os.path.join(fix, *(b + '_n.png').split('/'))
    if why == 'kura-on-modernity' and b + '_n.png' in lab[2]:
        os.makedirs(os.path.dirname(out), exist_ok=True); open(out, 'wb').write(read(lab, b + '_n.png')); stats['kura _n replaced by LabPBR'] += 1; continue
    al, a, meta = albedo(b + '.png')
    if a is None: stats['no albedo'] += 1; continue
    w = a.shape[1]; nb = a.shape[0] // w if meta is not None and a.shape[0] % w == 0 and a.shape[0] > w else 1
    fr = [a[i * w:(i + 1) * w] for i in range(nb)] if nb > 1 else [a]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray(np.concatenate([normal_from(f) for f in fr], 0), 'RGBA').save(out)
    if nb > 1:
        try: d = json.loads(meta.decode('utf-8', 'replace')); an = d.get('animation', {}); an.pop('width', None); an.pop('height', None); open(out + '.mcmeta', 'w', encoding='utf-8').write(json.dumps(d))
        except Exception: open(out + '.mcmeta', 'wb').write(meta)
    stats['generated (' + why + ')'] += 1
print(dict(stats))
