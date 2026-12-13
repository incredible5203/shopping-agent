"""Does a question that names a held-back property draw it out, by question width, listed position and world type?

Event = one question naming at least one of the task's held-back properties not yet heard in the run (loose match,
analyze.py). Drawn out = the reply is a requirement reply naming one of those properties.
Part A pools the whole field (each race); part B splits by agent (Curlew2, sasu_v8, train), with task-paired
conversion rates per race (per task: share of such questions that drew a held-back property out).

Usage: python3 -I conversion.py RACE [RACE ...]
"""
import collections
import re
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import lib  # noqa: E402


def words(p):
    return {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall(r'[a-z0-9]+', p.lower())}


def loose(q, h):
    a, b = words(q), words(h)
    return bool(a) and bool(b) and (a <= b or b <= a)


NAMES = {'C': 'Curlew2', 'S': 'sasu_v8', 'T': 'train'}
for race in sys.argv[1:]:
    runs, by_task, task, pool, pw = lib.prep(race)
    print(f'==== {race}')
    tab = collections.defaultdict(lambda: [0, 0])
    pos = collections.defaultdict(lambda: [0, 0])
    ag = collections.defaultdict(lambda: collections.defaultdict(list))
    agw = collections.defaultdict(lambda: [0, 0])
    for r in runs:
        held = task[r['task']]['held']
        if not held:
            continue
        k = lib.who(race, r)
        got = set()
        wt = 'pacing' if r['world'] in pw else 'non-pacing'
        shp = task[r['task']]['shape']
        for e in r['msgs']:
            P = e['props']
            if not P:
                continue
            open_held = {h for h in held - got if any(loose(p, h) for p in P)}
            if not open_held:
                continue
            hit = e['rclass'] == 'requirement' and any(any(loose(x, h) for x in e['rprops']) for h in open_held)
            w = len(P)
            b = '1' if w == 1 else '2' if w == 2 else '3' if w == 3 else '4-5' if w <= 5 else '6+'
            tab[(wt, shp, b)][0] += 1
            tab[(wt, shp, b)][1] += hit
            if len(open_held) == 1 and w > 1:
                h = next(iter(open_held))
                i = next(j for j, p in enumerate(P) if loose(p, h))
                pos[(wt, 'first' if i == 0 else 'later')][0] += 1
                pos[(wt, 'first' if i == 0 else 'later')][1] += hit
            if k:
                ag[(k, wt)][r['task']].append(float(hit))
                agw[(k, wt, b)][0] += 1
                agw[(k, wt, b)][1] += hit
            if e['rclass'] == 'requirement':
                got |= {h for h in held if any(loose(x, h) for x in e['rprops'])}
    print('  A. field: questions naming an unheard held-back property -> drawn out (by world type, item count, width)')
    for wt in ('non-pacing', 'pacing'):
        for shp in ('one', 'several'):
            cells = [f'w{b}: {tab[(wt, shp, b)][1]}/{tab[(wt, shp, b)][0]} = {tab[(wt, shp, b)][1] / tab[(wt, shp, b)][0]:.0%}'
                     for b in ('1', '2', '3', '4-5', '6+') if tab[(wt, shp, b)][0]]
            if cells:
                print(f'    {wt:10s} {shp:7s} ' + ' | '.join(cells))
        cells = [f'{p}: {pos[(wt, p)][1]}/{pos[(wt, p)][0]} = {pos[(wt, p)][1] / max(pos[(wt, p)][0], 1):.0%}' for p in ('first', 'later') if pos[(wt, p)][0]]
        if cells:
            print(f'    {wt:10s} stacked question, one unheard held-back listed, its position: ' + ' | '.join(cells))
    print('  B. by agent (events) and task-paired conversion')
    for wt in ('non-pacing', 'pacing'):
        for k in 'CST':
            cells = [f'w{b}: {agw[(k, wt, b)][1]}/{agw[(k, wt, b)][0]}' for b in ('1', '2', '3', '4-5', '6+') if agw[(k, wt, b)][0]]
            tot = [sum(agw[(k, wt, b)][i] for b in ('1', '2', '3', '4-5', '6+')) for i in (0, 1)]
            if tot[0]:
                print(f'    {wt:10s} {NAMES[k]:8s} drawn out {tot[1]}/{tot[0]} = {tot[1] / tot[0]:.0%}   ' + ' | '.join(cells))
        for a, b in (('C', 'S'), ('C', 'T')):
            A = {t: sum(v) / len(v) for t, v in ag[(a, wt)].items()}
            B = {t: sum(v) / len(v) for t, v in ag[(b, wt)].items()}
            if A and B:
                print(f'    {wt:10s} conversion {NAMES[a]} vs {NAMES[b]} {lib.fmt(lib.paired(A, B, reps=4000), pct=True)}')

    # C. lead choice: is the first-listed property an unheard held-back one?
    print('  C. lead choice: share of questions whose first-listed property is an unheard held-back property (tasks with one); '
          'share of a run\'s held-back properties ever listed first')
    lead = collections.defaultdict(lambda: collections.defaultdict(list))
    first_cov = collections.defaultdict(dict)
    for r in runs:
        k = lib.who(race, r)
        held = task[r['task']]['held']
        if not k or not held:
            continue
        got, firsts = set(), set()
        for e in r['msgs']:
            if not e['props']:
                continue
            open_held = held - got
            lead[k][r['task']].append(float(any(loose(e['props'][0], h) for h in open_held)))
            firsts |= {h for h in held if loose(e['props'][0], h)}
            if e['rclass'] == 'requirement':
                got |= {h for h in held if any(loose(x, h) for x in e['rprops'])}
        first_cov[k].setdefault(r['task'], []).append(len(firsts) / len(held))
    for a, b in (('C', 'S'), ('C', 'T')):
        A = {t: sum(v) / len(v) for t, v in lead[a].items()}
        B = {t: sum(v) / len(v) for t, v in lead[b].items()}
        if A and B:
            print(f'    lead is held-back   {NAMES[a]} vs {NAMES[b]} {lib.fmt(lib.paired(A, B, reps=4000), pct=True)}')
        A = {t: sum(v) / len(v) for t, v in first_cov[a].items()}
        B = {t: sum(v) / len(v) for t, v in first_cov[b].items()}
        if A and B:
            print(f'    held listed first   {NAMES[a]} vs {NAMES[b]} {lib.fmt(lib.paired(A, B, reps=4000), pct=True)}')
