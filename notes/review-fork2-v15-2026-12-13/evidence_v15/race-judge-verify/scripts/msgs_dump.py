import sys, collections, re
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/v15wf/race-judge-verify/scripts")
from vload import load
from basic import CART, budgets, nmsg, first_cart

race = int(sys.argv[1]); agent = sys.argv[2]
runs = load(race)
B = budgets(runs)
rs = sorted([r for r in runs if r['agent'] == agent], key=lambda r: (r['world'], r['task'], r['val']))
for r in rs:
    fc = first_cart(r)
    ms = [(s['i'], s['msg'], s['reply']) for s in r['steps'] if s['msg'] is not None]
    print(f"## {r['task']} {r['world'][:6]} {r['val'][:6]} pass={r['passed']} steps={len(r['steps'])} msgs={len(ms)}/{B[r['world']]} first_cart={fc} term={r.get('term')}")
    for i, m, rep in ms:
        tag = 'PRE' if (fc is None or i < fc) else 'POST'
        print(f"   s{i} {tag} Q: {str(m)[:260]}")
        print(f"        A: {str(rep)[:200]}")
