"""Declines after hearing, part 4: which item stopped the order, and how far the run had come with it.

A run declines when it holds no acceptable line for some item, or when it turns down the cart it holds. For runs of
`train`, the source and the best five, races 50-54 (the builder's v21 replay folders; read only), that declined with
`request_not_met` on a task with a passing order, each item of the task (a section of the pipeline's needs file) is
read at the decline:
  - in the cart: the run's last cart holds a line of that item's section;
  - otherwise, how far the run came with a line that a passing order held for that item: opened (its page read),
    compared, shown (in a search or browse reply), or never seen;
  - whether the item is the one a requirement the run heard names (a requirement that names no item counts for every
    item of a one-item task, and for none of a larger one).
The runs that declined without hearing a requirement are given beside them.

usage: python3 -I -B d4_blockers.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import json
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

GROUPS = ('train', 'sasu_v8', 'best five')
REACH = ('opened', 'compared', 'shown', 'never seen')

rows = []
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    needs = pickle.load(open(os.path.join(work, f'needs{race}.pkl'), 'rb'))
    passes = collections.Counter(e['agent'] for e in eps if e['body'] and e['body'].get('passed'))
    best = {a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]}
    limit = collections.defaultdict(int)
    accepted = collections.defaultdict(set)
    for e in eps:
        b = e['body']
        if not b:
            continue
        limit[b['task_id']] = max(limit[b['task_id']], b.get('step_count') or 0)
        if b.get('passed') and b.get('termination_code') == 'placed_order':
            calls = E.calls_of(b)
            k = E.final_buy(calls)
            if k is not None:
                accepted[b['task_id']] |= set(E.cart_at(calls, k))
    for e in eps:
        b = e['body']
        if not b or b['task_id'] not in accepted:
            continue
        if not (b.get('termination_code') == 'declined' and b.get('failure_category') == 'request_not_met'):
            continue
        group = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else None
        if not group:
            continue
        t = b['task_id']
        calls = E.calls_of(b)
        nd = needs.get(t) or {}
        sections = [s.lower() for s in nd.get('sections') or []]
        line_sec = {i: str(s).lower() for i, s in (nd.get('line_sections') or {}).items()}
        heard_secs = set()
        for x in calls:
            if x['role'] != 'ask':
                continue
            obs = E.unwrap(x['obs'])
            reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else ''
            p = parsed.get((t, reply)) if isinstance(reply, str) else None
            if p and not p.get('ref'):
                if p.get('item'):
                    heard_secs.add(str(p['item']).lower())
                elif len(sections) == 1:
                    heard_secs.add(sections[0])
                else:
                    heard_secs.add('(unnamed)')
        cart = E.cart_at(calls, len(calls))
        in_cart = {line_sec.get(i) for i in cart}
        items = []
        for sec in sections:
            acc = [i for i in accepted[t] if line_sec.get(i) == sec]
            if sec in in_cart:
                reach = 'in the cart'
            elif not acc:
                reach = 'no passing line known'
            else:
                got = set()
                for x in calls:
                    ids_args = set(re.findall(r'p-[0-9a-f]{12}', json.dumps(x['args'])))
                    obs = json.dumps(x['obs'], ensure_ascii=False) if x['obs'] is not None else ''
                    for i in acc:
                        if x['role'] in ('open', 'offer') and i in ids_args:
                            got.add('opened')
                        elif x['role'] == 'compare' and i in ids_args:
                            got.add('compared')
                        elif x['role'] in ('search', 'browse', 'compare') and i in obs:
                            got.add('shown')
                reach = next((r for r in REACH if r in got), 'never seen')
            items.append((sec, reach, sec in heard_secs))
        rows.append({'race': race, 'group': group, 'agent': e['agent'], 'task': t, 'heard': bool(heard_secs),
                     'items': items, 'early': (b.get('step_count') or 0) < 0.7 * limit[t]})
    del eps

pickle.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'd4_rows.pkl'), 'wb'))


def per(g):
    return 5.0 if g == 'best five' else 1.0


print('Declines (request_not_met) on tasks with a passing order, races ' + ', '.join(sys.argv[3:]) + '; best five: totals and per agent')
for heard in (True, False):
    print()
    print('=== runs that ' + ('heard a held-back requirement' if heard else 'heard none'))
    for g in GROUPS:
        rs = [r for r in rows if r['group'] == g and r['heard'] == heard]
        if not rs:
            continue
        whole = [r for r in rs if all(reach == 'in the cart' for _, reach, _ in r['items'])]
        print(f'   {g:9s} declines {len(rs):4d} (per agent {len(rs) / per(g):.1f}; early {sum(r["early"] for r in rs)}); one-item tasks {sum(len(r["items"]) == 1 for r in rs)}; '
              f'every item in the cart, the cart turned down {len(whole)}')
        # the furthest a missing item came, for the runs with an item missing
        worst = collections.Counter()
        heard_item = collections.Counter()
        for r in rs:
            missing = [(sec, reach, h) for sec, reach, h in r['items'] if reach != 'in the cart']
            if not missing:
                continue
            order = ('opened', 'compared', 'shown', 'never seen', 'no passing line known')
            best_reach = min((reach for _, reach, _ in missing), key=order.index)
            worst[best_reach] += 1
            if heard:
                heard_item['a missing item is the heard one' if any(h for _, _, h in missing) else 'only unheard items missing'] += 1
        order = ('opened', 'compared', 'shown', 'never seen', 'no passing line known')
        print('      with an item missing, the furthest a passing line of a missing item came: ' + '; '.join(f'{k} {worst[k]}' for k in order if worst[k]))
        if heard:
            print('      ' + '; '.join(f'{k} {v}' for k, v in heard_item.most_common()))
        items = collections.Counter()
        for r in rs:
            missing = [x for x in r['items'] if x[1] != 'in the cart']
            items['one item missing' if len(missing) == 1 else f'{len(missing)} items missing' if missing else 'none missing'] += 1
        print('      ' + '; '.join(f'{k} {v}' for k, v in sorted(items.items())))
        # the same, split by when the run ended: early (under 70% of the task's step limit) or late
        for when in ('early', 'late'):
            sub = [r for r in rs if r['early'] == (when == 'early')]
            split = collections.Counter()
            for r in sub:
                missing = [reach for _, reach, _ in r['items'] if reach != 'in the cart']
                split[min(missing, key=order.index) if missing else 'every item in the cart'] += 1
            print(f'      {when:5s} {len(sub):3d}: ' + '; '.join(f'{k} {split[k]}' for k in ('every item in the cart',) + order if split[k]))
        by_race = collections.Counter((r['race'], r['early']) for r in rs)
        print('      by race (early / late): ' + '; '.join(f'{race}: {by_race[(race, True)]} / {by_race[(race, False)]}' for race in sorted({r['race'] for r in rs})))
