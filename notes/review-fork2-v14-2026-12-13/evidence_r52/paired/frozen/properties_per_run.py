"""Distinct properties an agent's questions named per run, in one-item and several-item tasks.

A task is a several-item task when its most common placed order has more than one line (field_divergence.py's
loader). Properties are read from the questions with race_process_probe.asked_properties.

Usage: python3 -I properties_per_run.py RAW_DIR --agents NAME [NAME ...]
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='+', required=True)
    args = ap.parse_args()
    runs = FD.load(args.raw)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several items' if sizes and sizes.most_common(1)[0][0] > 1 else 'one item'
    print('==', os.path.basename(os.path.dirname(args.raw.rstrip('/'))), '(distinct properties named per run)')
    for name in args.agents:
        counts = collections.defaultdict(list)
        for r in runs:
            if r['agent'] != name:
                continue
            named = set()
            for message, _ in r['pairs']:
                named |= set(P.asked_properties(message))
            counts[shape[r['task']]].append(len(named))
        print(f'   {name[:20]:20s} ' + '  '.join(f'{k} {sum(v) / len(v):.2f} ({len(v)} runs)' for k, v in sorted(counts.items())))


if __name__ == '__main__':
    main()
