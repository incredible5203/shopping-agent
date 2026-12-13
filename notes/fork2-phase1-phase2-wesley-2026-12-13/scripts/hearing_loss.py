"""Phase-2 study (c): where a held-back property is lost, races 49-52.

For every run and every property the task holds back (as the field's replies show: g1_race_measures' spread
classifier), one of: heard; asked and not heard (a question named it, no reply stated it); never asked. Split by
one-item and several-item tasks and by group. Also: messages used against the world's budget, questions that named
more than one property, and what the reply to an unheard question was (a stock reply that recurs across tasks, or
something else).

usage: python3 -I -B hearing_loss.py CACHE_DIR
"""
import collections
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import racedata as R  # noqa: E402

CACHE = sys.argv[1]
words = lambda s: set(re.findall(r'[a-z0-9]+', str(s).lower()))
rows, n_agent = [], collections.Counter()
for race in R.RACES:
    runs, _, _ = R.load(race, CACHE)
    meta = {(m['agent'], m['task'], m['validator']): m for m in pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))}
    for g, n in collections.Counter(R.group_of(a) for a in {r['agent'] for r in runs}).items():
        n_agent[g] += n
    reply_tasks = collections.defaultdict(set)
    for r in runs:
        for _, q, a in r['msgs']:
            reply_tasks[' '.join(str(a).lower().split())].add(r['task'])
    for r in runs:
        m = meta.get((r['agent'], r['task'], r['validator']))
        if not m:
            continue
        held, heard = m.get('held_spread') or set(), m.get('heard_spread') or set()
        qs = [(str(q), str(a)) for _, q, a in r['msgs']]
        for p in held:
            pw = words(p)
            named = [(q, a) for q, a in qs if pw and pw <= words(q)]
            state = 'heard' if p in heard else 'asked, not heard' if named else 'never asked'
            stock = sum(len(reply_tasks[' '.join(a.lower().split())]) >= 5 for _, a in named)
            rows.append(dict(race=race, group=R.group_of(r['agent']), shape=m['shape'], state=state, passed=r['passed'], budget=m.get('budget'), msgs=len(qs),
                             named=len(named), stock=stock, multi=sum(bool(re.search(r',| or ', q)) for q, _ in named)))
print('held-back properties by what became of them (share of the property instances of each group)')
print('   shape     group      instances   heard   asked, not heard   never asked   | of never asked: runs with a message left unused')
for shape in ('one', 'several'):
    for g in ('train', 'sasu_v8', 'leaders', 'field'):
        rs = [r for r in rows if r['shape'] == shape and r['group'] == g]
        if not rs:
            continue
        c = collections.Counter(r['state'] for r in rs)
        na = [r for r in rs if r['state'] == 'never asked']
        spare = sum(1 for r in na if r['budget'] and r['msgs'] < r['budget'])
        print(f"   {shape:8s}  {g:8s}  {len(rs):6d}      {c['heard'] / len(rs):5.0%}        {c['asked, not heard'] / len(rs):5.0%}           {c['never asked'] / len(rs):5.0%}        | {spare / max(len(na), 1):5.0%}")
print('\n"asked, not heard": what the question and its reply were')
print('   shape     group      instances   the question named several properties   every reply to it was a stock reply (recurs in 5 or more tasks)')
for shape in ('one', 'several'):
    for g in ('train', 'sasu_v8', 'leaders', 'field'):
        rs = [r for r in rows if r['shape'] == shape and r['group'] == g and r['state'] == 'asked, not heard']
        if rs:
            print(f"   {shape:8s}  {g:8s}  {len(rs):6d}        {sum(r['multi'] > 0 for r in rs) / len(rs):5.0%}                                  {sum(r['stock'] == r['named'] for r in rs) / len(rs):5.0%}")
print('\npass rate of the run by what became of its held-back properties (runs with exactly one held-back property)')
