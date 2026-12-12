import gzip, json, sys, collections
START = 'You choose the questions a shopping agent sends to a shopper.'
def opener(p):
    return gzip.open(p, 'rt') if p.endswith('.gz') else open(p)
for path in sys.argv[1:]:
    per = collections.Counter()
    per_ep = collections.defaultdict(list)
    for line in opener(path):
        d = json.loads(line)
        msgs = (d.get('request') or {}).get('messages') or []
        txt = ''.join(m.get('content') if isinstance(m.get('content'), str) else json.dumps(m.get('content')) for m in msgs if m.get('role') == 'user')
        if txt.startswith(START):
            slot = d['episode'].split(':', 1)[0]
            per[(slot, d['model'])] += 1
            # items count
            items = txt.split('\n\nITEMS:\n', 1)[1].split('\n\n', 1)[0].count('\n') + 1 if '\n\nITEMS:\n' in txt else None
            per_ep[d['episode']].append((d['model'], len(txt), items, d.get('status'), round(d.get('cost') or 0, 5)))
    print('==', path)
    for k, v in sorted(per.items()):
        print('  ', k, v)
    for ep, v in sorted(per_ep.items()):
        print('    ', ep[:60], v)
