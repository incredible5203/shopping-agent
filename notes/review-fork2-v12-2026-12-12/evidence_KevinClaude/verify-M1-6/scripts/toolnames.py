import json, gzip, glob, collections, sys
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
for race, raw in RAWS.items():
    files = sorted(glob.glob(raw + '/feedback/*/*.json.gz'))
    tools = collections.Counter(); argk = collections.defaultdict(collections.Counter)
    for f in files[:300]:
        body = json.load(gzip.open(f))['body']
        for s in body.get('interaction') or []:
            for c in s.get('calls') or []:
                tools[c['tool_name']] += 1
                argk[c['tool_name']][tuple(sorted((c.get('args') or {}).keys()))] += 1
    print(race, len(files))
    for t, n in tools.most_common():
        print('  ', t, n, dict(argk[t].most_common(3)))
