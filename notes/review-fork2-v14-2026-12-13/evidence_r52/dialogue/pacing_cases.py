"""After a pacing reply to a question that listed a held point first: what the run did next, per agent."""
import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
for a in ('train', 'sasu_v8', 'Curlew2'):
    c = collections.Counter()
    for r in runs:
        if r['agent'] != a:
            continue
        for i, m in enumerate(r['msgs']):
            if m['cls2'] == 'pacing' and m['props'] and m['props'][0] in r['held2']:
                p = m['props'][0]
                nxt = r['msgs'][i + 1] if i + 1 < len(r['msgs']) else None
                if nxt is None:
                    k = 'no message left'
                elif not nxt['props']:
                    k = 'next is a non-property message'
                elif nxt['props'][0] == p:
                    k = 'next re-asks it alone -> ' + nxt['cls2'] + (' (heard)' if p in nxt['named2'] else '')
                else:
                    k = 'next asks something else'
                c[k] += 1
                if a == 'train' and p not in r['heard2']:
                    print(f"   train miss: {r['world'][:6]} {r['task']} {r['validator'][:6]} m{i + 1}/{len(r['msgs'])} {m['props']} -> next {nxt['props'] if nxt else None} {nxt['text'][:70] if nxt and not nxt['props'] else ''} {nxt['cls2'] if nxt else ''}")
    print(a, dict(c))
