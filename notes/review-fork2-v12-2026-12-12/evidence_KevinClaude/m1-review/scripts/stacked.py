"""Element-by-element test of M1's shopper specification against races 49-51 (curated exact-text reply pools).

For every parsed property question: its ordered (property, item) asks; each ask is a 'point' (held-back property for
the item that holds it), 'wrong' (held-back property asked of another item the shopper named), 'unmatched' (held-back
property, item words match no category the shopper used), 'noitem' (held-back property, no item named), 'decoy'
(property never held back in the task that got a no-preference reply when asked alone of the task in >= 2 runs), or
'other'. Reply classes: confused, nopref, pacing, ack (race 49), requirement (on an asked point / on another property).
"""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C

def status(task, prop, iw):
    held, cats = task['held'], task['cats']
    if prop not in held:
        return 'decoy' if prop in task.get('decoys', ()) else 'other'
    if task['shape'] == 'one':
        return 'point'
    if prop not in cats:
        return 'point?'
    if not iw:
        return 'noitem'
    if iw & cats[prop]:
        return 'point'
    if any(iw & cats[q] for q in cats):
        return 'wrong'
    return 'unmatched'

def flat(asks):
    return [(p, iw) for props, iw, _ in asks for p in props]

def prepare(race):
    runs, tasks = pickle.load(open(f'{C.CACHE}/asks{race}.pkl', 'rb'))
    # decoys: never-held properties that got a no-preference reply when asked alone, in >= 2 runs of the task
    alone_np = collections.defaultdict(collections.Counter)
    for r in runs:
        for asks, (kind, _) in zip(r['asks'], r['rc']):
            f = flat(asks)
            if len(f) == 1 and kind == 'nopref':
                alone_np[r['task']][f[0][0]] += 1
    for t, task in tasks.items():
        task['decoys'] = {p for p, n in alone_np[t].items() if n >= 2 and p not in task['held']}
    return runs, tasks

def reply_of(kind, props, f):
    if kind == 'requirement':
        names = [p for p, _ in f]
        hit = [i for i, p in enumerate(names) if p in props or any(p in q or q in p for q in props)]
        return ('answered', hit[0]) if hit else ('requirement, not asked', None)
    return (kind, None)

if __name__ == '__main__':
    for race in (49, 50, 51):
        runs, tasks = prepare(race)
        T = collections.defaultdict(collections.Counter)
        POS = collections.defaultdict(collections.Counter)
        TWO = collections.defaultdict(collections.Counter)
        WIDTH = collections.defaultdict(collections.Counter)
        for r in runs:
            task = tasks[r['task']]
            shape = task['shape']
            for asks, (kind, props) in zip(r['asks'], r['rc']):
                f = flat(asks)
                if not f:
                    continue
                st = [status(task, p, iw) for p, iw in f]
                npts = st.count('point')
                nsub = npts + st.count('decoy')
                rep, at = reply_of(kind, props, f)
                width = 'one property' if len(f) == 1 else 'two or more'
                cls = rep if rep != 'answered' else ('point answered' if st[at] == 'point' else f'answered ({st[at]})')
                # 1. by width and points named
                T[(shape, width, min(npts, 2), 'decoy' in st)][cls] += 1
                WIDTH[(shape, len(f) if len(f) < 4 else 4, 'no point' if npts == 0 else 'point')][cls] += 1
                # 2. questions naming two or more points
                if npts >= 2:
                    firstpt = st.index('point')
                    if rep == 'answered':
                        later = [i for i, s in enumerate(st) if s == 'point']
                        k = 'first-listed point answered' if at == firstpt else ('a later point answered' if st[at] == 'point' else f'other ask answered ({st[at]})')
                    else:
                        k = rep
                    TWO[(shape, 'all')][k] += 1
                    TWO[(shape, 'two or more subjects incl decoys')][k] += 1
                # 3. position effect: stacked questions with exactly one point
                if len(f) >= 2 and npts == 1:
                    i = st.index('point')
                    before = set(st[:i])
                    where = ('first' if i == 0 else
                             'after a decoy' if 'decoy' in before else
                             'after held-back asked of another item' if before & {'wrong', 'unmatched', 'noitem', 'point?'} else
                             'after non-subjects only')
                    k = ('point answered' if rep == 'answered' and at == i else
                         'another ask answered' if rep == 'answered' else rep)
                    POS[(shape, where)][k] += 1
                if len(f) == 1 and npts == 1:
                    POS[(shape, 'alone')]['point answered' if rep == 'answered' and st[at] == 'point' else rep] += 1
        def show(title, D, keyorder=None):
            print(f'  -- {title}')
            for k in sorted(D):
                c = D[k]; n = sum(c.values())
                print(f'     {str(k):70s} n={n:5d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common(6)))
        print(f'===== race {race}')
        show('replies by shape, width, points named (0/1/2+), decoy named', T)
        show('questions naming two or more points (item-matched)', TWO)
        show('one point in a stacked question, by position (and alone)', POS)
        show('replies by shape, number of properties (4 = 4+), point named', WIDTH)
