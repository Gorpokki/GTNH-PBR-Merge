"""File-level sanity check of every winning (map, albedo) pair in the final audit.
Flags: animated frame mismatch, whole-texture emission on non-glow textures, metal on near-black albedo,
broken normal maps (RG far from neutral on average).
Usage: py -I sanity_all.py <.minecraft> <audit-final.json> <out.json>
"""
import io, json, os, re, sys, zipfile
import numpy as np
from PIL import Image

mc, audit_p, out = sys.argv[1:4]
rp = os.path.join(mc, 'resourcepacks')
res = json.load(open(audit_p))['results']
src = {}
def source(name):
    if name in src: return src[name]
    p = os.path.join(rp, name)
    if os.path.isdir(p):
        idx = {}
        for r, _, fs in os.walk(p):
            for f in fs:
                rel = os.path.relpath(os.path.join(r, f), p).replace('\\', '/'); idx[rel.lower()] = os.path.join(r, f)
        src[name] = (lambda k: open(idx[k], 'rb').read(), idx)
    else:
        if not os.path.exists(p):
            hits = [os.path.join(r, f) for r, _, fs in os.walk(os.path.join(mc, 'mods')) for f in fs if f == name]
            mcj = os.path.join(os.environ['APPDATA'], 'PrismLauncher', 'libraries', 'com', 'mojang', 'minecraft', '1.7.10', 'minecraft-1.7.10-client.jar')
            p = hits[0] if hits else mcj
        z = zipfile.ZipFile(p); idx = {e.lower(): e for e in z.namelist()}
        src[name] = (lambda k, z=z, idx=idx: z.read(idx[k]), idx)
    return src[name]
def load(pack, name):
    read, idx = source(pack); k = name.lower()
    return read(k) if k in idx else None

GLOW = re.compile(r'glow|lamp|light|lava|fire|flame|neon|led|_lit|active|_on\b|_on_|screen|plasma|lumin|emiss|energy|portal|crystal|lit_|beacon|torch|magma|molten|bright|illum|glass|fluid|still|flow|core|eye|rune|sun|star|laser|beam|arc|spark|charged|powered|blaze|nether|ember|hot|heat|coil|foreground', re.I)
flags = {'frames': [], 'full_glow': [], 'dark_metal': [], 'bad_normal': []}
n = 0
for cat, rows in res.items():
    for r in rows:
        if not r.get('albedo') or r['albedo'] in ('None',): continue
        m = r['map']; alb_name = re.sub(r'_[ns]\.png$', '.png', m)
        try:
            md = load(r['pack'], m); ad = load(r['albedo'], alb_name)
            if md is None or ad is None: continue
            A = np.asarray(Image.open(io.BytesIO(ad)).convert('RGBA')); M = np.asarray(Image.open(io.BytesIO(md)).convert('RGBA'))
        except Exception:
            continue
        n += 1
        aw, ah = A.shape[1], A.shape[0]; mw, mh = M.shape[1], M.shape[0]
        nb = ah // aw if ah % aw == 0 else 1; nm = mh // mw if mh % mw == 0 else 1
        if nb > 1 and nm > 1 and nb != nm: flags['frames'].append((m, r['pack'], nb, nm))
        A0 = A[:min(aw, ah)]; M0 = np.asarray(Image.fromarray(M[:min(mw, mh)]).resize((A0.shape[1], A0.shape[0]), Image.NEAREST))
        op = A0[..., 3] > 0; nop = int(op.sum())
        if nop < 8: continue
        if m.endswith('_s.png'):
            em = (M0[..., 3] > 0) & (M0[..., 3] < 255) & op
            if em.sum() / nop > 0.6 and not GLOW.search(m.rsplit('/', 1)[-1]): flags['full_glow'].append((m, r['pack'], round(em.sum() / nop, 2)))
            luma = A0[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114])
            dm = (M0[..., 1] >= 230) & (luma < 35) & op
            if dm.sum() / nop > 0.5: flags['dark_metal'].append((m, r['pack'], round(dm.sum() / nop, 2)))
        else:
            rg = M0[..., :2][op].astype(np.float32) - 127.5
            if np.abs(rg.mean(0)).max() > 70: flags['bad_normal'].append((m, r['pack'], [round(x) for x in rg.mean(0)]))
json.dump(flags, open(out, 'w'), indent=1)
print('pairs checked:', n)
for k, v in flags.items():
    print(f'{k}: {len(v)}')
    for x in v[:8]: print('   ', x)

