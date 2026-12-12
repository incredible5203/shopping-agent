import json, gzip, os, sys, collections
raw = sys.argv[1]
want = set(sys.argv[2].split(','))
files = []
for root, _, fs in os.walk(os.path.join(raw, 'feedback')):
    for f in fs:
        if f.endswith('.json.gz'):
            files.append(os.path.join(root, f))
seen = collections.Counter()
for p in files:
    b = json.load(gzip.open(p))['body']
    for st in b['interaction']:
        for c in st['calls']:
            t = c['tool_name']
            if t in want and seen[t] < 2:
                seen[t] += 1
                print(t, 'ARGS', json.dumps(c.get('args'))[:300])
                print('   OBS', json.dumps(c.get('observation'))[:400])
    if all(seen[t] >= 2 for t in want):
        break
