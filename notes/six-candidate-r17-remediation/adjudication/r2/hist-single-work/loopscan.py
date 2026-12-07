"""Scan every traced episode of the SINGLE/CROSS family invocations for repeated identical
(action, args, observation) triples (paging/cart loops). Output: loopscan.json"""
import sys, json, collections, os
sys.path.insert(0, '.')
import hs_common as H
fam = json.load(open(H.SCR + '/hist-family.json'))
idxs = sorted(int(k.split('::')[1]) for k, v in fam.items() if v in ('SINGLE', 'CROSS'))
READ = ('find', 'search', 'lookup', 'list', 'browse', 'page', 'catalog', 'query', 'goods', 'items')
out = []
for idx in idxs:
    for side in ('control', 'current'):
        p = f"{H.RUN}/{side}/{idx:04d}.trace.json.gz"
        if not os.path.exists(p):
            continue
        try:
            eps = H.trace(side, idx)['episodes']
        except Exception as ex:
            continue
        for n, e in enumerate(eps):
            seq = e.get('env_sequence') or []
            c = collections.Counter((s[0], json.dumps(s[1], sort_keys=True), s[2]) for s in seq)
            if not c:
                continue
            (key, cnt) = c.most_common(1)[0]
            if cnt >= 4:
                ordered = bool((e.get('world') or {}).get('orders')) or bool(e.get('terminal_calls'))
                out.append(dict(inv=idx, side=side, ep=n, ident=e['candidate']['identity'], file=e['candidate']['file'], steps=e.get('env_steps'),
                                top=[key[0], key[1][:120], key[2][:8]], count=cnt, distinct=len(c), ordered=ordered,
                                kind='read' if any(w in key[0].lower() for w in READ) else 'other'))
    H.trace.cache_clear()
json.dump(out, open('loopscan.json', 'w'), indent=0)
cur = [r for r in out if r['side'] == 'current']
print(len(out), len(cur))
