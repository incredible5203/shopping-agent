"""How far apart two runs of the same task are, from the race's item results alone (no feedback needed).

Every agent runs each task twice, on two validators. For each agent: the tasks whose two runs differ, pass in both, or
fail in both. For every two agents that share a validator: the tasks whose outcomes differ there, and the split
(only A passed against only B passed) with a two-sided sign-test p-value. Also the tasks by the share of the field's
runs that passed.

Usage: python3 -I outcome_noise.py RAW_DIR [--pair A B]
"""
import argparse
import collections
import gzip
import itertools
import json
import math
import statistics


def sign_p(a, b):
    n, k = a + b, min(a, b)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--pair', nargs=2)
    args = ap.parse_args()
    selection = json.load(open(args.raw + '/race-selection.json'))['agents']
    result = {}
    for agent in selection:
        doc = json.load(gzip.open(f"{args.raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                result[(agent['agent_name'], item['validator_hotkey'], item['item_id'])] = item['verdict_status'] == 'passed'
    agents = list(dict.fromkeys(k[0] for k in result))
    print('per agent: passed runs; tasks whose two runs differ; pass in both; fail in both')
    for name in agents:
        runs = collections.defaultdict(list)
        for (a, _, task), ok in result.items():
            if a == name:
                runs[task].append(ok)
        print(f'  {name[:20]:20s} {sum(sum(v) for v in runs.values()):3d}  differ {sum(1 for v in runs.values() if len(set(v)) > 1):2d}'
              f'  both pass {sum(1 for v in runs.values() if all(v)):2d}  both fail {sum(1 for v in runs.values() if not any(v)):2d}')
    validators = collections.defaultdict(set)
    for a, v, _ in result:
        validators[v].add(a)
    pairs = []
    for v, names in validators.items():
        for a, b in itertools.combinations(sorted(names), 2):
            tasks = [t for (x, y, t) in result if x == a and y == v and (b, v, t) in result]
            only_a = sum(1 for t in tasks if result[(a, v, t)] and not result[(b, v, t)])
            only_b = sum(1 for t in tasks if result[(b, v, t)] and not result[(a, v, t)])
            pairs.append((a, b, v, only_a, only_b))
    diffs = [p[3] + p[4] for p in pairs]
    print(f'two agents on one validator ({len(pairs)} pairs): tasks that differ, median {statistics.median(diffs)}, '
          f'range {min(diffs)}-{max(diffs)}; pairs with sign-test p < 0.05: {sum(1 for p in pairs if sign_p(p[3], p[4]) < 0.05)}')
    if args.pair:
        for a, b, v, x, y in pairs:
            if {a, b} == set(args.pair):
                first = x if a == args.pair[0] else y
                second = y if a == args.pair[0] else x
                print(f'  {args.pair[0]} against {args.pair[1]} on {v[:8]}: only {args.pair[0]} passed {first}, only {args.pair[1]} passed {second}, '
                      f'sign-test p = {sign_p(first, second):.2f}')
    share = collections.defaultdict(list)
    for (_, _, task), ok in result.items():
        share[task].append(ok)
    bins = collections.Counter()
    for v in share.values():
        r = sum(v) / len(v)
        bins['no run passed' if r == 0 else 'under 10%' if r < 0.1 else '10-50%' if r < 0.5 else '50-90%' if r < 0.9 else '90% or more'] += 1
    print('tasks by the share of the field\'s runs that passed:', dict(bins))


if __name__ == '__main__':
    main()
