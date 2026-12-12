import sys, os, pickle, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mybuild import Builder, gate
from carts import final_cart
B = Builder('v8'); m = B.m
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/my_eps51.pkl', 'rb'))
for e in eps:
    if e['task'] == 't-b4bce4585f' and e['agent'] == 'train' and e['run'] == 1:
        calls = [c for s in e['body']['interaction'] for c in (s.get('calls') or [])]
        cart, k = final_cart(calls, 51)
        print('cart', cart, 'k', k)
        ep0 = B.build(51, calls, k, [])
        ck = ep0.category_key()
        labels = {}
        for i, q in cart.items():
            labels.setdefault(str((ep0.rows.get(i) or {}).get(ck) or ''), q)
        print('labels', labels)
        for wording in ['color: platinum plated silver', 'metal colour: platinum plated silver', 'metal color: platinum plated silver', 'colour: platinum plated silver', 'color: platinum-plated sterling silver']:
            items = [(lab, q, [wording] if lab.lower() == 'rings' else []) for lab, q in labels.items()]
            ep = B.build(51, calls, k, items)
            n = [i for i, (lab, q, mu) in enumerate(items, 1) if lab.lower() == 'rings'][0]
            read = [i for i in ep.named_ids(n) if i in ep.full]
            prop = wording.split(':')[0]
            stating = [i for i in read if any(m._names(m._spelled(prop), m._spelled(kk)) for kk in set(ep.full[i]) | set(m._fact_block(ep.full[i]) or {}))]
            print(repr(wording), 'gate', gate(ep, 'p-05e6b9964d79'), '| read', read, 'stating', stating)
            for i in read:
                print('      ', i, json.dumps(m._fact_block(ep.full[i]))[:200])
            break_after = False
