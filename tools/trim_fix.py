"""Per-pixel _s maps for textures that are wood with metal trim but mapped as all-metal (e.g. GT Algae Casing).
Trim pixels (picked by an albedo colour rule) become polished metal; the rest matte wood. Written into the fix pack.
Usage: py -I trim_fix.py <.minecraft>
"""
import glob, io, os, sys, zipfile
import numpy as np
from PIL import Image

mc = sys.argv[1]; fix = os.path.join(mc, 'resourcepacks', 'GTNH-PBR-Fixes')
# the weekly Modernity-GTNH release renames its zip (Modernity-29x-<commit>.zip); exactly one must be installed
weekly = glob.glob(os.path.join(mc, 'resourcepacks', 'Modernity-29x-*.zip'))
assert len(weekly) == 1, f'expected one Modernity-29x-*.zip, found {weekly}'
art = zipfile.ZipFile(weekly[0]); ai = {e.lower(): e for e in art.namelist()}
# texture -> rule picking trim pixels from the albedo (brass is the only bright yellow in the algae casing palette)
TRIM = {'assets/gregtech/textures/blocks/iconsets/algae_casing': lambda a: a[..., 1] >= 150,
        'assets/gregtech/textures/blocks/iconsets/algae_casing_ctm': lambda a: a[..., 1] >= 150}
for base, rule in TRIM.items():
    a = np.asarray(Image.open(io.BytesIO(art.read(ai[base + '.png']))).convert('RGB')).astype(int)
    m = rule(a); h, w = m.shape
    out = os.path.join(fix, *base.split('/')) + '_s.png'
    size = Image.open(out).size if os.path.exists(out) else (w, h)
    s = np.zeros((h, w, 4), np.uint8)
    s[..., 0] = np.where(m, 200, 40)   # smoothness: polished brass, matte wood
    s[..., 1] = np.where(m, 255, 20)   # 255 = metal using albedo colour as f0; 20 = plain dielectric
    Image.fromarray(s, 'RGBA').resize(size, Image.NEAREST).save(out)
    print(base.rsplit('/', 1)[-1], f'trim pixels {int(m.sum())}/{m.size}', 'map size', size)
