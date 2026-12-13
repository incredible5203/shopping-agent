"""Phase-2 study (e): asking again, and where the held-back property stands in the order of asking. Races 49-52.

Uses questions.instances (the reading of reveal_by_position.py).
  1. Per world: the reveal rate of a held-back property asked alone, listed first in a longer list, and listed later.
  2. A held-back property that was listed and not revealed: how often it is listed again later in the run, and
     the reveal rate then, by its place in the later question.
  3. One-item tasks with one held-back property: the rank of that property among the properties the run asked, in
     the order asked (1 = the first property of the first question), per group; and the share never asked.
  4. Questions that list two held-back properties: how many of them one reply states.
  5. What a run gains from hearing: the pass rate of one-item runs with one held-back property, heard or not.

usage: python3 -I -B reveal_reask.py CACHE_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import racedata as R  # noqa: E402
import questions as Q  # noqa: E402

CACHE = sys.argv[1]
rows = Q.instances(CACHE)
rate = lambda rs: f"{sum(r['revealed'] for r in rs) / len(rs):4.0%} ({len(rs):4d})" if rs else '   -       '
print('1. reveal rate of a held-back property, per world: asked alone / listed first of several / listed second or later')
for w in sorted({r['world'] for r in rows}):
    rs = [r for r in rows if r['world'] == w]
    budget = collections.Counter(r['budget'] for r in rs).most_common(1)[0][0]
    print(f"   race {rs[0]['race']} {w[:8]} (budget {budget}):  " + rate([r for r in rs if r['n'] == 1]) + '  /  ' + rate([r for r in rs if r['n'] > 1 and r['place'] == 1]) + '  /  ' + rate([r for r in rs if r['place'] > 1]))
rs = rows
print('   all worlds:                      ' + rate([r for r in rs if r['n'] == 1]) + '  /  ' + rate([r for r in rs if r['n'] > 1 and r['place'] == 1]) + '  /  ' + rate([r for r in rs if r['place'] > 1]))

by_run = collections.defaultdict(list)
for r in rows:
    by_run[(r['run'], r['prop'])].append(r)
again, first_miss = [], 0
for key, rs in by_run.items():
    rs.sort(key=lambda r: r['msg'])
    if rs[0]['revealed']:
        continue
    first_miss += 1
    later = [r for r in rs[1:]]
    if later:
        again.append((rs[0], later[0]))
print(f"\n2. a held-back property listed and not revealed at its first listing: {first_miss} instances; listed again later in the run: {len(again)} ({len(again) / max(first_miss, 1):.0%})")
print('   the later listing: alone ' + rate([b for a, b in again if b['n'] == 1]) + '; first of several ' + rate([b for a, b in again if b['n'] > 1 and b['place'] == 1]) + '; second or later ' + rate([b for a, b in again if b['place'] > 1]))
print('   by where it stood the first time: first of several ' + rate([b for a, b in again if a['place'] == 1 and a['n'] > 1]) + '; second or later ' + rate([b for a, b in again if a['place'] > 1]) + '; alone ' + rate([b for a, b in again if a['n'] == 1]))
print('   by group: share of first misses listed again, and the reveal rate then')
for g in ('train', 'sasu_v8', 'leaders', 'field'):
    miss = sum(1 for (run, prop), rs in by_run.items() if rs[0]['group'] == g and not rs[0]['revealed'])
    ag = [b for a, b in again if a['group'] == g]
    print(f"      {g:8s} first misses {miss:5d}; listed again {len(ag):4d} ({len(ag) / max(miss, 1):4.0%}); revealed then " + rate(ag))

print('\n3. one-item tasks with one held-back property: the rank of that property among the properties asked (in order), and never asked')
metas = []
for race in R.RACES:
    metas += pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))
print('   group      runs    rank 1   rank 2   rank 3   rank 4-6   rank 7+   never asked   | heard at all')
for g in ('train', 'sasu_v8', 'leaders', 'field'):
    ms = [m for m in metas if R.group_of(m['agent']) == g and m['shape'] == 'one' and len(m.get('held_spread') or ()) == 1]
    c = collections.Counter()
    heard = 0
    for m in ms:
        key = ((m['race'], m['agent'], m['task'], m['validator']), next(iter(m['held_spread'])))
        rs = by_run.get(key)
        rank = min(r['rank'] for r in rs) if rs else None
        c['never' if rank is None else '1' if rank == 1 else '2' if rank == 2 else '3' if rank == 3 else '4-6' if rank <= 6 else '7+'] += 1
        heard += bool(m['held_spread'] <= (m.get('heard_spread') or set()))
    n = max(len(ms), 1)
    print(f"   {g:8s}  {len(ms):5d}    {c['1'] / n:5.0%}    {c['2'] / n:5.0%}    {c['3'] / n:5.0%}     {c['4-6'] / n:5.0%}     {c['7+'] / n:5.0%}       {c['never'] / n:5.0%}       | {heard / n:5.0%}")

two = collections.defaultdict(list)
for r in rows:
    if r['n_held_listed'] >= 2:
        two[(r['run'], r['msg'])].append(r)
c = collections.Counter(sum(x['revealed'] for x in rs) for rs in two.values())
print(f"\n4. questions that list two or more held-back properties: {len(two)}; replies that state none {c[0]}, one {c[1]}, two or more {sum(v for k, v in c.items() if k >= 2)}")
firsts = [min(rs, key=lambda x: x['place']) for rs in two.values()]
seconds = [sorted(rs, key=lambda x: x['place'])[1] for rs in two.values()]
print('   the first-listed of them revealed ' + rate(firsts) + '; the second-listed ' + rate(seconds))

print('\n5. one-item runs with one held-back property: pass rate when it was heard / not heard')
for g in ('train', 'sasu_v8', 'leaders', 'field'):
    ms = [m for m in metas if R.group_of(m['agent']) == g and m['shape'] == 'one' and len(m.get('held_spread') or ()) == 1]
    h = [m for m in ms if m['held_spread'] <= (m.get('heard_spread') or set())]
    u = [m for m in ms if not m['held_spread'] <= (m.get('heard_spread') or set())]
    print(f"   {g:8s} heard: {sum(m['passed'] for m in h) / max(len(h), 1):4.0%} of {len(h):4d}   not heard: {sum(m['passed'] for m in u) / max(len(u), 1):4.0%} of {len(u):4d}")
