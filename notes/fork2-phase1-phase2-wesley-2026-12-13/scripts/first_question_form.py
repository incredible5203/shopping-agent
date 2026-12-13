"""Phase-2 study (g): does the form of the questions decide whether the held-back property is heard? Races 49-52.

One-item tasks with exactly one held-back property. For each run: the sizes of its questions (how many properties
each lists), and whether the property was heard by the end. Worlds are split by what their shoppers do with a list
(reply_kinds.py): pacing worlds (a list often gets "one at a time") and confusion worlds (any message may get "I
did not follow"). Compared within the same task, so the task's difficulty cancels: for each task, runs whose first
question listed one property against runs whose first question listed several.

usage: python3 -I -B first_question_form.py CACHE_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import racedata as R  # noqa: E402
import questions as Q  # noqa: E402
import shopper_replies as SR  # noqa: E402

CACHE = sys.argv[1]
inst = Q.instances(CACHE)
pace = collections.Counter()
lists = collections.Counter()
for r in inst:
    if r['n'] in (2, 3):
        lists[r['world']] += 1
        pace[r['world']] += Q.reply_kind(r['reply'], r['revealed'], SR.generic_class) == 'pacing'
kind_of = {w: 'pacing' if pace[w] / max(lists[w], 1) >= 0.15 else 'confusion' for w in lists}
rows = []
for race in R.RACES:
    runs, _, _ = R.load(race, CACHE)
    meta = {(m['agent'], m['task'], m['validator']): m for m in pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))}
    for r in runs:
        m = meta.get((r['agent'], r['task'], r['validator']))
        if not m or m['shape'] != 'one' or len(m.get('held_spread') or ()) != 1 or not r['msgs']:
            continue
        sizes = [len(Q.listed(q)) for _, q, _ in r['msgs']]
        sizes = [s for s in sizes if s]
        if not sizes:
            continue
        rows.append(dict(race=race, world=r['world'], kind=kind_of.get(r['world'], '?'), task=r['task'], agent=r['agent'], group=R.group_of(r['agent']), first=sizes[0], sizes=sizes,
                         heard=m['held_spread'] <= (m.get('heard_spread') or set()), passed=r['passed'], budget=m.get('budget'), msgs=len(r['msgs'])))
print('worlds by what their shoppers do with a list: ' + ', '.join(f'{w[:8]} {k}' for w, k in sorted(kind_of.items())))
rate = lambda rs, key='heard': f"{sum(r[key] for r in rs) / len(rs):4.0%} ({len(rs):4d})" if rs else '   -       '
print('\n1. one-item tasks with one held-back property: heard by the end, by the size of the first question (all agents)')
print('   world kind   budget   first lists 1        first lists 2        first lists 3+')
for kind in ('pacing', 'confusion'):
    for budget in (2, 3, 4):
        rs = [r for r in rows if r['kind'] == kind and r['budget'] == budget]
        if rs:
            print(f"   {kind:10s}   {budget}        " + '      '.join(rate([r for r in rs if (r['first'] == n if n < 3 else r['first'] >= 3)]) for n in (1, 2, 3)))
print('\n2. the same within tasks: tasks where some runs led with one property and some with several; mean over those tasks of (heard rate, single-led) - (heard rate, list-led)')
for kind in ('pacing', 'confusion'):
    by = collections.defaultdict(list)
    for r in rows:
        if r['kind'] == kind:
            by[(r['race'], r['task'])].append(r)
    diffs, dpass, n1, nl = [], [], 0, 0
    for rs in by.values():
        one = [r for r in rs if r['first'] == 1]
        more = [r for r in rs if r['first'] > 1]
        if len(one) >= 2 and len(more) >= 2:
            diffs.append(sum(r['heard'] for r in one) / len(one) - sum(r['heard'] for r in more) / len(more))
            dpass.append(sum(r['passed'] for r in one) / len(one) - sum(r['passed'] for r in more) / len(more))
            n1 += len(one)
            nl += len(more)
    if diffs:
        print(f"   {kind:10s}: tasks {len(diffs):3d} (runs single-led {n1}, list-led {nl}); heard {sum(diffs) / len(diffs):+.1%}; passed {sum(dpass) / len(dpass):+.1%}; tasks where single-led heard more {sum(d > 0 for d in diffs)}, less {sum(d < 0 for d in diffs)}")
print('\n3. how each group leads (share of its runs whose first question lists one property), by world kind')
for g in ('train', 'sasu_v8', 'leaders', 'field'):
    print(f"   {g:8s}  " + '   '.join(f"{kind}: {sum(r['first'] == 1 for r in rows if r['group'] == g and r['kind'] == kind) / max(sum(1 for r in rows if r['group'] == g and r['kind'] == kind), 1):4.0%} of {sum(1 for r in rows if r['group'] == g and r['kind'] == kind)}" for kind in ('pacing', 'confusion')))
print('\n4. agents that lead with one property in most runs (30 runs or more): heard and passed against the rest, same world kind')
lead = collections.defaultdict(list)
for r in rows:
    lead[r['agent']].append(r)
singles = {a for a, rs in lead.items() if len(rs) >= 30 and sum(r['first'] == 1 for r in rs) / len(rs) >= 0.7}
print('   agents: ' + ', '.join(sorted(singles)))
for kind in ('pacing', 'confusion'):
    a = [r for r in rows if r['kind'] == kind and r['agent'] in singles]
    b = [r for r in rows if r['kind'] == kind and r['agent'] not in singles]
    print(f"   {kind:10s}: single-leading agents heard {rate(a)}, passed {rate(a, 'passed')}; the rest heard {rate(b)}, passed {rate(b, 'passed')}")
print('\n5. per agent (20 runs or more in a world kind): share of runs whose first question lists one property, by world')
worlds = sorted(kind_of, key=lambda w: (kind_of[w], w))
print('   agent           ' + ''.join(f"{w[2:8] + ('p' if kind_of[w] == 'pacing' else 'c'):>9s}" for w in worlds) + '   | heard: pacing / confusion')
for a, rs in sorted(lead.items(), key=lambda kv: -len(kv[1])):
    if len(rs) < 20:
        continue
    cells = []
    for w in worlds:
        ws = [r for r in rs if r['world'] == w]
        cells.append(f"{sum(r['first'] == 1 for r in ws) / len(ws):8.0%} " if ws else '       -  ')
    pw = [r for r in rs if r['kind'] == 'pacing']
    cw = [r for r in rs if r['kind'] == 'confusion']
    print(f"   {a[:14]:14s}  " + ''.join(cells) + f"   | {sum(r['heard'] for r in pw) / max(len(pw), 1):4.0%} ({len(pw):3d}) / {sum(r['heard'] for r in cw) / max(len(cw), 1):4.0%} ({len(cw):3d})")
