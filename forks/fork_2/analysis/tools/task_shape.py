"""Tasks by shape (one item or several, from the most common placed order size) and by the share of the field's runs
that passed; and the field's pass rate in each shape.

Usage: python3 -I task_shape.py RAW_DIR [RAW_DIR ...]
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_divergence as FD  # noqa: E402


def main():
    for raw in sys.argv[1:]:
        runs = FD.load(raw)
        by = collections.defaultdict(list)
        for r in runs:
            by[r['task']].append(r)
        table = collections.defaultdict(collections.Counter)
        rate = collections.defaultdict(lambda: [0, 0])
        for t, g in by.items():
            sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
            shape = 'several items' if sizes and sizes.most_common(1)[0][0] > 1 else 'one item'
            share = sum(r['passed'] for r in g) / len(g)
            table[shape]['no run passed' if share == 0 else 'under 10%' if share < 0.1 else '10% or more'] += 1
            rate[shape][0] += len(g)
            rate[shape][1] += sum(r['passed'] for r in g)
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        for shape in ('one item', 'several items'):
            print(f'   {shape:13s} tasks {sum(table[shape].values()):3d}  {dict(table[shape])}  field pass rate {rate[shape][1] / max(rate[shape][0], 1):.0%}')


if __name__ == '__main__':
    main()
