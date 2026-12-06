import sys, json
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
for name, target in ALL:
    w = h.World([h.product('a', 'Widget A', 30)], QUERY)
    r = run(target, w, compiled(), interpret=lambda q, k, v, target=target: interpreted(target, q, v))
    lens = {}
    for p in r.proxy.requests:
        pur = r.proxy.purpose(p)
        lens.setdefault(pur, []).append((len(p['messages'][0]['content']), sum(len(m['content']) for m in p['messages'])))
    print(name, 'buys=', w.purchases, 'env=', len(w.calls), 'msgs=', len(w.messages), 'requests=', {k: len(v) for k, v in lens.items()}, 'compile(system,total)=', lens.get('compile'), 'max_q_len=', max(map(len, w.messages)) if w.messages else 0)
