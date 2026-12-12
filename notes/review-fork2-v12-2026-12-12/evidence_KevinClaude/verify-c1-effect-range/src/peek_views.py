import json, gzip, os, sys, collections
raw = sys.argv[1]
fb = os.path.join(raw, 'feedback')
seen = collections.Counter(); shown = collections.Counter()
n = 0
for sub in sorted(os.listdir(fb)):
    for f in os.listdir(os.path.join(fb, sub)):
        b = json.load(gzip.open(os.path.join(fb, sub, f)))['body']
        n += 1
        for st in b['interaction'] or []:
            for c in st['calls']:
                if not (c['args'] or {}):
                    seen[c['tool_name']] += 1
                    if shown[c['tool_name']] < 2:
                        shown[c['tool_name']] += 1
                        print(c['tool_name'], json.dumps(c['observation'])[:600])
        if n > 300: break
    if n > 300: break
print(seen)
