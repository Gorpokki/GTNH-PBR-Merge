"""Rebuild PBR maps that Angelica rejects for animated textures ("Unable to parse metadata ... IndexOutOfBounds").
The winning map is re-laid as a vertical strip with exactly as many frames as the winning albedo,
keeping the map's own frame resolution and values (repeat a single frame, or resample a strip).

Usage: py -I anim_fix.py <.minecraft> <fails.txt> <folder pack (top priority, written into)>
"""
import io, json, os, re, sys, zipfile
import numpy as np
from PIL import Image

mc, fails_path, outpack = sys.argv[1:4]
rp = os.path.join(mc, 'resourcepacks')
order = json.loads([l for l in open(os.path.join(mc, 'options.txt'), encoding='utf-8') if l.startswith('resourcePacks:')][0].split(':', 1)[1])

zips = {}
def zf(p):
    if p not in zips: zips[p] = zipfile.ZipFile(p)
    return zips[p]
def index(z): return {e.lower(): e for e in z.namelist()}
layers = []  # top priority first: (kind, handle, lower->real)
for p in reversed(order):
    path = os.path.join(rp, p)
    if os.path.isdir(path):
        names = {}
        for r, _, fs in os.walk(path):
            for f in fs:
                rel = os.path.relpath(os.path.join(r, f), path).replace('\\', '/'); names[rel.lower()] = rel
        layers.append(('dir', path, names))
    else:
        z = zf(path); layers.append(('zip', z, index(z)))
jars = [os.path.join(os.environ['APPDATA'], 'PrismLauncher', 'libraries', 'com', 'mojang', 'minecraft', '1.7.10', 'minecraft-1.7.10-client.jar')]
for r, _, fs in os.walk(os.path.join(mc, 'mods')):
    jars += [os.path.join(r, f) for f in fs if f.lower().endswith(('.jar', '.zip'))]
for j in jars:
    try: z = zf(j)
    except Exception: continue
    layers.append(('zip', z, index(z)))

def find(name):
    k = name.lower()
    for kind, h, names in layers:
        if k in names:
            real = names[k]
            data = open(os.path.join(h, *real.split('/')), 'rb').read() if kind == 'dir' else h.read(real)
            return real, data
    return None, None

def frames_of(a, fw):
    n = a.shape[0] // fw if a.shape[0] % fw == 0 else 1
    return [a[i * fw:(i + 1) * fw] for i in range(n)] if n > 1 else [a[:fw] if a.shape[0] >= fw else a]

done = skipped = 0; locked = []
for line in open(fails_path):
    line = line.strip()
    if not line: continue
    ns, path = line.split(':', 1)
    mname = f'assets/{ns}/{path}'
    bname = re.sub(r'_[ns]\.png$', '.png', mname)
    real_m, mdata = find(mname); real_b, bdata = find(bname)
    if mdata is None or bdata is None: skipped += 1; continue
    b = Image.open(io.BytesIO(bdata)); bw, bh = b.size
    nb = bh // bw if bh % bw == 0 and bh > bw else 1
    m = np.asarray(Image.open(io.BytesIO(mdata)).convert('RGBA'))
    mw = m.shape[1]
    mf = frames_of(m, mw)
    k = len(mf)
    strip = np.concatenate([mf[(j * k) // nb] for j in range(nb)], 0)
    real = real_m if real_m.startswith('assets/') else mname
    out = os.path.join(outpack, *real.split('/'))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    try:
        Image.fromarray(strip, 'RGBA').save(out, optimize=True); done += 1
    except PermissionError:
        locked.append(real)
print(f'rebuilt {done} maps as frame strips, skipped {skipped}, locked {len(locked)}')
open(os.path.join(os.path.dirname(fails_path), 'anim-locked.txt'), 'w').write('\n'.join(locked))

