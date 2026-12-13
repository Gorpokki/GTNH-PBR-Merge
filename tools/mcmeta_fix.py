"""Give every animated PBR map its own .mcmeta (copied from its albedo's), in the fix pack.
Angelica's AtlasPBRLoader reads the map's own animation metadata; without it the frame time is -1 and
syncAnimation walks past the last frame (IndexOutOfBounds "Index N out of bounds for length N").
The map png must sit in the same pack as the mcmeta (1.7.10 takes mcmeta only from packs at or above the png).
Usage: py -I mcmeta_fix.py <.minecraft> <failing-maps.txt (ns:path per line)>
"""
import io, json, os, re, sys, zipfile
import numpy as np
from PIL import Image

mc, fails_p = sys.argv[1:3]; rp = os.path.join(mc, 'resourcepacks'); fix = os.path.join(rp, 'GTNH-PBR-Fixes')
order = json.loads([l for l in open(os.path.join(mc, 'options.txt'), encoding='utf-8') if l.startswith('resourcePacks:')][0].split(':', 1)[1])
fixidx = {}
for r, _, fs in os.walk(fix):
    for f in fs: fixidx[os.path.relpath(os.path.join(r, f), fix).replace('\\', '/').lower()] = os.path.join(r, f)
layers = [(lambda k: open(fixidx[k], 'rb').read(), fixidx, None)]
for p in reversed(order):
    if p == 'GTNH-PBR-Fixes': continue
    z = zipfile.ZipFile(os.path.join(rp, p)); i = {e.lower(): e for e in z.namelist()}; layers.append((lambda k, z=z, i=i: z.read(i[k]), i, z))
for r, _, fs in os.walk(os.path.join(mc, 'mods')):
    for f in fs:
        if f.lower().endswith('.jar'):
            try: z = zipfile.ZipFile(os.path.join(r, f)); i = {e.lower(): e for e in z.namelist()}; layers.append((lambda k, z=z, i=i: z.read(i[k]), i, z))
            except Exception: pass
def first(k):
    for read, idx, _ in layers:
        if k in idx: return read(k), idx[k] if not isinstance(idx[k], str) or not os.path.isabs(idx[k]) else None
    return None, None
def real_name(k):
    for read, idx, z in layers[1:]:
        if k in idx: return idx[k]
    return k

done = copied_png = missing = 0
for line in open(fails_p):
    line = line.strip()
    if not line: continue
    ns, path = line.split(':', 1); mk = f'assets/{ns}/{path}'.lower(); ak = re.sub(r'_[ns]\.png$', '.png', mk)
    meta, _ = first(ak + '.mcmeta')
    if meta is None: missing += 1; continue
    if mk not in fixidx:   # bring the winning map into the fix pack so png and mcmeta share a pack
        d, _ = first(mk)
        if d is None: missing += 1; continue
        out = os.path.join(fix, *real_name(mk).split('/')); os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'wb').write(d); fixidx[mk] = out; copied_png += 1
    open(fixidx[mk] + '.mcmeta', 'wb').write(meta); done += 1
print(f'map mcmeta written: {done}, map pngs brought into fix pack: {copied_png}, no albedo mcmeta: {missing}')
