"""Sanity checks: (1) does a cart view agree with the cart reconstructed from the last cart write before it?
(2) observable_issues sample. Usage: check_cart.py runs52.pkl"""
import pickle, sys, collections, json
D = pickle.load(open(sys.argv[1], 'rb'))
agree = collections.Counter()
ex = []
for r in D['runs']:
    cur = None
    for e in r['events']:
        step, tool, kind, aids, oids, cart, err = e[:7]
        if kind == 'cart' and cart is not None:
            cur = cart
        elif kind == 'view' and cart is not None:
            if cur is not None:
                ok = cur == cart
                agree[(r['family'], ok)] += 1
                if not ok and len(ex) < 5:
                    ex.append((r['family'], r['agent'], r['eid'], step, cur, cart))
            cur = cart
print(dict(agree))
for x in ex: print(x)
iss = collections.Counter()
for r in D['runs']:
    for i in r['issues'] or []:
        iss[json.dumps(i)[:150]] += 1
for k, v in iss.most_common(15): print(v, k)
