import json, gzip, glob, collections, sys, re
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
CART = re.compile(r'cart|bag|stash|selection|basket|summary|lineup', re.I)
for race, raw in RAWS.items():
    files = sorted(glob.glob(raw + '/feedback/*/*.json.gz'))
    shown = collections.Counter()
    for f in files[:400]:
        body = json.load(gzip.open(f))['body']
        if not body.get('passed'):
            continue
        for s in body.get('interaction') or []:
            for c in s.get('calls') or []:
                t = c['tool_name']
                if CART.search(t) and 'lineup' not in t.lower() and shown[t] < 1:
                    shown[t] += 1
                    print(race, t, json.dumps(c.get('args'))[:200])
                    print('     OBS', json.dumps(c.get('observation'))[:600])
