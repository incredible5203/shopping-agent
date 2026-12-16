"""Offline v22 basket enumeration fixtures and reference comparison.

Run with `python3 -I -B forks/fork_2/checks/v22_basket.py AGENT`.
Use `--baseline` for historical agents so unbounded searches are not run.
"""

import argparse
import itertools
import json
import random
import runpy
import time
import tracemalloc
from collections import Counter
from pathlib import Path
from types import SimpleNamespace


NODE_LIMIT = 50_000
SECOND_LIMIT = 1.0
MEMORY_LIMIT = 64 * 1024 * 1024
EPSILON = 1e-9
FORK = Path(__file__).resolve().parents[1]


class Basket:
    def __init__(self, pools, prices, *, quantities=None, owned=None, cap=None, each=False,
                 distinct=False, refused=(), refused_total=float('inf'), stated_limit=None,
                 steps=35):
        self.pools = pools
        self.prices = prices
        self.owned = dict(owned or {})
        self.items = [SimpleNamespace(qty=qty) for qty in (quantities or [1] * len(pools))]
        self.budget = cap
        self.brief = {'budget_scope': 'each' if each else 'total'}
        self.request = 'Buy different listings for the items.' if distinct else 'Buy the items.'
        self.refused_orders = refused
        self.refused_total = refused_total
        self.stated_limit = stated_limit
        self.spending_limits = {}
        self.steps = steps
        self.limits = SimpleNamespace(gate_steps=5, task_seconds=120)
        self.process = []
        self.trace = []

    def price_of(self, listing):
        return self.prices[listing]

    def line_items(self):
        return self.owned

    def proven_candidates(self, number, _):
        return self.pools[number - 1]

    def left(self):
        return self.steps

    def tail(self):
        return 1

    def clock(self):
        return 0


def reference(basket):
    if not basket.pools or any(not pool for pool in basket.pools):
        return None
    held = tuple(next((name for name in pool if basket.owned.get(name) == number), pool[0])
                 for number, pool in enumerate(basket.pools, 1))
    width = 5 if len(basket.pools) <= 6 else 3
    pools = [tuple(dict.fromkeys((*pool[:width], fallback)))
             for pool, fallback in zip(basket.pools, held)]
    qty = [item.qty for item in basket.items]
    valid = []
    for combo in itertools.product(*pools):
        shared = len(set(combo)) < len(combo)
        if shared and 'different' in basket.request:
            continue
        counts = Counter()
        for listing, count in zip(combo, qty):
            counts[listing] += count
        charged = sum(basket.prices[listing] * count for listing, count in counts.items())
        if basket.budget is not None and basket.brief['budget_scope'] == 'total':
            if charged > basket.budget + EPSILON:
                continue
        if basket.stated_limit is not None and charged > basket.stated_limit + EPSILON:
            continue
        if charged >= basket.refused_total - EPSILON or tuple(sorted(counts.items())) in basket.refused_orders:
            continue
        sort_cost = sum(basket.prices[listing] * count for listing, count in zip(combo, qty))
        valid.append(((shared, combo != held, sort_cost, combo), dict(counts)))
    return min(valid)[1] if valid else None


def small_cases():
    yield 'L1 held precedes cheaper choices', Basket([['a', 'b'], ['c', 'd']],
        {'a': 1, 'b': 3, 'c': 1, 'd': 3}, owned={'b': 1, 'd': 2})
    yield 'L2 distinct precedes shared held choices', Basket([['a', 'b'], ['a', 'c']],
        {'a': 1, 'b': 3, 'c': 3}, owned={'a': 1}, quantities=[2, 1])
    yield 'L3 equal cost uses listing tuple order', Basket([['a', 'b'], ['c', 'd']],
        {'a': 1, 'b': 2, 'c': 1, 'd': 2}, refused={(('a', 1), ('c', 1))})
    yield 'L4 explicit distinct requirement rules out sharing', Basket([['a'], ['a']], {'a': 1}, distinct=True)
    yield 'L5 shared quantities are aggregated', Basket([['a'], ['a']], {'a': 1.25}, quantities=[2, 3], cap=6.25)
    yield 'L6 no candidates', Basket([['a'], []], {'a': 1})
    yield 'L7 existing per-item scope', Basket([['a'], ['b']], {'a': 3, 'b': 2}, cap=3, each=True)
    yield 'L8 stated limit still applies in per-item scope', Basket([['a'], ['b']],
        {'a': 3, 'b': 2}, cap=3, each=True, stated_limit=4)

    randomizer = random.Random(72)
    for case in range(72):
        prices = {listing: randomizer.choice([0.75, 1, 1.25, 2.50, 3]) for listing in 'abcdef'}
        pools = [randomizer.sample(list(prices), randomizer.randint(1, len(prices)))
                 for _ in range(randomizer.randint(1, 4))]
        owned = {listing: randomizer.randrange(1, len(pools) + 1) for listing in prices
                 if randomizer.randrange(2)}
        refused = {tuple(sorted(Counter(randomizer.choice(pool) for pool in pools).items()))}
        yield f'L9 seeded exhaustive comparison {case + 1}', Basket(
            pools, prices, quantities=[randomizer.randint(1, 2) for _ in pools], owned=owned,
            cap=randomizer.choice([None, 3, 5, 10]), each=bool(case % 2), distinct=bool(case % 3),
            refused=refused, stated_limit=randomizer.choice([None, 5, 10]))


class RefusedCombinations:
    """Make a synthetic infeasible leaf check without storing millions of rows."""

    def __contains__(self, _):
        return True


def large_basket(*, exhaustion=False, steps=35):
    pools = [[f'{item:02}-{rank}' for rank in range(4)] for item in range(11)]
    prices = {listing: 1 + rank for pool in pools for rank, listing in enumerate(pool)}
    owned = {pool[-1]: item for item, pool in enumerate(pools, 1)}
    return Basket(pools, prices, owned=owned, cap=None if exhaustion else 11,
                  refused=RefusedCombinations() if exhaustion else (), steps=steps)


def measure(method, make_basket):
    basket = make_basket()
    start = time.perf_counter()
    result = method(basket)
    duration = time.perf_counter() - start

    memory_basket = make_basket()
    tracemalloc.start()
    try:
        memory_result = method(memory_basket)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return result, basket.trace, duration, memory_result, peak


def run_bounds(method, *, reason=None):
    if reason is None:
        make_basket = large_basket
        expected = {pool[0]: 1 for pool in make_basket().pools}
    else:
        def make_basket():
            return large_basket(exhaustion=True, steps=1 if reason == 'reserve' else 35)
        expected = None
    result, trace, duration, memory_result, peak = measure(method, make_basket)
    bounds = [row for row in trace if row.get('kind') == 'proven_basket_bound']
    if reason is None:
        trace_ok = not bounds
    else:
        expected_reasons = {'reserve'} if reason == 'reserve' else {'nodes', 'time', 'memory'}
        trace_ok = (len(bounds) == 1 and bounds[0].get('reason') in expected_reasons
                    and type(bounds[0].get('expanded')) is int and 0 <= bounds[0]['expanded'] <= NODE_LIMIT)
    ok = result == expected and memory_result == expected and trace_ok and duration <= SECOND_LIMIT and peak <= MEMORY_LIMIT
    return ok, {'picks': result, 'seconds': round(duration, 6), 'peak_bytes': peak, 'bounds': bounds}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    parser.add_argument('--baseline', action='store_true')
    args = parser.parse_args()
    fixtures = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
    module, _ = fixtures['load'](str(args.agent.resolve()))
    method = getattr(getattr(module, 'Loom', None), 'proven_basket', None)
    if method is None and args.baseline:
        print('SKIP L — this historical source does not expose proven_basket')
        return 0
    if method is None:
        parser.error('agent does not expose Loom.proven_basket')

    failed = 0
    for name, basket in small_cases():
        expected = reference(basket)
        result = method(basket)
        ok = result == expected
        failed += not ok
        print(f'{"ok" if ok else "BAD"} {name} | expected={expected!r}, actual={result!r}')
    if args.baseline:
        print('SKIP L10–L12 — historical enumeration has no resource bound')
    else:
        for label, reason in [('L10 feasible 11-item basket', None),
                              ('L11 exhaustion preserves unknown feasibility', 'exhaustion'),
                              ('L12 finish reserve preserves unknown feasibility', 'reserve')]:
            ok, facts = run_bounds(method, reason=reason)
            failed += not ok
            print(f'{"ok" if ok else "BAD"} {label} | {json.dumps(facts, sort_keys=True)}')
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
