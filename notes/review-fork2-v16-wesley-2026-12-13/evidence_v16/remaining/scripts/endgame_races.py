"""Races 50-52, train vs sasu_v8: steps left at the first executed end call, and runs with no final order.
End tools per world = tool names of the last call of every run that placed an order or declined (field-wide).
Task step limit = the field's max step_count for the task. Input: the multi-race tool loader's pickles (my own
session's cache, built from the public harvests by mload.py). Usage: python3 -I -B endgame_races.py PKL..."""
import pickle, sys, collections, math
TR = {'train'}
def binom2(k, n):
    if n == 0: return 1.0
    p = sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n
    return min(1.0, 2 * p)
for path in sys.argv[1:]:
    runs = pickle.load(open(path, 'rb'))
    names = collections.Counter(r['agent'] for r in runs)
    endt = collections.defaultdict(set); lim = collections.defaultdict(int)
    for r in runs:
        lim[r['task']] = max(lim[r['task']], r['steps'] or 0)
        if r['term'] in ('placed_order', 'declined', 'no_purchase', 'refused') and r['tools']:
            endt[r['family']].add(r['tools'][-1][1])
    terms = collections.Counter(r['term'] for r in runs)
    print('==', path.split('/')[-1], 'agents', len(names), 'terms', dict(terms))
    print('   end tools per world', {k[:8]: sorted(v) for k, v in endt.items()})
    per = {}
    for a in ('train', 'sasu_v8'):
        c = collections.Counter(); bytask = collections.defaultdict(int)
        for r in runs:
            if r['agent'] != a: continue
            ends = [s for s, t in r['tools'] if t in endt[r['family']]]
            c['runs'] += 1
            if r['term'] not in ('placed_order',) and r['cat'] == 'did_not_finish':
                c['did_not_finish'] += 1
            if not ends:
                c['no_end'] += 1; continue
            left = lim[r['task']] - ends[0]
            c['left0' if left == 0 else 'left1' if left == 1 else 'left2+'] += 1
            if left == 0: bytask[r['task']] += 1
        per[a] = (c, bytask)
        print('  ', a, dict(c))
    t0, s0 = per['train'][0]['left0'], per['sasu_v8'][0]['left0']
    print('   first end with 0 left: train', t0, 'sasu', s0, 'two-sided binomial p (run level, rough)', round(binom2(min(t0, s0), t0 + s0), 3))
