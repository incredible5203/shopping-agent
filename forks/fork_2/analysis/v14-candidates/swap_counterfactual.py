"""v14 candidate 1: `pick_swap` and `silent_hold`, judged on fork_2's own recorded replica runs.

The race records cannot judge `pick_swap`. Their request text is null, so a task's cheapest-pick rule is unknown,
and the rule is `pick_swap`'s precondition.

The replica runs (forks/fork_2/eval/run*, single-task qualifying replicas) record every swap as a `pick_swap` or
`silent_search` event with `moved` true. Each swap is judged as follows:
- the label of the order actually placed;
- the label of the same order with the swapped-in listing replaced by the line it replaced: the order without that
  swap, all else equal.

Labels are the replica's empirical labels (notes/qualifying-replica/data/tasks.json.gz, orders judged by real
episodes). An order no real episode judged is 'unlabelled'. Basket runs combine replica tasks and judge each part
by that task's labels: the swapped line is judged on its own, as a one-line order of the part whose labels name
the line or the swapped-in listing.

A swap is classed by the two labels:
- harm: correct without the swap, not correct with it;
- rescue: not correct without it, correct with it;
- same: the two labels agree;
- unjudged: either order is unlabelled.

Usage: python3 -I swap_counterfactual.py   (from the repository root)
"""
import collections
import glob
import gzip
import json
import os

ROOT = 'forks/fork_2/eval'
TASKS = json.load(gzip.open('notes/qualifying-replica/data/tasks.json.gz', 'rt'))


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def order_key(lines):
    return canon(sorted([[row['id'], int(row.get('how_many') or row.get('qty') or 1)] for row in lines]))


def label(task, lines):
    found = ((TASKS.get(task) or {}).get('labels') or {}).get('orders', {}).get(order_key(lines))
    if found is None or found.get('category') in ('conflict', 'process_only'):
        return 'unlabelled'
    return found['category']


def verdict_category(ep):
    v = ep.get('verdict')
    return v.get('category') if isinstance(v, dict) else v


def slot_agents(run):
    try:
        plan = json.load(open(f'{run}/plan.json'))
    except (OSError, ValueError):
        return {}
    return {slot: os.path.basename(art[0]) for slot, art in (plan.get('artifacts') or {}).items()}


def main():
    out = collections.Counter()
    rows = []
    for run in sorted(glob.glob(f'{ROOT}/run*')):
        if not os.path.exists(f'{run}/episodes.jsonl'):
            continue
        agents = slot_agents(run)
        for line in open(f'{run}/episodes.jsonl'):
            ep = json.loads(line)
            name = ep.get('episode', '')
            task = name.split(':')[-1]
            files = glob.glob(f"{run}/events/{name.replace(':', '-')}*.json")
            if not files:
                continue
            tr = json.load(open(files[0]))
            tr = tr if isinstance(tr, list) else tr.get('trace') or []
            swaps = [e for e in tr if e.get('kind') in ('pick_swap', 'silent_search') and e.get('moved')]
            if not swaps:
                continue
            agent = agents.get(ep.get('slot'), '?')
            parts = []
            for d in (ep.get('verdict') or {}).get('details') or []:
                if isinstance(d, dict):
                    parts += d.get('tasks') or []
            orders = ep.get('orders') or []
            if not orders:
                for s in swaps:
                    out[(s['kind'], 'no order placed after the swap')] += 1
                continue
            final = orders[-1]['lines']
            for s in swaps:
                ids = [r['id'] for r in final]
                if s['best'] not in ids:
                    cats = {pt.get('task'): pt.get('category') for d in (ep.get('verdict') or {}).get('details') or []
                            if isinstance(d, dict) for pt in d.get('parts') or []}
                    own = [t for t in (parts or [task]) if t in TASKS and (label(t, [{'id': s['best'], 'how_many': 1}]) != 'unlabelled'
                           or label(t, [{'id': s['line'], 'how_many': 1}]) != 'unlabelled')]
                    end = cats.get(own[0]) if own and cats else (verdict_category(ep) if not parts else None)
                    out[(s['kind'], f'swapped-in listing not in the final order; that part ended {end or "unknown"}')] += 1
                    continue
                if task in TASKS:
                    without = [dict(r, id=s['line']) if r['id'] == s['best'] else r for r in final]
                    with_l, without_l = label(task, final), label(task, without)
                else:
                    qty = next(int(r.get('how_many') or 1) for r in final if r['id'] == s['best'])
                    owners = [t for t in parts if label(t, [{'id': s['best'], 'how_many': qty}]) != 'unlabelled'
                              or label(t, [{'id': s['line'], 'how_many': qty}]) != 'unlabelled']
                    if len(owners) != 1:
                        out[(s['kind'], f'basket part not found ({len(owners)} owners)')] += 1
                        continue
                    task = owners[0] + ' (basket part)'
                    with_l = label(owners[0], [{'id': s['best'], 'how_many': qty}])
                    without_l = label(owners[0], [{'id': s['line'], 'how_many': qty}])
                if 'unlabelled' in (with_l, without_l):
                    cls = 'unjudged'
                elif with_l == without_l:
                    cls = 'same'
                elif without_l == 'correct':
                    cls = 'harm'
                elif with_l == 'correct':
                    cls = 'rescue'
                else:
                    cls = 'same (both wrong)'
                out[(s['kind'], cls)] += 1
                rows.append((os.path.basename(run), agent, task, s['kind'], s['line'], s['best'], without_l, with_l, cls))
    for k, v in sorted(out.items()):
        print(f'{k[0]:14s} {k[1]:45s} {v}')
    print()
    for r in rows:
        print('  ', ' | '.join(map(str, r)))


if __name__ == '__main__':
    main()
