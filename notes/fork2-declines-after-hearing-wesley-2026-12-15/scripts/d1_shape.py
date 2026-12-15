"""Declines after hearing, part 1: the shape of the runs that heard a held-back requirement and then declined.

Phase R found that `train` declines after hearing a held-back requirement more often than the race's best agents, and
on tasks with a passing order somewhat more often than its source. This reads, races 50-54 (the builder's v21 replay
folders; read only), for `train`, the source (`sasu_v8`) and the best five of each race, every run that heard a
held-back requirement (the pipeline's reveal parse, `ref` reveals left out), and for those that then declined with
`request_not_met`:
  - where the run stood: its step count against the task's step limit (the largest step count of any harvested run of
    the task), the step of the first requirement heard, the steps between hearing and the end;
  - what it did after hearing: searches, distinct listings opened, compares, cart writes;
  - on tasks with a passing order: whether a line that a passing order held, of the item the requirement names (the
    task's sections and the listings' sections come from the pipeline's needs file), was shown or opened before or
    after the hearing;
  - its cart when it declined: lines for every item, for some, or none;
  - the requirement's value: a bound ("at least 84 cm", "under 2 kg") or a plain value ("ddr4").
The runs that heard and passed are given beside them.

usage: python3 -I -B d1_shape.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import json
import os
import pickle
import re
import statistics
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

BOUND = re.compile(r'\b(at least|at most|no (?:more|less|fewer|smaller|bigger|larger|lower|higher|heavier|lighter|wider|longer|shorter) than|'
                   r'or (?:more|less|fewer|higher|lower|above|below|better|bigger|larger|smaller|over|under)|under|over|below|above|'
                   r'up to|minimum|maximum|between|less than|more than|greater than|fewer than|within|tops|or so)\b', re.I)
GROUPS = ('train', 'sasu_v8', 'best five')


def median(xs):
    return statistics.median(xs) if xs else float('nan')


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
        if not b:
            continue
        group = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else None
        if not group:
            continue
        t = b['task_id']
        calls = E.calls_of(b)
        heard = []
        for k, x in enumerate(calls):
            if x['role'] != 'ask':
                continue
            obs = E.unwrap(x['obs'])
            reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else ''
            p = parsed.get((t, reply)) if isinstance(reply, str) else None
            if p and not p.get('ref'):
                heard.append((k, x['step'], p))
        if not heard:
            continue
        nd = needs.get(t) or {}
        sections = [s.lower() for s in nd.get('sections') or []]
        line_sec = {i: str(s).lower() for i, s in (nd.get('line_sections') or {}).items()}
        k0, step0, p0 = heard[0]
        # the item the first requirement names; None when the parse names none (one item, or not said)
        sec = str(p0.get('item')).lower() if p0.get('item') else (sections[0] if len(sections) == 1 else None)
        acc = [i for i in accepted.get(t, ()) if sec is None or line_sec.get(i) == sec]
        where = collections.Counter()
        for k, x in enumerate(calls):
            text = json.dumps(x['obs'], ensure_ascii=False) if x['obs'] is not None else ''
            when = 'before' if k < k0 else 'after'
            if x['role'] in ('open', 'offer') and any(i in json.dumps(x['args']) or i in text[:400] for i in acc):
                where['opened ' + when] += 1
            elif any(i in text for i in acc):
                where['shown ' + when] += 1
        roles_after = collections.Counter(x['role'] for x in calls[k0 + 1:])
        opened_after = {i for x in calls[k0 + 1:] if x['role'] in ('open', 'offer') for i in re.findall(r'p-[0-9a-f]{12}', json.dumps(x['args']))}
        last_buy = max((k for k, x in enumerate(calls) if x['role'] == 'buy'), default=None)
        cart = E.cart_at(calls, len(calls))
        covered = {line_sec.get(i) for i in cart} - {None}
        if not cart:
            cart_kind = 'empty'
        elif sections and set(sections) <= covered:
            cart_kind = 'every item'
        else:
            cart_kind = 'some items'
        rows.append({
            'race': race, 'group': group, 'agent': e['agent'], 'task': t,
            'end': b.get('termination_code'), 'cat': b.get('failure_category'), 'passed': bool(b.get('passed')),
            'located': bool(accepted.get(t)), 'items': len(sections),
            'steps': b.get('step_count') or 0, 'limit': limit[t], 'heard_step': step0, 'n_heard': len({str(h[2].get('prop')) for h in heard}),
            'bound': bool(BOUND.search(str(p0.get('value') or ''))), 'value': str(p0.get('value')),
            'searches_after': roles_after['search'] + roles_after['browse'], 'opens_after': len(opened_after),
            'compares_after': roles_after['compare'], 'cart_writes_after': roles_after['cart'],
            'asks_after': roles_after['ask'], 'buy_tried': last_buy is not None,
            'acc_n': len(acc), 'where': dict(where), 'cart_kind': cart_kind,
        })
    del eps

pickle.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'd1_rows.pkl'), 'wb'))


def per(group):
    return 5.0 if group == 'best five' else 1.0


print('Runs that heard a held-back requirement, races ' + ', '.join(sys.argv[3:]) + ' (best five: totals, and per agent where marked)')
for located in (True, False):
    print()
    print('=== tasks ' + ('with a passing order' if located else 'that no run passed by ordering'))
    for g in GROUPS:
        heard = [r for r in rows if r['group'] == g and r['located'] == located]
        dec = [r for r in heard if r['end'] == 'declined' and r['cat'] == 'request_not_met']
        won = [r for r in heard if r['passed']]
        if not heard:
            continue
        print(f'   {g:9s} heard {len(heard)}; declined (request_not_met) {len(dec)} ({len(dec) / len(heard):.0%}; per agent {len(dec) / per(g):.1f}); passed {len(won)} ({len(won) / len(heard):.0%})')
        for name, rs in (('declined', dec), ('passed', won)):
            if not rs:
                continue
            share = [r['steps'] / r['limit'] for r in rs if r['limit']]
            hshare = [r['heard_step'] / r['limit'] for r in rs if r['limit']]
            print(f'      {name:8s} n={len(rs):4d}: end at {median(share):.2f} of the limit (under 0.70: {sum(s < 0.7 for s in share)}); first heard at step '
                  f'{median([r["heard_step"] for r in rs]):.0f} ({median(hshare):.2f} of the limit); steps after hearing {median([r["steps"] - r["heard_step"] for r in rs]):.0f}; '
                  f'after it: searches {median([r["searches_after"] for r in rs]):.0f}, listings opened {median([r["opens_after"] for r in rs]):.0f}, '
                  f'compares {median([r["compares_after"] for r in rs]):.0f}, cart writes {median([r["cart_writes_after"] for r in rs]):.0f}')
        if dec:
            items = collections.Counter('one item' if r['items'] == 1 else 'two or more' for r in dec)
            carts = collections.Counter(r['cart_kind'] for r in dec)
            bound = sum(r['bound'] for r in dec)
            print(f'      declined: tasks {dict(items)}; cart when declining {dict(carts)}; checkout tried before {sum(r["buy_tried"] for r in dec)}; '
                  f'first requirement a bound {bound} of {len(dec)}')
            if located:
                seen = collections.Counter()
                for r in dec:
                    w = r['where']
                    if not r['acc_n']:
                        seen['no accepted line of that item'] += 1
                    elif w.get('opened after'):
                        seen['opened after hearing'] += 1
                    elif w.get('shown after'):
                        seen['shown after hearing, not opened after'] += 1
                    elif w.get('opened before') or w.get('shown before'):
                        seen['seen before hearing only'] += 1
                    else:
                        seen['never seen'] += 1
                print('      the requirement\'s item, a line a passing order held: ' + '; '.join(f'{k} {v}' for k, v in seen.most_common()))
print()
print('=== by race, tasks with a passing order: runs that heard a requirement, and how they ended (best five: totals)')
for g in GROUPS:
    for race in sorted({r['race'] for r in rows}):
        rs = [r for r in rows if r['group'] == g and r['race'] == race and r['located']]
        if not rs:
            continue
        dec = [r for r in rs if r['end'] == 'declined' and r['cat'] == 'request_not_met']
        early = sum(r['steps'] < 0.7 * r['limit'] for r in dec if r['limit'])
        won = sum(r['passed'] for r in rs)
        other = collections.Counter(f'{r["cat"]} ({r["end"]})' for r in rs if not r['passed'] and r not in dec)
        print(f'   {g:9s} race {race}: heard {len(rs):3d}; declined {len(dec):3d} ({len(dec) / len(rs):.0%}; early {early}); passed {won:3d} ({won / len(rs):.0%}); '
              f'failed otherwise {sum(other.values()):3d} ({sum(other.values()) / len(rs):.0%}: ' + ', '.join(f'{k} {v}' for k, v in other.most_common()) + ')')
print()
print('=== the requirement\'s form, all tasks: decline rate after hearing (request_not_met) and pass rate, by the first requirement\'s value')
for g in GROUPS:
    for bound in (True, False):
        rs = [r for r in rows if r['group'] == g and r['bound'] == bound]
        if rs:
            d = sum(r['end'] == 'declined' and r['cat'] == 'request_not_met' for r in rs)
            print(f'   {g:9s} {"a bound" if bound else "a plain value":13s} heard {len(rs):4d}: declined {d} ({d / len(rs):.0%}), passed {sum(r["passed"] for r in rs)} ({sum(r["passed"] for r in rs) / len(rs):.0%})')
