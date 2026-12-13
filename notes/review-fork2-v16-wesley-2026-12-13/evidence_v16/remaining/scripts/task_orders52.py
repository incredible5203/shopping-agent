"""Race 52: the final cart of every run of the given tasks (whole field), with pass/fail, to see what the passing
orders bought and at what price. Usage: python3 -I -B task_orders52.py RUNS52_PKL TASK[,TASK]"""
import pickle, sys, collections
d = pickle.load(open(sys.argv[1], 'rb'))
tasks = sys.argv[2].split(',')
price, title = d['price'], d['title']
for t in tasks:
    c = collections.Counter()
    for r in d['runs']:
        if r['task'] != t:
            continue
        carts = [e[5] for e in r['events'] if e[2] in ('cart', 'view') and e[5] is not None]
        final = tuple(sorted(carts[-1].items())) if carts else ()
        c[(final, r['passed'], r['category'])] += 1
    print('==', t)
    for (final, ok, cat), n in sorted(c.items(), key=lambda kv: -kv[1]):
        print(f'   {n:3}  pass={int(ok)} {cat or "":28} ' + '; '.join(f'{p} x{q} @{price.get(p)} {str(title.get(p))[:50]}' for p, q in final))
