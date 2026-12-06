"""P01 - Part A compile gate. Real live goals x 3 engines x honest representations of the universal clauses.

Tools use the MOST favourable guessed schema (add with quantity, checkout order, 'Prices are in US cents.' declared)
so the compile verdict is not confounded by the cart/unit gates (those are p04). F0 is the matched control of every
other variant: each variant changes exactly one representation choice of F0.
"""
import sys, time
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import lw

VARIANTS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['F0', 'F1', 'F2', 'C0', 'C1', 'C2', 'Q0', 'S0']
GOALS = sys.argv[2].split(',') if len(sys.argv) > 2 else list(lw.GOALS)
print('P01 compile gate | variants', VARIANTS)
for label, eng in lw.ENGINES:
    print('engine', label, eng)
tally = {}
for g in GOALS:
    query = lw.q(lw.GOALS[g]['task'])
    print(f'\n=== {g} ({lw.GOALS[g]["task"]}) budget: {lw.GOALS[g]["bq"]!r}')
    for v in VARIANTS:
        for label, eng in lw.ENGINES:
            tools = lw.make_tools(search='cents')
            base = lw.contract(g, tools, unit_cents=True)
            c, desc = lw.variant(base, g, label, v, query)
            w = lw.LiveWorld(query, lw.catalogue(g), tools=tools)
            t0 = time.time()
            r = lw.run(eng, w, lw.compiler(c))
            accepted = len(w.calls) > 0 or not any('unresolved' in str(s) and ('contract' in str(s) or 'bounded inference' in str(s)) for s in lw.stops(r))
            tally.setdefault((label, v), [0, 0])
            tally[(label, v)][0] += accepted
            tally[(label, v)][1] += 1
            lw.line(f'{label} {v} compile={"OK" if accepted else "REJECT"}', r, f'({time.time()-t0:.1f}s)')
print('\n=== tally: compile accepted / runs')
for v in VARIANTS:
    print(v, lw.variant(lw.contract(GOALS[0], lw.make_tools(search='cents'), unit_cents=True), GOALS[0], 'subM0', v, lw.q(lw.GOALS[GOALS[0]]['task']))[1], '|',
          ' '.join(f'{label}={tally[(label, v)][0]}/{tally[(label, v)][1]}' for label, _ in lw.ENGINES))
