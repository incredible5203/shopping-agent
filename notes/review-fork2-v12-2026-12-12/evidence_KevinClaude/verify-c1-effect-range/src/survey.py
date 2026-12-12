import json, gzip, os, sys, collections
raw = sys.argv[1]
fb = os.path.join(raw, 'feedback')
tools = collections.Counter()
argkeys = collections.defaultdict(collections.Counter)
n = 0
for sub in sorted(os.listdir(fb)):
    for f in os.listdir(os.path.join(fb, sub)):
        p = json.load(gzip.open(os.path.join(fb, sub, f)))
        b = p['body']
        n += 1
        for st in b['interaction'] or []:
            for c in st['calls']:
                tools[c['tool_name']] += 1
                argkeys[c['tool_name']][tuple(sorted((c['args'] or {}).keys()))] += 1
        if n > 600: break
    if n > 600: break
print(n)
for t, k in tools.most_common():
    print(t, k, dict(argkeys[t]))
