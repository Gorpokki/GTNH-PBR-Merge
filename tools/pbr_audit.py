"""Audit which PBR map wins for each texture and whether it was made for the albedo that wins.

Usage: py -I pbr_audit.py <instance .minecraft dir> <out.json> [pack order...]
Pack order: lowest priority first. Defaults to options.txt resourcePacks.
"""
import json, os, re, sys, zipfile, io
from collections import defaultdict

mc = sys.argv[1]
out = sys.argv[2]
rp = os.path.join(mc, 'resourcepacks')
if len(sys.argv) > 3:
    order = sys.argv[3:]
else:
    line = [l for l in open(os.path.join(mc, 'options.txt'), encoding='utf-8') if l.startswith('resourcePacks:')][0]
    order = json.loads(line.split(':', 1)[1])

TEX = re.compile(r'^assets/[^/]+/textures/.+\.png$', re.I)

def kind(name):
    n = name.lower()
    if n.endswith('_n.png'): return 'n'
    if n.endswith('_s.png'): return 's'
    return 'a'

def base(name):
    return re.sub(r'_[ns]\.png$', '.png', name, flags=re.I)

# default layer: vanilla jar + mod jars
default = {}  # lower-name -> (jarpath, entry)
jars = [os.path.join(os.environ['APPDATA'], 'PrismLauncher', 'libraries', 'com', 'mojang', 'minecraft', '1.7.10', 'minecraft-1.7.10-client.jar')]
for root, _, files in os.walk(os.path.join(mc, 'mods')):
    for f in files:
        if f.lower().endswith(('.jar', '.zip')):
            jars.append(os.path.join(root, f))
for j in jars:
    try:
        z = zipfile.ZipFile(j)
    except Exception:
        continue
    for e in z.namelist():
        if TEX.match(e) and kind(e) == 'a':
            default.setdefault(e.lower(), (j, e))

packs = {}
for p in order:
    path = os.path.join(rp, p)
    if os.path.isdir(path):
        ents = {}
        for root, _, files in os.walk(path):
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), path).replace('\\', '/')
                if TEX.match(rel):
                    ents[rel.lower()] = ('dir', os.path.join(root, f))
    else:
        z = zipfile.ZipFile(path)
        ents = {e.lower(): ('zip', e) for e in z.namelist() if TEX.match(e)}
    packs[p] = ents

def family(p):
    pl = p.lower()
    if pl.startswith('kura'): return 'kura'
    if 'labpbr' in pl: return 'labpbr'
    if pl.startswith('neon.modernity'): return 'neonmod'
    if pl.startswith('neon.horizons'): return 'neonhor'
    if pl.startswith('modernity'): return 'modernity'
    if pl.startswith('pbr-merge') or pl.startswith('kura-pbr'): return 'merge'
    return 'other'

# winners
alb_win = {}   # name -> pack or None(default)
map_win = {}   # mapname -> pack
for p in order:  # later = higher priority
    for e in packs[p]:
        k = kind(e)
        if k == 'a': alb_win[e] = p
        else: map_win[e] = p

def winner_albedo(b):
    return alb_win.get(b)  # None = default jar

res = defaultdict(list)
for m, p in map_win.items():
    b = base(m)
    fam = family(p)
    wa = winner_albedo(b)
    wfam = family(wa) if wa else 'default'
    has_default = b in default
    if wa is None and not has_default:
        status = 'no-albedo'          # texture not in any jar or pack (unused or generated)
    elif fam == 'merge':
        status = 'merge'
    elif wa == p:
        status = 'ok-own'
    elif fam in ('labpbr', 'neonmod'):
        mod_has = any(b in packs[q] for q in order if family(q) == 'modernity')
        if wfam == 'modernity': status = 'ok'
        elif wfam == 'default' and not mod_has: status = 'ok'
        else: status = f'MISMATCH:{wfam}'
    elif fam in ('neonhor', 'kura'):
        kura_has = any(b in packs[q] for q in order if family(q) == 'kura')
        if wfam == 'default': status = 'ok'
        elif wfam == 'kura': status = 'ok'
        else: status = f'MISMATCH:{wfam}'
    else:
        status = f'other:{fam}'
    res[status].append({'map': m, 'pack': p, 'albedo': wa or 'default'})

summary = {k: len(v) for k, v in sorted(res.items())}
print(json.dumps(summary, indent=1))
bypack = defaultdict(lambda: defaultdict(int))
for k, v in res.items():
    for r in v: bypack[r['pack']][k] += 1
for p in order:
    if p in bypack: print(p, dict(bypack[p]))
json.dump({'order': order, 'results': res}, open(out, 'w'), indent=0)
