"""Q09: per-seed CPU and verdict for big oracle worlds (Q08_BIG=1 recommended). Usage: python q09_cpu_slice.py first n"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *
import q08_oracle as O
first, n = int(sys.argv[1]), int(sys.argv[2])
for agent in AGENTS:
    for seed in range(first, first + n):
        products, items, ss, v, budget, objective = O.make_case(seed)
        r, verdict, objective, has_v, ss, k = O.run_case(agent, seed)
        offers = Counter(p['category'] for p in products)
        print(f'{tag(agent)} Q09 seed={seed} items={k} offers={dict(offers)} obj={objective} voucher={has_v} same_seller={ss} steps={len(r.world.calls)} cpu={r.cpu:.2f}s stop={stops(r)[-1:]} -> {verdict}', flush=True)
