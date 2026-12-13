"""Build the standalone release zip: GTNH-PBR-Fixes flattened with the map packs under it (Neon, Kura, LabPBR),
so a player needs only the Modernity packs plus this one, at the top of the list.
A file is included only where a flattened pack wins it in the current stack; Modernity art is never included.
Usage: python -I build_release.py <.minecraft> <repo dir> <out.zip>
"""
import json, os, re, sys, zipfile

mc, repo, out = sys.argv[1:4]
rp = os.path.join(mc, 'resourcepacks')
FLAT = re.compile(r'GTNH-PBR-Fixes|Neon\.|Kura|LabPBR')
order = json.loads(next(l for l in open(os.path.join(mc, 'options.txt'), encoding='utf-8')
                        if l.startswith('resourcePacks:')).split(':', 1)[1])
stack = []                                              # highest priority first: (name, flattened, {lower path: (path, reader)})
for p in reversed(order):                               # options.txt lists the top pack last
    path = os.path.join(rp, p)
    if os.path.isdir(path):
        files = {}
        for r, _, fs in os.walk(path):
            for f in fs:
                full = os.path.join(r, f); rel = os.path.relpath(full, path).replace('\\', '/')
                files[rel.lower()] = (rel, lambda full=full: open(full, 'rb').read())
    elif os.path.isfile(path):
        z = zipfile.ZipFile(path)
        files = {e.lower(): (e, lambda z=z, e=e: z.read(e)) for e in z.namelist() if not e.endswith('/')}
    else:
        continue
    stack.append((p, bool(FLAT.search(p)), files))
assert stack[0][0] == 'GTNH-PBR-Fixes', 'fix pack must be at the top: ' + stack[0][0]

out_files, per_pack = {}, {}
for i, (p, flat, files) in enumerate(stack):
    if not flat: continue
    for k, (rel, read) in files.items():
        if not k.startswith('assets/') or k.endswith('.mcmeta'): continue
        if next(j for j, s in enumerate(stack) if k in s[2]) != i: continue   # a higher pack wins this file
        out_files[rel] = read; per_pack[p] = per_pack.get(p, 0) + 1
        meta = k + '.mcmeta'                             # Angelica: the png uses the highest mcmeta at or above its own pack
        src = next((s for s in stack[:i + 1] if meta in s[2]), None)
        if src: out_files[rel + '.mcmeta'] = src[2][meta][1]

with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('pack.mcmeta', json.dumps({'pack': {'pack_format': 1, 'description':
               'GTNH PBR Merge: Neon Horizons + Kura + Modernity LabPBR, tuned for Eclipse'}}, indent=2))
    for f in ('README.md', 'LICENSE'): z.write(os.path.join(repo, f), f)
    for f in os.listdir(os.path.join(repo, 'LICENSES')): z.write(os.path.join(repo, 'LICENSES', f), 'LICENSES/' + f)
    for rel in sorted(out_files):
        z.writestr(rel, out_files[rel](), compress_type=zipfile.ZIP_STORED if rel.lower().endswith('.png') else zipfile.ZIP_DEFLATED)
print(len(out_files), 'files, from:', per_pack)
print(out, round(os.path.getsize(out) / 2**20, 1), 'MB')
