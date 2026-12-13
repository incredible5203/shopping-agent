"""Classify failed several-item runs (and the one-item check) for train vs sasu_v8 (and Curlew2), race 52.

Per failed run, first cause (in order):
  a dialogue     : some item's held-back (category, property) pair not heard (and the field's passers mostly heard it)
  d churn        : an accepted line of some item was in the cart and left it
  c search depth : a wrong/missing item whose accepted listings were never shown
  b choice       : a wrong/missing item whose accepted listing was shown/opened/carted, every held pair heard
  e exhausted    : never placed (declined / no order) with everything heard   [checked before b/c if not placed]
  f other        : every item accepted and every held pair heard, still failed
Also: does process_requirement_missed track "a held-back pair not heard"? (all runs, all agents, tasks with passes)
Usage: python3 -I -B classify.py runs52.pkl
"""
import sys, os, collections, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, hear as H
D, runs, by, tasks = C.load(sys.argv[1])
cat = D['cat']
held, _ = H.attach(runs, by, tasks, cat)


def facts(r):
    t = tasks[r['task']]
    items = sorted({cat.get(p) for p in t['accepted']} - {None})
    acc_by = {c: {p for p in t['accepted'] if cat.get(p) == c} for c in items}
    passers = [x for x in by[r['task']] if x['passed'] and x is not r]
    usual = {h for h in held[r['task']] if sum(h in x['heard_pairs'] for x in passers) * 2 > len(passers)} if passers else set()
    lacking = sorted(usual - r['heard_pairs'])
    lacking_any = sorted(held[r['task']] - r['heard_pairs'])
    per = {}
    seq = C.carts(r)
    for c in items:
        lines = [p for p in r['final'] if cat.get(p) == c]
        acc = acc_by[c]
        ok = bool(set(lines) & acc)
        reach = ('carted' if r['carted'] & acc else 'opened' if r['opened'] & acc else 'shown' if r['seen'] & acc else 'never shown')
        left = any(p in acc and p not in cart for (s0, prev, k0), (s1, cart, k1) in zip(seq, seq[1:]) for p in prev)
        per[c] = (ok, reach, left)
    return items, per, lacking, lacking_any


def cause(r):
    items, per, lacking, lacking_any = facts(r)
    bad = [c for c in items if not per[c][0]]
    if lacking:
        return 'a dialogue: held-back pair not heard', bad, lacking
    if any(per[c][2] and not per[c][0] for c in items):
        return 'd churn: accepted line left the cart', bad, lacking
    if not r['placed']:
        return 'e not placed', bad, lacking
    if any(per[c][1] == 'never shown' for c in bad):
        return 'c search depth: accepted listing never shown', bad, lacking
    if bad:
        return 'b choice: accepted listing reached, other line chosen', bad, lacking
    return 'f other: all lines accepted, all usual pairs heard', bad, lacking


AG = ('train', 'sasu_v8', 'Curlew2')
for shape_name, test in (('several', lambda s: s > 1), ('one', lambda s: s == 1)):
    print(f'######## {shape_name}-item tasks')
    for fam in ('w-8e8a', 'w-0a1d', 'w-b8a5', 'all'):
        print(f'=== {fam}')
        for ag in AG:
            mine = [r for r in runs if r['agent'] == ag and test(tasks[r['task']]['shape']) and (fam == 'all' or r['family'].startswith(fam))]
            fails = [r for r in mine if not r['passed']]
            c = collections.Counter(cause(r)[0] for r in fails)
            print(f'   {ag:8s} runs {len(mine)} pass {len(mine) - len(fails)}  ' + '; '.join(f'{k} {v}' for k, v in sorted(c.items())))
    # train failures on tasks where sasu passed at least one run
    print(f'--- {shape_name}: train failed runs on tasks sasu_v8 passed (either validator), and sasu failed runs on tasks train passed')
    for me, other in (('train', 'sasu_v8'), ('sasu_v8', 'train')):
        c = collections.Counter()
        for r in runs:
            if r['agent'] != me or r['passed'] or not test(tasks[r['task']]['shape']):
                continue
            if not any(x['agent'] == other and x['passed'] for x in by[r['task']]):
                continue
            k, bad, lacking = cause(r)
            c[k] += 1
            print(f"   {me:8s} {r['task']} {r['family'][:6]} {r['validator'][:6]} {r['category']:28s} {k} | wrong {bad} | not heard {lacking}")
        print(f'   {me} total', dict(c))

# process_requirement_missed vs a held-back pair not heard (all agents; tasks with at least one pass)
tab = collections.Counter()
for r in runs:
    if tasks[r['task']]['npass'] == 0 or r['passed']:
        continue
    items, per, lacking, lacking_any = facts(r)
    allok = all(per[c][0] for c in items) and r['placed']
    tab[(r['category'], 'usual pair missed' if lacking else 'no usual pair missed', 'all lines accepted' if allok else 'some line not accepted')] += 1
print('######## failed runs, all agents, tasks with a pass: failure category x hearing x lines')
for k, v in sorted(tab.items(), key=lambda kv: -kv[1]):
    print('  ', v, k)
