import json, gzip, glob, collections, re
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
PID = re.compile(r'^p-[0-9a-f]{12}$')
for race, raw in RAWS.items():
    keys = collections.defaultdict(collections.Counter)
    ex = {}
    for f in sorted(glob.glob(raw + '/feedback/*/*.json.gz'))[:600]:
        body = json.load(gzip.open(f))['body']
        fam = body.get('family')
        def walk(o):
            if isinstance(o, dict):
                if any(isinstance(v, str) and PID.match(v) for v in o.values()):
                    for k, v in o.items():
                        if isinstance(v, str) and 3 < len(v) < 60 and not PID.match(v):
                            keys[fam][k] += 1
                            ex.setdefault((fam, k), v)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        for s in body.get('interaction') or []:
            for c in s.get('calls') or []:
                walk(c.get('observation'))
    for fam, c in keys.items():
        print(race, fam, [(k, n, ex[(fam, k)][:40]) for k, n in c.most_common(12)])
