"""One line per arm: one-item passes, basket goals correct, baskets complete, hearing, cost, ceiling.

Reads run folders CELL-ARM-sSEED under the root given (cells A, B, C, D and K2, K3), runs with a summary only.

usage: python3 -I -B arm_table.py RUN_ROOT ARM [ARM ...]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
root, arms = sys.argv[1].rstrip('/'), sys.argv[2:]
print('arm      one-item episodes   passed            by cell A / B / C / D            basket goals correct    baskets complete   declined baskets   mean cost one-item / basket   largest   above $0.0377')
for arm in arms:
    one = collections.Counter()
    cells = collections.defaultdict(collections.Counter)
    goals = ok = baskets = complete = declined = 0
    costs1, costsk, largest, over = [], [], 0.0, 0
    for run in sorted(glob.glob(f'{root}/*-{arm}-s[0-9]')):
        if not os.path.exists(run + '/summary.json'):
            continue
        cell = os.path.basename(run).split('-')[0]
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            cost = ep.get('cost_usd') or 0.0
            largest = max(largest, cost)
            over += cost > 0.0377
            if '+' in ep['task']:
                detail = (ep['verdict'].get('details') or [{}])[0]
                parts = detail.get('parts') or []
                baskets += 1
                goals += len(ep['task'].split('+'))
                ok += sum(p.get('category') == 'correct' for p in parts)
                complete += bool(ep['verdict'].get('correct'))
                declined += bool(detail.get('declined'))
                costsk.append(cost)
            else:
                one['n'] += 1
                one['ok'] += bool(ep['verdict'].get('correct'))
                cells[cell]['n'] += 1
                cells[cell]['ok'] += bool(ep['verdict'].get('correct'))
                costs1.append(cost)
    if not one['n'] and not baskets:
        continue
    by = ' / '.join(f"{cells[c]['ok'] / cells[c]['n']:.1%}" if cells[c]['n'] else '  -  ' for c in 'ABCD')
    print(f"{arm:8s} {one['n']:8d}        {one['ok']:4d} ({(one['ok'] / one['n'] if one['n'] else 0):5.1%})     {by:32s}   {ok:4d} of {goals:4d} ({(ok / goals if goals else 0):5.1%})      {complete:3d} of {baskets:3d}          {declined:3d}"
          f"            {(sum(costs1) / len(costs1) if costs1 else 0):.4f} / {(sum(costsk) / len(costsk) if costsk else 0):.4f}        {largest:.4f}     {over:3d}")
