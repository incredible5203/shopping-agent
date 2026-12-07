"""Paging/read loops: the same read action (name+args) with the same observation >= 3 times in one episode (current candidates)."""
import sys, json, collections
sys.path.insert(0, '.')
import hs_common as H
fam = json.load(open(H.SCR + '/hist-family.json'))
idxs = sorted(int(k.split('::')[1]) for k, v in fam.items() if v in ('SINGLE', 'CROSS'))
hits = collections.Counter(); ex = []
for idx in idxs:
    for side in ('control', 'current'):
        try:
            eps = H.trace(side, idx)['episodes']
        except Exception:
            continue
        for n, e in enumerate(eps):
            seq = e.get('env_sequence') or []
            c = collections.Counter((s[0], json.dumps(s[1], sort_keys=True), s[2]) for s in seq
                                    if not any(m in s[0].lower() for m in ('put', 'add', 'take', 'remove', 'drop', 'hold', 'trolley_line', 'basket', 'cart', 'trolley', 'contact', 'message')))
            if c and max(c.values()) >= 3:
                k = max(c, key=c.get)
                hits[(idx, side, e['candidate']['identity'][-24:])] += 1
                ex.append((idx, side, n, e['candidate']['identity'], e['env_steps'], k[0], k[1][:80], c[k]))
    H.trace.cache_clear()
for k, v in sorted(hits.items()): print(k, v)
for x in ex[:40]: print(x)
