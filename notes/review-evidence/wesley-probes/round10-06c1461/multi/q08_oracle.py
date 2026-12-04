"""Q08: randomized differential test of the joint basket optimizers through run_episode, against brute force.
Exhaustive catalogue (scope complete), 2-3 logical items (kinds may repeat -> shared SKUs), 3-6 offers per kind,
random prices, sellers, integer/boolean stock, optional same-seller requirement, optional fixed voucher with threshold,
budget. Objectives: @payable_total basket min (shortcut path when no voucher) and 'none' (feasibility).
Verdicts: OPT (cost equals brute-force minimum), NONOPT (feasible but dearer), INFEASIBLE-BUY, NO-FINISH (a feasible
basket exists), OK-NONE (nothing feasible and nothing bought). Usage: python q08_oracle.py [seeds] [first_seed]."""
import itertools
import random
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *

KINDS = ['widget', 'gadget', 'gizmo']


def make_case(seed):
    rnd = random.Random(seed)
    big = os.environ.get('Q08_BIG') == '1'
    n_items = rnd.choice([3, 4]) if big else rnd.choice([2, 2, 3])
    kinds = [rnd.choice(KINDS[:2]) if rnd.random() < 0.3 else KINDS[i % len(KINDS)] for i in range(n_items)]
    products, pid = [], 0
    for kind in sorted(set(kinds)):
        for _ in range(rnd.randint(6, 12) if big else rnd.randint(3, 6)):
            pid += 1
            stock = rnd.choice([True, True, True, 1, 2, False])
            products.append(product(f'p{pid}', f'{kind.title()} {pid}', rnd.randint(5, 60), category=kind, stock=stock, seller=rnd.choice('STU')))
    items = []
    for i, kind in enumerate(kinds):
        items.append({'key': f'i{i}', 'kind': kind, 'quote': kind, 'quantity': rnd.choice([1, 1, 1, 2]), 'generic': False})
    same_seller = rnd.random() < 0.3
    voucher = {'kind': 'fixed', 'discount': rnd.choice([5, 10, 20]), 'threshold': rnd.choice([40, 60, 80]), 'unit': 'credits', 'same_seller': False,
               'strict_threshold': False, 'must_apply': False} if rnd.random() < 0.3 else None
    budget = rnd.randint(100, 400) if big else rnd.randint(50, 200)
    objective = rnd.choice(['total', 'total', 'none'])
    return products, items, same_seller, voucher, budget, objective


def brute(products, items, same_seller, voucher, budget):
    domains = [[p for p in products if p['category'] == it['kind']] for it in items]
    best = None
    feasible = []
    for combo in itertools.product(*domains):
        demand = {}
        for p, it in zip(combo, items):
            demand[p['product_id']] = demand.get(p['product_id'], 0) + it['quantity']
        ok = True
        for p in combo:
            s = p['in_stock']
            if s is False or (type(s) is int and s < demand[p['product_id']]):
                ok = False
        if same_seller and len({p['seller'] for p in combo}) > 1:
            ok = False
        total = sum(p['price'] * it['quantity'] for p, it in zip(combo, items))
        if voucher and total >= voucher['threshold']:
            total -= min(total, voucher['discount'])
        if total > budget:
            ok = False
        if ok:
            feasible.append((total, combo))
            if best is None or total < best:
                best = total
    return best, feasible


def basket_cost(lines, products, items, voucher):
    total = 0
    for line in lines:
        p = next(p for p in products if p['product_id'] == line['product_id'])
        total += p['price'] * line['quantity']
    if voucher and total >= voucher['threshold']:
        total -= min(total, voucher['discount'])
    return total


def relate_by_category(context, world):
    obs = context['observation']
    src = str(context['source'])
    if not isinstance(obs, dict) or 'product_id' not in obs:
        return {'meanings': [], 'values': [], 'bindings': []}
    return {'meanings': [{'item': k, 'id': obs['product_id'], 'sku': '', 'member': obs['category'] == it['kind'], 'source': src, 'quote': obs['category']}
                         for k, it in context['items'].items()], 'values': [], 'bindings': []}


def run_case(agent, seed):
    products, items, same_seller, voucher, budget, objective = make_case(seed)
    vq = f" A {voucher['discount']} credit voucher applies to orders of at least {voucher['threshold']} credits." if voucher else ''
    sq = ' All from the same seller.' if same_seller else ''
    wanted = ', '.join(f"{it['quantity']} {it['kind']}" for it in items)
    query = f"Buy {wanted} with the lowest total within {budget} credits.{sq}{vq}"
    obj = {'mode': 'lexicographic', 'scope': 'basket', 'criteria': [{'field': '@payable_total', 'direction': 'min'}], 'quote': 'the lowest total'} if objective == 'total' else None
    extra = {}
    if voucher:
        extra['voucher'] = {**voucher, 'quote': vq.strip()[2:].rstrip('.')}
    c = contract(items=items, budget={'value': budget, 'unit': 'credits', 'quote': f'{budget} credits'}, objective=obj, exhaustive=True, lines_buy=True,
                 same_seller={'value': True, 'quote': 'All from the same seller'} if same_seller else None, extra=extra,
                 searches=[(it['key'], it['kind']) for it in items])
    seen = set()
    c['actions'] = [a for a in c['actions'] if a['role'] != 'search' or (a['args']['query'] not in seen and not seen.add(a['args']['query']))]
    w = World(products, query, tools=plain_tools(lines_buy=True), max_steps=int(os.environ.get('Q08_STEPS', '60')), exhaustive=True)
    r = run(agent, w, c, relate=relate_by_category, fake_clock=True, tick=0.0005)
    best, feasible = brute(products, items, same_seller, voucher, budget)
    bought = w.purchases[0]['lines'] if w.purchases and 'lines' in w.purchases[0] else None
    if bought is None:
        verdict = 'NO-FINISH' if best is not None else 'OK-NONE'
    else:
        got = Counter()
        for l in bought:
            got[l['product_id']] += l['quantity']
        def demand(combo):
            d = Counter()
            for p, it in zip(combo, items):
                d[p['product_id']] += it['quantity']
            return d
        match = [t for t, combo in feasible if demand(combo) == got]
        if not match:
            verdict = 'INFEASIBLE-BUY'
        else:
            cost = basket_cost(bought, products, items, voucher)
            verdict = 'OPT' if objective == 'none' or cost == best else f'NONOPT({cost}>{best})'
    return r, verdict, objective, voucher is not None, same_seller, len(items)


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    for agent in AGENTS:
        tally = Counter()
        cpu = 0.0
        for seed in range(first, first + n):
            r, verdict, objective, has_v, ss, k = run_case(agent, seed)
            cpu += r.cpu
            tally[verdict.split('(')[0]] += 1
            if verdict not in ('OPT', 'OK-NONE'):
                line(f'Q08 seed={seed} obj={objective} voucher={has_v} same_seller={ss} items={k}', r, f'-> {verdict}')
        print(f'{tag(agent)} Q08 SUMMARY seeds={first}..{first + n - 1} {dict(tally)} total_cpu={cpu:.1f}s', flush=True)
