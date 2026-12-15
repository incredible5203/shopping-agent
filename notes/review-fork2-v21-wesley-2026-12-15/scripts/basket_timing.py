"""How long v21's `Ending.proven_basket` takes, and how much memory it uses, by the number of items in the request.

For the v21 review. B3 makes `proven_basket` enumerate combinations: it keeps the five cheapest proven candidates of
each item (three when the request has more than six items), adds the held line, builds every combination with
`itertools.product`, and sorts all of them by total before trying the first. So the work grows as (width + 1) to the
power of the item count: 6^6 = 46,656 combinations at six items, 4^10 = 1,048,576 at ten. The episode has 300
seconds. The held line joins its item's pool when it is not among the cheapest, so a cart holding dearer lines makes
the pools one wider.

Each case builds an episode on the builder's I9 fixture store (no store call is made): N items, each with K proven
listings on its own shelf, every listing stating the one requirement of its item, no budget, nothing held. It times
one call of `proven_basket` (the call `order_proven` makes, twice at most per try) and reads the peak memory of the
process from the operating system before and after. A case is skipped when its combination count is past a ceiling,
so the script itself stays bounded.

usage: python3 -I -B basket_timing.py REPO_ROOT AGENT [--max-combos N]
"""
import os
import resource
import runpy
import sys
import time

sys.dont_write_bytecode = True
root, agent = sys.argv[1], os.path.realpath(sys.argv[2])
ceiling = int(sys.argv[sys.argv.index('--max-combos') + 1]) if '--max-combos' in sys.argv else 1_100_000
FS = runpy.run_path(os.path.join(root, 'forks/fork_2/analysis/v21-instruments/fixture_store.py'), run_name='lib')
LIB = FS['LIB']


def build(m, client, n_items, k, held_dearest=False):
    listings, items, cart = [], [], []
    for n in range(n_items):
        shelf = f'Shelf{n}'
        items.append((f'thing {n}', shelf, 1, ['color: blue']))
        for j in range(k):
            listings.append(LIB['listing'](f'p-{n:02d}{j:02d}000001', shelf, 1000 + 37 * j + n, {'color': 'blue', 'material': 'wool'}))
        if held_dearest:   # the cart holds each item's dearest proven listing, outside the cheapest few
            cart.append((f'p-{n:02d}{k - 1:02d}000001', 1))
    store = FS['Store'](listings)
    return FS['episode'](m, client, store, items, budget=None, cart=cart)


def peak_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


m, client = FS['load'](agent)
print(f'{os.path.basename(agent)}; ceiling {ceiling:,} combinations')
CASES = [(2, 6, False), (4, 6, False), (6, 6, False), (6, 10, False), (7, 6, False), (8, 6, False), (9, 6, False),
         (10, 6, False), (11, 6, False), (12, 6, False), (6, 10, True), (8, 6, True), (9, 6, True), (10, 6, True),
         (11, 6, True), (12, 6, True)]
for n_items, k, held_dearest in CASES:
    width = 5 if n_items <= 6 else 3
    combos = (min(width, k) + (1 if held_dearest and k > width else 0)) ** n_items
    tag = ', the cart holding each item\'s dearest' if held_dearest else ''
    if combos > ceiling:
        print(f'{n_items:2d} items, {k} proven listings each{tag}: {combos:,} combinations: not run (over the ceiling)')
        continue
    ep = build(m, client, n_items, k, held_dearest)
    pools = [len(ep.proven_candidates(n, 0.0)) for n in range(1, n_items + 1)]
    before = peak_mb()
    start = time.perf_counter()
    picks = ep.proven_basket()
    took = time.perf_counter() - start
    print(f'{n_items:2d} items, {k} proven listings each{tag} (proven per item {min(pools)}-{max(pools)}): {combos:,} combinations; '
          f'{took:7.2f} s; peak memory {before:,.0f} -> {peak_mb():,.0f} MB; a basket {"found" if picks else "NOT found"}')
