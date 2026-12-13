import io, os, re, sys, zipfile
import numpy as np
from PIL import Image
kura, fix = sys.argv[1:3]; z = zipfile.ZipFile(kura); n = 0
for e in z.namelist():
    m = re.match(r'(assets/gregtech/textures/blocks/iconsets/MACHINE_COIL_\w+_FOREGROUND(?:_ctm)?)\.png$', e, re.I)
    if not m: continue
    a = np.asarray(Image.open(io.BytesIO(z.read(e))).convert('RGBA'))
    s = np.zeros_like(a); s[..., 3] = np.where(a[..., 3] > 0, 254, 0)   # Neon convention: active coil layer fully emissive
    out = os.path.join(fix, *(m.group(1) + '_s.png').split('/')); os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray(s, 'RGBA').save(out); n += 1
print('coil foreground emission maps written:', n)
