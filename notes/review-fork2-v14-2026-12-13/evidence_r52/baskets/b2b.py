"""List back-to-back cart writes and cart changes immediately before a buy for train / sasu_v8 in w-8e8a and
w-0a1d (whole-cart worlds), with the calls around them. Usage: python3 -I -B b2b.py runs52.pkl"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
D, runs, by, tasks = C.load(sys.argv[1])
cat = D['cat']
for r in sorted(runs, key=lambda r: (r['family'], r['task'], r['agent'])):
    if r['agent'] not in ('train', 'sasu_v8') or r['family'][:6] not in ('w-8e8a', 'w-0a1d'):
        continue
    ev = r['events']
    T = tasks[r['task']]
    cur, last = {}, None
    for i, e in enumerate(ev):
        if e[2] == 'view' and e[5] is not None:
            cur = dict(e[5]); continue
        if e[2] != 'cart' or e[5] is None:
            continue
        nxt = ev[i + 1] if i + 1 < len(ev) else None
        b2b = last is not None and e[0] == last + 1
        prebuy = set(e[5]) != set(cur) and nxt is not None and nxt[2] == 'end' and C.is_buy(nxt)
        if b2b or prebuy:
            ctx = ' | '.join(f"{x[0]}:{x[1]}" for x in ev[max(0, i - 3):i + 2])
            print(f"{r['family'][:6]} {'several' if T['shape'] > 1 else 'one' if T['shape'] == 1 else 'nonepass'} {r['task']} {r['agent']:8s} {r['validator'][:6]} {'PASS' if r['passed'] else 'fail'} step {e[0]} {'B2B' if b2b else ''} {'PREBUY' if prebuy else ''} from {sorted(cur)} to {sorted(e[5])} acc_in_new {sorted(set(e[5]) & T['accepted'])} || {ctx}")
        last = e[0]
        cur = dict(e[5])
