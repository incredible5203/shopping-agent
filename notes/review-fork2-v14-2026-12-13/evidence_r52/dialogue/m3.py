import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
def fmt(r):
    parts = []
    for m in r['msgs']:
        ps = ','.join(('*' if p in r['known2'] else '') + p for p in m['props']) if m['props'] else '<' + m['text'][:30] + '>'
        parts.append(f"[{ps}]({(m['ikey'] or '-')[:8]})->{m['cls2'][:4]}{'/' + ','.join(sorted(m['named2'])) if m['named2'] else ''}")
    return '  '.join(parts)
for t, g in sorted(by.items()):
    if not g[0]['world'].startswith(sys.argv[2]):
        continue
    S = [r for r in g if r['agent'] == 'sasu_v8']
    T = [r for r in g if r['agent'] == 'train']
    def m3k(r):
        return len(r['msgs']) > 2 and r['msgs'][2]['props'] and r['msgs'][2]['props'][0] in r['known2']
    if any(m3k(r) for r in S + T):
        print(f"== {t} {g[0]['shape']} held={sorted(g[0]['held2'])}")
        for r in sorted(T + S, key=lambda r: (r['agent'], r['validator'])):
            print(f"   {r['agent'][:5]} {r['validator'][:6]} {'P' if r['passed'] else '.'} m3known={'Y' if m3k(r) else '-'} {fmt(r)}")
