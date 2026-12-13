"""Field association: on tasks with a held-back property, placed orders by (every held-back property named in some
question, loose) x (every held-back property heard), with process-miss and pass rates. Also, within tasks: runs that
named all but did not hear all vs runs that named not all and did not hear all (task-paired).

Usage: python3 -I named_vs_heard.py RACE [RACE ...]
"""
import collections, re, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import lib

def words(p):
    return {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall(r'[a-z0-9]+', p.lower())}
def loose(q, h):
    a, b = words(q), words(h)
    return bool(a) and bool(b) and (a <= b or b <= a)

for race in sys.argv[1:]:
    runs, by_task, task, pool, pw = lib.prep(race)
    print('====', race)
    for shp in ('one', 'several'):
        tab = collections.defaultdict(lambda: [0, 0, 0])
        within = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in runs:
            t = task[r['task']]
            if not t['held'] or t['shape'] != shp or r['term'] != 'placed_order':
                continue
            asked = [p for e in r['msgs'] for p in e['props']]
            named = all(any(loose(q, h) for q in asked) for h in t['held'])
            heard = t['held'] <= r['heard']
            key = ('named all' if named else 'named not all', 'heard all' if heard else 'heard not all')
            tab[key][0] += 1
            tab[key][1] += r['cat'] == 'process_requirement_missed'
            tab[key][2] += r['passed']
            if not heard:
                within[key[0]][r['task']].append(float(r['cat'] == 'process_requirement_missed'))
        print(f'  {shp}-item tasks with a held-back property, placed orders (field):')
        for k in sorted(tab):
            n, pm, ps = tab[k]
            print(f'     {k[0]:14s} {k[1]:14s} n={n:4d} process miss {pm / n:5.0%}  passed {ps / n:5.0%}')
        A = {t: sum(v) / len(v) for t, v in within['named all'].items()}
        B = {t: sum(v) / len(v) for t, v in within['named not all'].items()}
        res = lib.paired(A, B, reps=4000)
        print(f'     not heard all: process-miss rate, named all vs named not all, same task: {lib.fmt(res, pct=True)}')
