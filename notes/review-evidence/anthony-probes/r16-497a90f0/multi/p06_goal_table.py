"""P06 - goals x engines outcome table (one row per goal) under four honest configurations:
  best   : exact live result keys, quantity add, checkout, 'Prices are in US cents.' declared, flat complete:true contract
  plain  : as best, but no price-unit text anywhere (the released rows carry no currency field)
  honestF1: as best, but the step-limit sentence is listed in unresolved with complete:false (no M0 slot for it)
  keysG  : as best, but result keys guessed at compile time (TF6-style), honest record_binding repairs at run time
Cell = outcome/steps/msgs/compiles."""
import sys, copy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import lw


def guessed(c):
    c = copy.deepcopy(c)
    s = next(a for a in c['actions'] if a['role'] == 'search')
    s['records'] = {'rows': ['results'], 'id': ['product_id'], 'title': ['title'], 'price': ['price'], 'stock': ['in_stock'],
                    'unit_literal': 'US cents', 'unit_quote': 'Prices are in US cents.'}
    d = next(a for a in c['actions'] if a['role'] == 'detail')
    d['records'] = {'rows': [], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'price': ['price'], 'stock': ['in_stock'],
                    'unit_literal': 'US cents', 'unit_quote': 'Prices are in US cents.'}
    return c


CONFIGS = ['best', 'plain', 'honestF1', 'keysG']
print('goal | config | ' + ' | '.join(l for l, _ in lw.ENGINES))
diff = 0
for g in lw.GOALS:
    query = lw.q(lw.GOALS[g]['task'])
    for cfg in CONFIGS:
        cells = []
        for label, eng in lw.ENGINES:
            tools = lw.make_tools(search='plain' if cfg == 'plain' else 'cents')
            c = lw.contract(g, tools, unit_cents=(cfg != 'plain'))
            if cfg == 'honestF1':
                c, _ = lw.variant(c, g, label, 'F1', query)
            if cfg == 'keysG':
                c = guessed(c)
            w = lw.LiveWorld(query, lw.catalogue(g), tools=tools)
            r = lw.run(eng, w, lw.compiler(c))
            st = lw.stops(r)
            cells.append(f"{lw.outcome(w)}/{len(w.calls)}st/{len(w.messages)}m/{lw.compiles(r)}c {('['+str(st[-1])[:48]+']') if st and not w.orders else ''}")
        if cells[0] != cells[1]:
            diff += 1
        print(f'{g} | {cfg} | ' + ' | '.join(cells))
print('rows where submitted M0 != current M0:', diff)
