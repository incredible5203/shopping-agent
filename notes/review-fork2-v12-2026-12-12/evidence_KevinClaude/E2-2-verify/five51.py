import sys, os, pickle, collections, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mybuild import Builder, gate
from carts import final_cart
B = Builder('v12'); m = B.m
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/my_eps51.pkl', 'rb'))
# my own RS1 for the five tasks, read off the shopper replies (replies5.txt)
NEEDS = {
    't-b6ef554be8': {'formal': ['strap material: leather', 'water resistance: no waterproof']},
    't-5f773bdbce': {"women's boots": ['style: short-shaft boots'], 'workwear & suits': ['pants length: ankle']},
    't-7607b7ee0e': {'food containers': ['pack type: large serve', 'material: bamboo']},
    't-b4bce4585f': {'rings': ['color: platinum plated silver'], 'workwear & suits': ['fit: slim']},
    't-fd9aca7269': {'workwear & suits': ['fit: loose']},
}
TARGET = {'t-b6ef554be8': 'p-19dae71db5d1', 't-5f773bdbce': 'p-f9bbc08fd2ba', 't-7607b7ee0e': 'p-6c8849af281c', 't-b4bce4585f': 'p-05e6b9964d79', 't-fd9aca7269': 'p-a70ffae8c3e9'}
tot = collections.Counter()
for t in NEEDS:
    rows = []
    for e in eps:
        b = e['body']
        if e['task'] != t or not (b['passed'] and b['termination_code'] == 'placed_order'):
            continue
        calls = [c for s in b['interaction'] for c in (s.get('calls') or [])]
        cart, k = final_cart(calls, 51)
        # labels of cart lines: build once without needs to read the labels
        ep0 = B.build(51, calls, k, [])
        ck = ep0.category_key()
        labels = {}
        for i, q in cart.items():
            lab = str((ep0.rows.get(i) or {}).get(ck) or '')
            labels.setdefault(lab, q)
        items = [(lab, q, NEEDS[t].get(lab.lower(), [])) for lab, q in labels.items()]
        ep = B.build(51, calls, k, items)
        res = {}
        for line in cart:
            held, reasons, owners, settled = gate(ep, line)
            res[line] = (held, reasons, owners)
        tl = TARGET[t]
        rows.append((e['agent'], e['run'], tl in cart, res.get(tl)))
        for line, (held, reasons, owners) in res.items():
            if held is True:
                tot[(t, line)] += 1
    has = [r for r in rows if r[2]]
    print(t, 'accepted eps', len(rows), 'with target', len(has), 'held(target)', sum(1 for r in has if r[3][0] is True))
    for r in has:
        print('    ', r[0], r[1], r[3])
print('held line-episodes', sum(tot.values()), dict(tot))
