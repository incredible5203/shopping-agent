"""How many baskets of the K2-K5 cells get mixed unit counts under the replica variant `unit_counts` (seeds 0-3): the
counts per goal as `ReplicaBasket` draws and caps them, and the baskets where a write in goal order would put a larger
count before a smaller one (the shape of fork_3 v5's V1).

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/scripts/unit_count_cells.py
"""
import os
import sys

sys.path.insert(0, 'tests')
sys.path.insert(0, 'forks/fork_1')
import r20_replica_world as RW  # noqa: E402
import replica_basket as RB  # noqa: E402

store = RW.Store.get()
for seed in '0123':
    os.environ['REPLICA_SHOPPER_SEED'] = seed
    for size in (2, 3, 4, 5):
        baskets = RB.long_baskets(size, store)
        rows = []
        for basket in baskets:
            world = RB.ReplicaBasket(basket, variants=('race48_contract', 'several_lines', 'unit_counts'))
            rows.append(world.unit_counts)
        mixed = sum(len(set(r)) > 1 for r in rows)
        first = sum(any(r[i] > r[j] for i in range(len(r)) for j in range(i + 1, len(r))) for r in rows)
        units = [n for r in rows for n in r]
        print(f'seed {seed} K{size}: baskets {len(rows)}; goals {len(units)}; above 1 unit {sum(n > 1 for n in units)}; '
              f'mixed {mixed}; a larger count before a smaller in goal order {first}')
