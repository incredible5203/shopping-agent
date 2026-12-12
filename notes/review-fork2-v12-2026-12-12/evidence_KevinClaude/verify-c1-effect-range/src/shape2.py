"""Fallback for tasks without a final cart view: distinct p-ids in successful cart-mutating calls of passing (else placed) runs."""
import pickle, collections, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-effect-range/src')
from shape import final_cart_size
PID = re.compile(r'\bp-[0-9a-f]{12}\b')
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-effect-range/'
E = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'

def mut_union(r):
    ids = set()
    for s, name, args in r['muts']:
        ids |= set(PID.findall(json.dumps(args)))
    return len(ids)

def my_shape(runs):
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    out = {}
    for t, g in by.items():
        val = None
        for pool in ([r for r in g if r['passed'] and r['term'] == 'placed_order'], [r for r in g if r['term'] == 'placed_order']):
            p = [x for x in (final_cart_size(r) for r in pool) if x]
            if p:
                val = collections.Counter(p).most_common(1)[0][0]; break
        if val is None:
            for pool in ([r for r in g if r['passed'] and r['term'] == 'placed_order'], [r for r in g if r['term'] == 'placed_order']):
                p = [x for x in (mut_union(r) for r in pool) if x]
                if p:
                    val = collections.Counter(p).most_common(1)[0][0]; break
        out[t] = val or 0
    return out

if __name__ == '__main__':
    for race in (49, 50, 51):
        runs = pickle.load(open(f'{W}mine{race}.pkl', 'rb'))
        sh = my_shape(runs)
        ev = pickle.load(open(f'{E}race{race}.pkl', 'rb'))['shape']
        dis = [(t, sh[t], ev.get(t)) for t in sh if (sh[t] > 1) != (ev.get(t, 0) > 1)]
        print(f'race {race}: several mine {sum(v>1 for v in sh.values())} evidence {sum(v>1 for v in ev.values())}; disagreements {dis}')
        pickle.dump(sh, open(f'{W}shape{race}.pkl', 'wb'))
