"""Re-listing: after a stacked question, are the properties listed after the first (left unanswered: the shopper's
reply addresses the first-listed one) listed again later, and does that draw out a held-back property?

Event = a question with 2+ properties whose reply is no preference or a requirement that names the first-listed
property only. 'Unanswered' = listed properties 2..n not named in the reply. Counted per agent: events, unanswered
properties, of them held-back (loose match), re-listed in a later question, re-listed and held-back, heard later.
Also task-paired: per run, the number of held-back properties heard only through a re-listing.

Usage: python3 -I relist_yield.py RACE [RACE ...]
"""
import collections, re, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import lib

def words(p):
    return {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall(r'[a-z0-9]+', p.lower())}
def loose(q, h):
    a, b = words(q), words(h)
    return bool(a) and bool(b) and (a <= b or b <= a)
NAMES = {'C': 'Curlew2', 'S': 'sasu_v8', 'T': 'train'}
for race in sys.argv[1:]:
    runs, by_task, task, pool, pw = lib.prep(race)
    print('====', race)
    per = collections.defaultdict(dict)
    for k in 'CST':
        c = collections.Counter()
        for r in runs:
            if lib.who(race, r) != k:
                continue
            held = task[r['task']]['held']
            m = r['msgs']
            gained = set()
            for i, e in enumerate(m):
                P = e['props']
                if len(P) < 2 or e['rclass'] not in ('no preference', 'requirement'):
                    continue
                if e['rclass'] == 'requirement' and not (any(loose(P[0], x) for x in e['rprops']) and not any(loose(p, x) for p in P[1:] for x in e['rprops'])):
                    continue
                c['events'] += 1
                for p in P[1:]:
                    c['unanswered'] += 1
                    hb = {h for h in held if loose(p, h)}
                    c['unanswered held-back'] += bool(hb)
                    later = [x for x in m[i + 1:] if p in x['props']]
                    if later:
                        c['re-listed'] += 1
                        c['re-listed held-back'] += bool(hb)
                        if hb and any(x['rclass'] == 'requirement' and any(loose(y, h) for y in x['rprops'] for h in hb) for x in later):
                            c['re-listed held-back, then heard'] += 1
                            gained |= hb
            per[k][r['task']] = per[k].get(r['task'], []) + [float(len(gained))]
        print(f'  {NAMES[k]:8s} ' + ', '.join(f'{a} {b}' for a, b in c.items()))
    for a, b in (('C', 'S'), ('C', 'T')):
        A = {t: sum(v) / len(v) for t, v in per[a].items()}
        B = {t: sum(v) / len(v) for t, v in per[b].items()}
        if A and B:
            print(f'  held-back heard through a re-listing, per run: {NAMES[a]} vs {NAMES[b]} {lib.fmt(lib.paired(A, B, reps=4000), digits=3)}')
