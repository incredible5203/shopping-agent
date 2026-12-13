"""fork_2's own local runs: silent_hold's executed swaps (trace kind silent_search, moved true) and whether the
model later wrote both listings again (a revert signature). Run: python3 -I -B silent_swaps_local.py <forks/fork_2/eval>"""
import glob, json, os, sys, collections
E = sys.argv[1]
c = collections.Counter()
for f in sorted(glob.glob(os.path.join(E, 'run*/events/*.json'))):
    try:
        ev = json.load(open(f))
    except Exception:
        continue
    if not isinstance(ev, list):
        continue
    for i, e in enumerate(ev):
        if e.get('kind') != 'silent_search':
            continue
        if not e.get('moved'):
            c['not moved'] += 1
            continue
        c['moved'] += 1
        later = ' '.join(json.dumps(x.get('calls')) for x in ev[i + 1:] if x.get('kind') == 'turn')
        back = e['line'] in later and e['best'] in later
        c['model wrote both listings later'] += back
        print(f.split('/')[-3], os.path.basename(f)[:44], e['line'], '->', e['best'], 'revert signature:', back)
print(dict(c))
