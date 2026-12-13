"""Phase-2 study (b): declines on one-item tasks that some run passed by ordering (races 49-52).

For each such decline: where the accepted listing stood in the run (never shown; shown, not opened; opened, not
carted; carted), the note the agent gave when it declined, the questions it sent and what it heard. Counts per group
and the notes of sasu_v8 and train in full, so the reason can be read.

usage: python3 -I -B decline_notes.py CACHE_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import racedata as R  # noqa: E402

CACHE = sys.argv[1]
rows, n_agent = [], collections.Counter()
for race in R.RACES:
    runs, _, _ = R.load(race, CACHE)
    meta = {(m['agent'], m['task'], m['validator']): m for m in pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))}
    for g, n in collections.Counter(R.group_of(a) for a in {r['agent'] for r in runs}).items():
        n_agent[g] += n
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    for t, g in by.items():
        accepted = collections.Counter(i for r in g if r['passed'] and r['term'] == 'placed_order' for i in r['final'])
        if not accepted:
            continue
        for r in g:
            m = meta.get((r['agent'], r['task'], r['validator']))
            if not m or m['shape'] != 'one' or r['term'] != 'declined' or r['passed']:
                continue
            stage = 'carted' if any(i in r['carted'] for i in accepted) else 'opened, not carted' if any(i in r['opened'] for i in accepted) else \
                'shown, not opened' if any(i in r['shown'] for i in accepted) else 'never shown'
            held, heard = m.get('held_spread') or set(), m.get('heard_spread') or set()
            note = r['notes'][-1][2] if r['notes'] else ''
            rows.append(dict(race=race, group=R.group_of(r['agent']), agent=r['agent'], task=t, stage=stage, note=note, held=sorted(held), heard=sorted(heard & held),
                             full=(not held) or held <= heard, left=(m['limit'] - m['first_end_step']) if m.get('limit') and m.get('first_end_step') else None,
                             msgs=[(q or '')[:110] + ' -> ' + (a or '')[:90] for _, q, a in r['msgs']], opened=len(r['opened']), shown=len(r['shown']),
                             passers=m['task_passers'], runs=m['task_runs']))
print('declines on passable one-item tasks, runs per agent and race, by where the accepted listing stood')
print('   group     agent-races   never shown   shown, not opened   opened, not carted   carted    all    with every held-back property heard')
for g in ('train', 'sasu_v8', 'leaders', 'field'):
    rs = [r for r in rows if r['group'] == g]
    c = collections.Counter(r['stage'] for r in rs)
    k = n_agent[g]
    print(f"   {g:8s}  {k:6d}          {c['never shown'] / k:5.2f}          {c['shown, not opened'] / k:5.2f}               {c['opened, not carted'] / k:5.2f}          {c['carted'] / k:5.2f}   {len(rs) / k:5.2f}        {sum(r['full'] for r in rs) / k:5.2f}")
print('\nby the task\'s pass share among harvested runs: declines of sasu_v8 on tasks that X of the runs passed')
for lo, hi in ((0, 0.15), (0.15, 0.4), (0.4, 0.7), (0.7, 1.01)):
    rs = [r for r in rows if r['group'] == 'sasu_v8' and lo <= r['passers'] / r['runs'] < hi]
    print(f"   pass share {lo:.2f}-{hi:.2f}: {len(rs)} declines; stages {dict(collections.Counter(r['stage'] for r in rs))}")
print('\nnotes of sasu_v8 and train:')
for r in sorted(rows, key=lambda r: (r['stage'], r['race'], r['agent'], r['task'])):
    if r['group'] in ('sasu_v8', 'train') and r['stage'] != 'never shown':
        print(f"\n-- race {r['race']} {r['agent']} {r['task']} [{r['stage']}] left {r['left']}; task passed by {r['passers']}/{r['runs']}; held-back {r['held']} heard {r['heard']}; opened {r['opened']}, shown {r['shown']}")
        for m in r['msgs']:
            print('     Q/A:', m)
        print('     note:', r['note'][:500])
