"""Detail for choice failures: final lines vs accepted listings with title/price, what was opened, cart sequence.
Usage: python3 -I -B choice_cases.py runs52.pkl TASK [TASK...]"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
D, runs, by, tasks = C.load(sys.argv[1])
cat, title, price = D['cat'], D['title'], D['price']
for t in sys.argv[2:]:
    T = tasks[t]
    acc = collections.Counter(p for o in T['orders'] for p in o)
    print(f'===== {t} shape {T["shape"]} pass {T["npass"]}/{T["n"]}')
    for p, n in sorted(acc.items(), key=lambda kv: (cat.get(kv[0]), -kv[1])):
        print(f'   ACCEPTED x{n:2d} {cat.get(p)[:20]:20s} {p} {price.get(p)} {title.get(p, "")[:90]}')
    for r in by[t]:
        if r['agent'] not in ('train', 'sasu_v8'):
            continue
        print(f"-- {r['agent']} {r['validator'][:6]} {'PASS' if r['passed'] else 'fail'} {r['category']} steps {r['steps']}")
        for p in r['final']:
            print(f"     final {cat.get(p, '?')[:20]:20s} {p} x{r['final'][p]} {'ACC' if p in acc else '   '} {price.get(p)} {title.get(p, '')[:80]}")
        for c in sorted({cat.get(p) for p in acc}):
            a = {p for p in acc if cat.get(p) == c}
            op = [p for p in r['opened'] if cat.get(p) == c]
            print(f"     {c[:20]:20s} accepted opened {sorted(a & r['opened'])} shown {len(a & r['seen'])}/{len(a)}; opened in category {len(op)}")
        for s, cart, kind in C.carts(r):
            print(f'     cart@{s} {kind} {cart}')
