import pickle, collections, re, sys
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/'
def norm(s):
    s = s.lower().replace('&', 'and')
    s = re.sub(r'[^a-z0-9/ ]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()
def task_items(race):
    d = pickle.load(open(D + f'runs{race}.pkl', 'rb'))
    runs, pidcat = d['runs'], d['pidcat']
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    out = {}
    for t, g in by.items():
        fam = collections.Counter(r['family'] for r in g).most_common(1)[0][0]
        src = [r for r in g if r['passed'] and r['termination'] == 'placed_order' and r['cart']]
        how = 'passed'
        if not src:
            carts = collections.Counter(r['cart'] for r in g if r['termination'] == 'placed_order' and r['cart'])
            if carts:
                top = carts.most_common(1)[0][0]
                src = [r for r in g if r['cart'] == top]; how = 'modal'
            else:
                how = 'none'
        cc = collections.Counter()
        sizes = collections.Counter()
        for r in src:
            cats = {norm(pidcat[r['family']].get(pid, '?')) for pid in r['cart']}
            cc.update(cats)
            sizes[len(r['cart'])] += 1
        n = max(len(src), 1)
        cats = {c for c, k in cc.items() if k >= max(1, n / 2) and c != '?'}
        # task shape: modal cart size among placed runs
        allsizes = collections.Counter(len(r['cart']) for r in g if r['termination'] == 'placed_order' and r['cart'])
        shape = 'several' if allsizes and allsizes.most_common(1)[0][0] > 1 else 'one'
        out[t] = {'family': fam, 'cats': cats, 'how': how, 'shape': shape, 'n_src': len(src)}
    return out
if __name__ == '__main__':
    allc = {}
    items = {}
    for race in (49, 50, 51):
        d = pickle.load(open(D + f'runs{race}.pkl', 'rb'))
        allc[race] = {norm(c) for fam, m in d['pidcat'].items() for c in m.values()}
        items[race] = task_items(race)
        ti = items[race]
        print(race, 'tasks', len(ti), 'shape', collections.Counter(v['shape'] for v in ti.values()),
              'source', collections.Counter(v['how'] for v in ti.values()),
              'task items', sum(len(v['cats']) for v in ti.values()),
              'distinct item cats', len(set().union(*[v['cats'] for v in ti.values()])),
              'all catalogue cats seen', len(allc[race]))
    prior = allc[49] | allc[50]
    rows = [(t, c) for t, v in items[51].items() for c in v['cats']]
    print('race-51 task items', len(rows), 'with a 49-50 catalogue category', sum(c in prior for _, c in rows))
    print('race-51 tasks with any item in a 49-50 category', sum(any(c in prior for c in v['cats']) for v in items[51].values()))
    pickle.dump(items, open(D + 'task_items.pkl', 'wb'))
