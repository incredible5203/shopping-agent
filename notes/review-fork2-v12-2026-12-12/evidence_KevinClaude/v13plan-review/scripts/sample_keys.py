"""Sample observation dict keys that sit next to listing ids, per race and world family."""
import collections, glob, gzip, json, re, sys
PID = re.compile(r'^p-[0-9a-f]{12}$')
def walk(o, out):
    if isinstance(o, dict):
        if any(isinstance(v, str) and PID.match(v) for v in o.values()):
            out.append(tuple(sorted(o.keys())))
        for v in o.values(): walk(v, out)
    elif isinstance(o, list):
        for v in o: walk(v, out)
for raw in sys.argv[1:]:
    files = sorted(glob.glob(raw + '/feedback/*/*.json.gz'))[:400]
    fam = collections.defaultdict(collections.Counter)
    for f in files:
        b = json.load(gzip.open(f))['body']
        keys = []
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                walk(c.get('observation'), keys)
        for k in keys: fam[b.get('family')][k] += 1
    print('==', raw)
    for fm, c in fam.items():
        print('  family', fm)
        for k, n in c.most_common(4): print('     ', n, k)
