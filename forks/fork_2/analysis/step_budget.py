"""Race 48: how multi-item episodes spend their steps, per requested item.

Public feedback holds every call with its arguments and observation. Each call gets a role (search, next page,
compare, detail, cart, message, end) from its arguments and observation, and the aisles it touches from the records
it returns or the listing it carts. A task's item aisles are the aisles of its passed orders' lines (else of its most
common placed order). Per item: the step it was first reached by any result, the step its first record was opened,
the steps spent on it, the steps spent after it already had a cart line, and whether the final cart held it. Per
ending (declined or ordered): steps, items never carted, and steps spent on items already carted against items not
yet carted. Item counts held at the end are read from the episode's own cart calls.
Usage: python3 -I step_budget.py RACE_JSON_GZ HIDDEN_PROPS_PY NAME=FEEDBACK_DIR [...]
"""
import collections
import glob
import gzip
import json
import re
import runpy
import statistics as st
import sys

ID = re.compile(r'p-[0-9a-f]{12}')


def aisle_map(H, folders):
    facts, aisle_of, _ = H['listings'](folders)
    return aisle_of


def item_aisles(race, aisle_of):
    passed, placed = collections.defaultdict(list), collections.defaultdict(collections.Counter)
    for e in race['episodes']:
        if e['race_id'] != 'ce82f190-3a2c-406b-b201-ee7d6a6104d7' or not str(e.get('order_key') or '').startswith('['):
            continue
        aisles = tuple(sorted({aisle_of.get(line[0]) for line in json.loads(e['order_key'])} - {None}))
        if e['passed']:
            passed[e['task_id']].append(aisles)
        else:
            placed[e['task_id']][aisles] += 1
    out = {}
    for task in set(passed) | set(placed):
        pick = collections.Counter(passed[task]).most_common(1)[0][0] if passed.get(task) else placed[task].most_common(1)[0][0]
        if pick:
            out[task] = list(pick)
    return out


def role(call, last):
    args = call.get('args') or {}
    obs = call.get('observation')
    text = json.dumps(obs)
    listed = [v for v in args.values() if isinstance(v, list) and v and all(isinstance(x, str) and ID.fullmatch(x.strip()) for x in v)]
    ids = [v for v in args.values() if isinstance(v, str) and ID.fullmatch(v.strip())]
    count = any(isinstance(v, int) and not isinstance(v, bool) for v in args.values())
    if last:
        return 'end'
    if isinstance(obs, dict) and isinstance(obs.get('value'), str) and not ID.search(obs['value'][:40]) and not ids:
        return 'message'
    if listed:
        return 'compare'
    if ids and count:
        return 'cart'
    if ids:
        return 'detail'
    if any(isinstance(v, str) for v in args.values()):
        return 'page' if count or any(re.search(r'(?i)page|token|cursor|offset|next', k) for k in args) else 'search'
    return 'other'


def main():
    race = json.load(gzip.open(sys.argv[1]))
    H = runpy.run_path(sys.argv[2], run_name='lib')
    folders = [a.split('=', 1)[1] for a in sys.argv[3:]]
    aisle_of = aisle_map(H, folders)
    goals = item_aisles(race, aisle_of)
    report = {}
    for arg in sys.argv[3:]:
        name, folder = arg.split('=', 1)
        per_item, per_episode = [], []
        for path in glob.glob(folder + '/*.json'):
            fb = json.load(open(path))
            aisles = goals.get(fb['task_id'])
            if not aisles or len(aisles) < 2:
                continue
            calls = [c for s in fb['interaction'] for c in s['calls']]
            first_seen, first_open, spent, after_cart, carted_at = {}, {}, collections.Counter(), collections.Counter(), {}
            roles = collections.Counter()
            cart = {}
            for n, call in enumerate(calls, 1):
                r = role(call, n == len(calls))
                roles[r] += 1
                text = json.dumps(call.get('observation')) + json.dumps(call.get('args'))
                touched = collections.Counter(aisle_of.get(i) for i in ID.findall(text))
                for a in aisles:
                    if touched.get(a):
                        first_seen.setdefault(a, n)
                        if r in ('detail', 'compare'):
                            first_open.setdefault(a, n)
                if r == 'cart':
                    ident = next(v for v in (call.get('args') or {}).values() if isinstance(v, str) and ID.fullmatch(v.strip()))
                    qty = next((v for v in (call.get('args') or {}).values() if isinstance(v, int) and not isinstance(v, bool)), 1)
                    cart[ident.strip()] = qty
                    a = aisle_of.get(ident.strip())
                    if a in aisles and qty > 0:
                        carted_at.setdefault(a, n)
                main_aisle = touched.most_common(1)[0][0] if touched else None
                if main_aisle in aisles:
                    spent[main_aisle] += 1
                    if main_aisle in carted_at and carted_at[main_aisle] < n:
                        after_cart[main_aisle] += 1
            held = {aisle_of.get(i) for i, q in cart.items() if q > 0}
            total = len(calls)
            for a in aisles:
                per_item.append({'task': fb['task_id'], 'items': len(aisles), 'passed': fb['passed'], 'ending': fb['termination_code'],
                                 'reached': first_seen.get(a), 'opened': first_open.get(a), 'spent': spent[a], 'after_cart': after_cart[a],
                                 'held': a in held, 'steps': total})
            on_carted = sum(after_cart.values())
            on_open = sum(spent[a] for a in aisles) - on_carted
            per_episode.append({'items': len(aisles), 'steps': total, 'ending': fb['termination_code'], 'passed': fb['passed'],
                                'roles': dict(roles), 'held_items': sum(a in held for a in aisles), 'on_carted': on_carted, 'on_open': on_open})
        def med(xs):
            xs = [x for x in xs if x is not None]
            return st.median(xs) if xs else None
        out = {}
        for n in (2, 3, 4):
            items = [r for r in per_item if r['items'] == n]
            eps = [e for e in per_episode if e['items'] == n]
            if not items:
                continue
            roles = collections.Counter()
            for e in eps:
                roles.update(e['roles'])
            never_opened = [r for r in items if r['opened'] is None]
            out[n] = {
                'episodes': len(eps), 'steps_median': med([e['steps'] for e in eps]),
                'share_of_steps_by_role': {k: round(v / sum(roles.values()), 3) for k, v in roles.most_common()},
                'items': len(items), 'item_never_reached': sum(r['reached'] is None for r in items),
                'item_never_opened': len(never_opened), 'item_not_held_at_end': sum(not r['held'] for r in items),
                'first_open_as_share_of_episode': med([r['opened'] / r['steps'] for r in items if r['opened']]),
                'steps_after_item_carted_share': round(sum(r['after_cart'] for r in items) / max(1, sum(e['steps'] for e in eps)), 3),
                'declines': sum(e['ending'] == 'declined' for e in eps),
                'declines_with_an_item_never_opened': sum(1 for e_task, e_steps, ending in {(r['task'], r['steps'], r['ending']) for r in items}
                                                          if ending == 'declined' and any(r['opened'] is None for r in items if r['task'] == e_task and r['steps'] == e_steps)),
                'orders_missing_an_item': sum(1 for e in eps if e['ending'] == 'placed_order' and e['held_items'] < n),
                'by_ending': {ending: {'episodes': len(g), 'steps_median': med([e['steps'] for e in g]),
                                       'items_never_carted_mean': round(st.mean(n - e['held_items'] for e in g), 2),
                                       'steps_on_items_already_carted_median': med([e['on_carted'] for e in g]),
                                       'steps_on_items_not_yet_carted_median': med([e['on_open'] for e in g])}
                              for ending in ('declined', 'placed_order') for g in [[e for e in eps if e['ending'] == ending]] if g},
            }
        report[name] = out
    print(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
