import json, gzip, os, sys, collections
raw = sys.argv[1]
cnt = collections.Counter()
argk = collections.defaultdict(collections.Counter)
obsk = collections.defaultdict(collections.Counter)
files = []
for root, _, fs in os.walk(os.path.join(raw, 'feedback')):
    for f in fs:
        if f.endswith('.json.gz'):
            files.append(os.path.join(root, f))
for p in files[:400]:
    b = json.load(gzip.open(p))['body']
    for st in b['interaction']:
        for c in st['calls']:
            cnt[c['tool_name']] += 1
            for k in (c.get('args') or {}):
                argk[c['tool_name']][k] += 1
            o = c.get('observation')
            if isinstance(o, dict):
                for k in o:
                    obsk[c['tool_name']][k] += 1
for t, n in cnt.most_common():
    print(t, n, dict(argk[t].most_common(6)), '| obs:', dict(obsk[t].most_common(6)))
