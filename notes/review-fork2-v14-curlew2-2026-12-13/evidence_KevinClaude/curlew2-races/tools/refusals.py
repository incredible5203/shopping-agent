"""Order-stage refusals: what each agent did after the shopper refused an order call, and how it ended.

An order call is refused when its observation carries a "refusal" list (or it is not the run's last call). The
refusal's kind is read from its text: budget (a new spending limit), stock (the listing is gone), price (the price
moved), relaxed (the shopper drops a requirement), other.

Per refused run: did the final order differ from the cart at the refusal (listing swapped, quantity changed, same),
calls after the refusal by role, and the outcome. Then task-paired pass rates after a refusal, by kind.

Usage: python3 -I refusals.py RACE [RACE ...]
"""
import collections
import re
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import lib  # noqa: E402

EVK = [('budget', re.compile(r'\d+ (?:usd-)?cents|\bcents\b|spend|limit|budget|\bsum of\b', re.I)),
       ('stock', re.compile(r"gone|unavailable|none left|beaten us|last one|bare|sold out|unobtain|disappeared|nothing left|all gone|grabbed|none of", re.I)),
       ('price', re.compile(r'price|dearer|cost|charg|amount|ticket|pricing|crept|upward|higher|bigger|altered|moved', re.I)),
       ('relaxed', re.compile(r'aside|scrap|loosen|let go|drop|release|stop filtering|off the list|out of it|not wedded|off the board|any more|bent|daft|come round|precious|minding', re.I))]
NAMES = {'C': 'Curlew2', 'S': 'sasu_v8', 'T': 'train'}


def kind(texts):
    t = ' '.join(texts)
    for name, rx in EVK:
        if rx.search(t):
            return name
    return 'other'


for race in sys.argv[1:]:
    runs, by_task, task, pool, pw = lib.prep(race)
    print(f'==== {race}')
    per = {}
    for k in 'CST':
        rows = []
        for r in runs:
            if lib.who(race, r) != k:
                continue
            ev = r['ev']
            idx = [i for i, e in enumerate(ev) if e['role'] == 'order' and (e['refusal'] or not e['last'])]
            if not idx:
                continue
            i = idx[0]
            cart_then = None
            for e in ev[:i]:
                if e['role'] == 'cart' and e.get('lines') is not None:
                    cart_then = {a: b for a, b in e['lines']}
            final = {a: b for a, b in r['order']}
            ids_then, ids_final = set(cart_then or {}), set(final)
            change = ('no order' if r['term'] != 'placed_order' else 'same order' if final == cart_then else
                      'listing swapped' if ids_then != ids_final else 'quantity changed')
            after = collections.Counter(e['role'] for e in ev[i + 1:])
            rows.append({'task': r['task'], 'kind': kind(ev[i]['refusal']), 'change': change, 'passed': r['passed'], 'cat': r['cat'],
                         'after': after, 'refusals': len(idx), 'heard_all': task[r['task']]['held'] <= r['heard']})
        per[k] = rows
        if not rows:
            continue
        print(f'  {NAMES[k]:8s} refused runs {len(rows)} (passed {sum(x["passed"] for x in rows)})')
        for kd in ('price', 'stock', 'budget', 'relaxed', 'other'):
            g = [x for x in rows if x['kind'] == kd]
            if not g:
                continue
            ch = collections.Counter(x['change'] for x in g)
            cats = collections.Counter(x['cat'] for x in g)
            calls = collections.Counter()
            for x in g:
                calls.update(x['after'])
            print(f'     {kd:8s} n={len(g):3d} passed {sum(x["passed"] for x in g):3d}  final vs cart at refusal {dict(ch)}  '
                  f'categories {dict(cats)}  calls after per run ' + ', '.join(f'{a} {b / len(g):.1f}' for a, b in calls.most_common()))
    for a, b in (('C', 'S'), ('C', 'T')):
        A = collections.defaultdict(list)
        B = collections.defaultdict(list)
        for x in per[a]:
            A[x['task']].append(float(x['passed']))
        for x in per[b]:
            B[x['task']].append(float(x['passed']))
        res = lib.paired({t: sum(v) / len(v) for t, v in A.items()}, {t: sum(v) / len(v) for t, v in B.items()})
        print(f'  pass after an order refusal, tasks where both had one: {NAMES[a]} vs {NAMES[b]} {lib.fmt(res, pct=True)}')
        A2 = collections.defaultdict(list)
        B2 = collections.defaultdict(list)
        for x in per[a]:
            A2[x['task']].append(float(x['change'] == 'listing swapped'))
        for x in per[b]:
            B2[x['task']].append(float(x['change'] == 'listing swapped'))
        res = lib.paired({t: sum(v) / len(v) for t, v in A2.items()}, {t: sum(v) / len(v) for t, v in B2.items()})
        print(f'  listing swapped after a refusal, same tasks: {NAMES[a]} vs {NAMES[b]} {lib.fmt(res, pct=True)}')
