"""Independent task shape: per placed run, final cart size from the last cart view after the last cart mutation;
per task, the mode over passing runs (else over placed runs). Compare with c1-evidence pickle shape."""
import pickle, collections, sys
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-effect-range/'
E = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'

def final_cart_size(r):
    if not r['views']:
        return None
    last_view_step, v = r['views'][-1]
    last_mut = max((s for s, _, _ in r['muts']), default=-1)
    if last_view_step < last_mut:
        return None
    return sum(1 for q in v.values() if q > 0)

def shapes(runs):
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    out, src = {}, {}
    for t, g in by.items():
        p = [final_cart_size(r) for r in g if r['passed'] and r['term'] == 'placed_order']
        p = [x for x in p if x]
        if p:
            out[t] = collections.Counter(p).most_common(1)[0][0]; src[t] = ('pass', collections.Counter(p))
            continue
        q = [final_cart_size(r) for r in g if r['term'] == 'placed_order']
        q = [x for x in q if x]
        if q:
            out[t] = collections.Counter(q).most_common(1)[0][0]; src[t] = ('placed', collections.Counter(q))
        else:
            out[t] = 0; src[t] = ('none', None)
    return out, src

if __name__ == '__main__':
    for race in (49, 50, 51):
        runs = pickle.load(open(f'{W}mine{race}.pkl', 'rb'))
        placed = [r for r in runs if r['term'] == 'placed_order']
        cov = sum(final_cart_size(r) is not None for r in placed)
        sh, src = shapes(runs)
        ev = pickle.load(open(f'{E}race{race}.pkl', 'rb'))['shape']
        agree = sum((sh[t] > 1) == (ev.get(t, 0) > 1) for t in sh)
        exact = sum(sh[t] == ev.get(t) for t in sh)
        print(f'race {race}: placed {len(placed)}, with final cart view {cov}; tasks {len(sh)}; several (mine) {sum(v>1 for v in sh.values())}, '
              f'several (evidence) {sum(v>1 for v in ev.values())}; one-vs-several agree {agree}/{len(sh)}; exact size agree {exact}')
        for t in sh:
            if (sh[t] > 1) != (ev.get(t, 0) > 1) or sh[t] != ev.get(t):
                print('   differ', t, 'mine', sh[t], src[t], 'evidence', ev.get(t))
        print('   sources:', collections.Counter(s[0] for s in src.values()))
        print('   size dist (mine):', sorted(collections.Counter(sh.values()).items()))
