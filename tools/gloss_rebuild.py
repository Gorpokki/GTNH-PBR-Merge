"""Rebuild every block _s map in the fix pack into one glossy "Neon" design language, picked per texture by art family.

  Modernity art : Neon.Modernity map, else LabPBR map converted to Neon values.
  default art   : Neon.Horizons map (+ Kura's glow pixels), else converted LabPBR, else Kura.
  Kura's own art (KuraNeonExtras / KuraBetterCoils textures): Kura map.
Then, for Eclipse: dielectric reflectance compressed into F0_LO..F0_HI (Eclipse mixes reflection over base colour by
reflectance, so Neon's raw values blacken blocks indoors); rough metal becomes reflective dielectric (metal has no
diffuse in Eclipse); wood/stone-type names are capped matte. Subsurface (plant-like) LabPBR pixels are left alone.
Maps are frame-fitted to the albedo; animated ones get the albedo's effective .mcmeta (1.7.10 rule), width/height dropped.
Hand-made special maps (coil glow, vending displays, algae casing trim) are kept.
Usage: py -I gloss_rebuild.py <.minecraft>
"""
import io, json, os, re, sys, zipfile, collections
import numpy as np
from PIL import Image

F0_LO, F0_HI = 20, 90          # tuning knobs: Neon's dielectric reflectance 100..229 is squeezed into this range
WOOD_SMOOTH_MAX = 60
SATIN_MAX = 100                # polished sandstone: a faint satin sheen, between matte and glossy
PROTECT = re.compile(r'machine_coil_\w+_foreground|vending_machine_overlay|algae_casing')
# ponytail: material class by texture name; a per-texture material table would be exact
ROUGH = re.compile(r'wood|plank|log(?!ic|istic)|bark|timber|leaves|leaf|sapling|dirt|grass|cobble|gravel|wool|carpet|hay|mud|soil|moss|netherrack|bookshelf|crate|barrel|treated|clay|sand')
SATIN = re.compile(r'sand.*(smooth|polish)|(smooth|polish).*sand')
def smooth_cap(name): return SATIN_MAX if SATIN.search(name) else WOOD_SMOOTH_MAX if ROUGH.search(name) else None

mc = sys.argv[1]; rp = os.path.join(mc, 'resourcepacks'); fix = os.path.join(rp, 'GTNH-PBR-Fixes')
order = json.loads([l for l in open(os.path.join(mc, 'options.txt'), encoding='utf-8') if l.startswith('resourcePacks:')][0].split(':', 1)[1])

fixidx = {}
for r, _, fs in os.walk(fix):
    for f in fs: fixidx[os.path.relpath(os.path.join(r, f), fix).replace('\\', '/').lower()] = os.path.join(r, f)
class Zip:
    def __init__(s, name, path): s.name = name; s.z = zipfile.ZipFile(path); s.i = {e.lower(): e for e in s.z.namelist()}
    def has(s, k): return k in s.i
    def read(s, k): return s.z.read(s.i[k])
    def real(s, k): return s.i[k]
class Fix:
    name = 'GTNH-PBR-Fixes'
    def has(s, k): return k in fixidx
    def read(s, k): return open(fixidx[k], 'rb').read()
    def real(s, k): return os.path.relpath(fixidx[k], fix).replace('\\', '/')
layers = [Fix()] + [Zip(p, os.path.join(rp, p)) for p in reversed(order) if p != 'GTNH-PBR-Fixes']
for r, _, fs in os.walk(os.path.join(mc, 'mods')):
    for f in fs:
        if f.lower().endswith('.jar'):
            try: layers.append(Zip('jar', os.path.join(r, f)))
            except Exception: pass
P = {l.name: l for l in layers if l.name != 'jar'}
def pick(*names): return next(P[n] for n in names if n in P)   # enabled pack; plant-free copies preferred
NM = pick('Neon.Modernity.v1.2-NoPlants.zip', 'Neon.Modernity.v1.2.zip')
NH = pick('Neon.Horizons.v1.2-NoPlants.zip', 'Neon.Horizons.v1.2.zip')
LAB = pick('Modernity-GTNH-LabPBR-Full-1.0.0.zip')
KURA = [P[n] for n in ('KuraNeonExtrasGTNH-V1.1.zip', 'KuraReflectionsGTNH-V1.4.0.zip', 'KuraNeonGTNH-V1.4.1.zip') if n in P]
OWN_ART = {'KuraNeonExtrasGTNH-V1.1.zip', 'KuraBetterCoilsGTNH-V1.4.zip'}

def img(layer, k): return np.array(Image.open(io.BytesIO(layer.read(k))).convert('RGBA'))
def real_map(a): return a is not None and (a[..., :3].any() or ((a[..., 3] > 0) & (a[..., 3] < 255)).any())
def albedo(k):
    """winning albedo layer, its size, and its effective mcmeta bytes (highest mcmeta at or above the png's pack)."""
    meta = None
    for l in layers:
        if meta is None and l.has(k + '.mcmeta'): meta = l.read(k + '.mcmeta')
        if l.has(k): return l, Image.open(io.BytesIO(l.read(k))).size, meta
    return None, None, None
def family(l):
    if l is None: return None
    if l.name in ('GTNH-PBR-Fixes', 'jar'): return 'default'
    if l.name in OWN_ART: return 'kura'
    return 'modernity' if l.name.lower().startswith('modernity') else 'default'
def src(layer, k):
    if not layer.has(k): return None
    a = img(layer, k); return a if real_map(a) else None

names = set(k for k in fixidx if k.endswith('_s.png'))
for l in [NM, NH, LAB] + KURA: names |= {k for k in l.i if k.endswith('_s.png')}
names = sorted(k for k in names if '/textures/blocks/' in k)
info = {}
for k in names:
    al, size, meta = albedo(k[:-6] + '.png')
    info[k] = (family(al), size, meta)

# ---- learn LabPBR -> Neon values on pixel-aligned pairs (same art), skipping subsurface pixels ----
rng = np.random.default_rng(0); X = []; Y = []
for k in names:
    fam = info[k][0]; neon = NM if fam == 'modernity' else NH if fam == 'default' else None
    if neon is None or not (LAB.has(k) and neon.has(k)): continue
    a, b = src(LAB, k), src(neon, k)
    if a is None or b is None or a.shape != b.shape: continue
    a, b = a.reshape(-1, 4), b.reshape(-1, 4); m = np.flatnonzero(a[:, 2] < 65)
    m = rng.choice(m, min(len(m), 256), replace=False) if len(m) else m
    X.append(a[m, :2] // 16); Y.append(b[m, :2])
X = np.concatenate(X); Y = np.concatenate(Y); bins = X[:, 0] * 16 + X[:, 1]
filled = {(b // 16, b % 16): np.median(Y[bins == b], 0) for b in np.unique(bins)}
keys = np.array(list(filled)); vals = np.array([filled[tuple(x)] for x in keys])
LUT = np.zeros((16, 16, 2))
for r in range(16):
    for g in range(16):
        LUT[r, g] = vals[np.argmin(((keys - (r, g)) ** 2).sum(1))]
def neonize(a):
    a = a.copy(); m = a[..., 2] < 65; v = LUT[a[..., 0] // 16, a[..., 1] // 16]
    a[..., 0] = np.where(m, v[..., 0], a[..., 0]); a[..., 1] = np.where(m, v[..., 1], a[..., 1]); return a

def eclipse(a, k):
    a = a.astype(np.int32); R, G = a[..., 0], a[..., 1]
    diel = (G >= 100) & (G < 230)
    G2 = np.where(diel, np.rint(F0_LO + (G - 100) * (F0_HI - F0_LO) / 129), G)
    G2 = np.where((G >= 230) & (R < 128), F0_HI, G2)              # rough metal -> reflective dielectric
    cap = smooth_cap(k.rsplit('/', 1)[-1])
    R2 = np.where((G2 < 230) & (R > cap), cap, R) if cap else R
    a[..., 0], a[..., 1] = R2, G2; return a.clip(0, 255).astype(np.uint8)

def fit(a, size, meta):
    aw, ah = size; nb = ah // aw if meta is not None and ah % aw == 0 and ah > aw else 1
    mw = a.shape[1]; k = a.shape[0] // mw if a.shape[0] % mw == 0 else 1
    frames = [a[i * mw:(i + 1) * mw] for i in range(k)] if k > 1 else [a[:mw] if a.shape[0] >= mw else a]
    return np.concatenate([frames[(j * len(frames)) // nb] for j in range(nb)], 0), nb

stats = collections.Counter(); locked = []
for k in names:
    fam, size, meta = info[k]
    if fam is None or PROTECT.search(k): stats['kept (special or no albedo)'] += 1; continue
    a = None; how = None
    if fam == 'kura':
        for l in KURA:
            a = src(l, k)
            if a is not None: how = 'kura own art'; break
    elif fam == 'modernity':
        a = src(NM, k); how = 'neon.modernity'
        h = src(NH, k) if a is not None else None
        if h is not None:   # Horizons gloss level on Modernity layout: quantile-match smoothness to Neon.Horizons
            r = a[..., 0].ravel(); q = np.searchsorted(np.sort(r), r, side='right') / r.size
            a = a.copy(); a[..., 0] = np.quantile(h[..., 0].ravel(), np.clip(q, 0, 1)).reshape(a.shape[:2]).round().astype(np.uint8)
            how = 'neon.modernity + horizons gloss'
        if a is None: a = src(LAB, k); how = 'labpbr->neon'; a = neonize(a) if a is not None else None
    else:
        a = src(NH, k); how = 'neon.horizons'
        if a is None:
            a = src(LAB, k); how = 'labpbr->neon'; a = neonize(a) if a is not None else None
        if a is None:
            for l in KURA:
                a = src(l, k)
                if a is not None: how = 'kura'; break
    if a is None: stats['no source, left as is'] += 1; continue
    if how != 'kura own art': a = eclipse(a, k)
    a, nb = fit(a, size, meta)
    # glow is a union: emissive pixels from any pack drawn for this art (LabPBR always; Kura only on default art)
    if how != 'kura own art':
        donors = [LAB] + (KURA if fam == 'default' else [])
        for l in donors:
            d = src(l, k)
            if d is None: continue
            d, _ = fit(d, size, meta)
            da = np.array(Image.fromarray(np.ascontiguousarray(d[..., 3])).resize((a.shape[1], a.shape[0]), Image.NEAREST))
            m = (da > 0) & (da < 255) & ~((a[..., 3] > 0) & (a[..., 3] < 255))
            if m.any(): a = a.copy(); a[..., 3] = np.where(m, da, a[..., 3]); stats[f'glow added from {l.name[:14]}'] += 1
    if k in fixidx: path = fixidx[k]
    else:
        srcl = next(l for l in [NM, NH, LAB] + KURA if l.has(k)); path = os.path.join(fix, *srcl.real(k).split('/'))
        os.makedirs(os.path.dirname(path), exist_ok=True); fixidx[k] = path
    try:
        Image.fromarray(a, 'RGBA').save(path)
        mp = path + '.mcmeta'
        if nb > 1:
            try: d = json.loads(meta.decode('utf-8', 'replace')); an = d.get('animation', {}); an.pop('width', None); an.pop('height', None); open(mp, 'w', encoding='utf-8').write(json.dumps(d))
            except Exception: open(mp, 'wb').write(meta)          # lenient JSON that Minecraft still reads
        elif os.path.exists(mp): os.remove(mp)
        stats[how] += 1
    except PermissionError: locked.append(k)
print(dict(stats), 'locked:', len(locked), '| LabPBR->Neon table bins learned:', len(filled))
