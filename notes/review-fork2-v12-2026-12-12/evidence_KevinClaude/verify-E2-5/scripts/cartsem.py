"""Infer cart-tool semantics: does a cart call replace the cart or merge into it? Compare with the next cart view."""
import pickle, json, collections
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/eps.pkl','rb'))
CART = {'HoldSelection': ('BasketLinesList', 'ItemNumber', 'NumberNeeded'), 'setToCart': ('orderLines', 'itemCode', 'volume'),
        'selectionAdd': ('newContents', 'itemIdRef', 'itemNumber')}
VIEW = {'MyItemsSummary': ('your_bag', 'id', 'number'), 'bagList': ('basket_lines', 'key', 'qty_total'), 'itemsBag': ('trolley_lines', 'id', 'pieces'),
        'HoldSelection': ('your_bag', 'id', 'number'), 'setToCart': ('basket_lines', 'key', 'qty_total')}
def view_of(c):
    v = VIEW.get(c['tool_name']); o = c.get('observation')
    if not v or not isinstance(o, dict) or v[0] not in o: return None
    return {x[v[1]]: x[v[2]] for x in o[v[0]]}
stats = collections.Counter(); ex = collections.defaultdict(list)
for e in eps:
    calls = [c for s in e['body']['interaction'] for c in s['calls']]
    known = None  # last observed cart
    for i, c in enumerate(calls):
        n = c['tool_name']
        if n in CART:
            k, idk, qk = CART[n]
            lines = {x.get(idk): x.get(qk) for x in (c.get('args') or {}).get(k) or [] if isinstance(x, dict)}
            obs = view_of(c)
            # next view
            nxt = None
            for d in calls[i+1:]:
                if d['tool_name'] in CART: break
                if d['tool_name'] in VIEW:
                    nxt = view_of(d); break
            after = obs if obs is not None else nxt
            if after is None or known is None or not known: 
                if after is not None: known = after
                continue
            replace = {a: q for a, q in lines.items() if q}
            merge = dict(known); merge.update(lines); merge = {a: q for a, q in merge.items() if q}
            addq = dict(known)
            for a, q in lines.items(): addq[a] = (addq.get(a, 0) or 0) + (q or 0)
            addq = {a: q for a, q in addq.items() if q}
            tag = (n, 'replace' if after == replace else '', 'merge' if after == merge else '', 'add' if after == addq else '', 'src=obs' if obs is not None else 'src=next')
            stats[tag] += 1
            if len(ex[tag]) < 2: ex[tag].append((e['agent'], e['task'], i, known, lines, after))
            known = after
        else:
            v = view_of(c)
            if v is not None: known = v
for k, v in sorted(stats.items()): print(k, v)
for k, v in ex.items():
    print(k)
    for x in v: print('   ', x)
