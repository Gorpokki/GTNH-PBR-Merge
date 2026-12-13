"""Carry Kura's glow onto Modernity textures that have no glow from any Modernity-side pack.
Kura's glow is drawn for the default texture, so it is moved by colour: each Modernity pixel takes the glow of the
closest-coloured default pixel, if that colour is close enough. Writes the alpha channel of the fix-pack _s map.
Usage: py -I kura_glow.py <.minecraft>
"""
import io, json, os, sys, zipfile
import numpy as np
from PIL import Image

MAX_DIST = 60   # RGB distance: further than this, no glow is carried over
mc = sys.argv[1]; rp = os.path.join(mc, 'resourcepacks'); fix = os.path.join(rp, 'GTNH-PBR-Fixes')
order = json.loads([l for l in open(os.path.join(mc, 'options.txt'), encoding='utf-8') if l.startswith('resourcePacks:')][0].split(':', 1)[1])
fixidx = {}
for r, _, fs in os.walk(fix):
    for f in fs: fixidx[os.path.relpath(os.path.join(r, f), fix).replace('\\', '/').lower()] = os.path.join(r, f)
zl = [(p, zipfile.ZipFile(os.path.join(rp, p))) for p in reversed(order) if p != 'GTNH-PBR-Fixes']
zl = [(p, z, {e.lower(): e for e in z.namelist()}) for p, z in zl]
jars = []
for r, _, fs in os.walk(os.path.join(mc, 'mods')):
    for f in fs:
        if f.lower().endswith('.jar'):
            try: z = zipfile.ZipFile(os.path.join(r, f)); jars.append((z, {e.lower(): e for e in z.namelist()}))
            except Exception: pass
kura = [(z, i) for p, z, i in zl if p.startswith(('KuraNeonGTNH', 'KuraReflectionsGTNH'))]
def rgba(b): return np.asarray(Image.open(io.BytesIO(b)).convert('RGBA'))
def glow(a): return (a > 0) & (a < 255)

n = 0
for k, path in fixidx.items():
    if not k.endswith('_s.png') or '/textures/blocks/' not in k: continue
    ak = k[:-6] + '.png'
    alb = next(((p, z, i) for p, z, i in zl if ak in i), None)
    if alb is None or not alb[0].lower().startswith('modernity'): continue
    cur = np.array(Image.open(path).convert('RGBA'))
    if glow(cur[..., 3]).any(): continue
    ks = next((rgba(z.read(i[k])) for z, i in kura if k in i), None)
    if ks is None or not glow(ks[..., 3]).any(): continue
    dflt = next((rgba(z.read(i[ak])) for z, i in jars if ak in i), None)
    if dflt is None: continue
    w = dflt.shape[1]; d = dflt[:w]                                    # first frame of the default texture
    kg = np.array(Image.fromarray(np.ascontiguousarray(ks[:ks.shape[1], :, 3])).resize((w, w), Image.NEAREST))
    op = d[..., 3] > 0; cols = d[op][:, :3].astype(int); vals = kg[op]
    m = rgba(alb[1].read(alb[2][ak])); mc_ = m[..., :3].reshape(-1, 3).astype(int)
    dist = ((mc_[:, None, :] - cols[None, :, :]) ** 2).sum(-1); j = dist.argmin(1)
    out = np.where((dist[np.arange(len(j)), j] <= MAX_DIST ** 2) & glow(vals[j]) & (m[..., 3].ravel() > 0), vals[j], 0).reshape(m.shape[:2]).astype(np.uint8)
    if not glow(out).any(): continue
    out = np.array(Image.fromarray(out).resize((cur.shape[1], cur.shape[0]), Image.NEAREST))
    cur[..., 3] = np.where(glow(out), out, cur[..., 3]); Image.fromarray(cur, 'RGBA').save(path); n += 1
    print('  glow carried to', k.split('/')[1], k.rsplit('/', 1)[-1], f'{glow(out).mean():.0%} of pixels')
print('textures given Kura glow:', n)
