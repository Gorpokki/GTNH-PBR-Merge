import io, os, re, sys, zipfile
import numpy as np
from PIL import Image
jar, out = sys.argv[1:3]; z = zipfile.ZipFile(jar); n = 0
for e in z.namelist():
    m = re.match(r'assets/vendingmachine/textures/blocks/(vending_machine_overlay_(?:active_)?\d+)\.png$', e)
    if not m: continue
    a = np.asarray(Image.open(io.BytesIO(z.read(e))).convert('RGBA'))
    s = np.zeros_like(a); op = a[..., 3] > 0
    s[..., 0] = np.where(op, 200, 0)      # glossy glass
    s[..., 1] = np.where(op, 10, 0)       # dielectric, not metal
    s[..., 3] = np.where(op, 90, 255)    # backlit display, Kura mid emission level
    Image.fromarray(s, 'RGBA').save(os.path.join(out, m.group(1) + '_s.png')); n += 1
print('display maps written:', n)

