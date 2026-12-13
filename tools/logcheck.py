import re, sys
t = open(sys.argv[1], encoding='utf-8', errors='replace').read().splitlines()[int(sys.argv[2]):]
f = sorted(set(re.findall(r'Unable to parse metadata from (\S+?) :', '\n'.join(t))))
print('reload:', [l[-60:] for l in t if 'Reloaded resource packs' in l][-1:], '| remaining animation failures:', len(f), f[:8])
