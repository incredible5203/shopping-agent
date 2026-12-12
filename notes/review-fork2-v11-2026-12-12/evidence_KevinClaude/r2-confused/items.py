"""Item count per task with round-1 rule (paired50/paired.py:9-16): modal cart size among passed placed orders, else among placed orders."""
import pickle, collections
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
def itemcount(race):
    E = pickle.load(open(HERE + f'e{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for e in E: by[e['task']].append(e)
    ic = {}
    for t, g in by.items():
        pc = [len(e['cart']) for e in g if e['passed'] and e['term'] == 'placed_order' and e['cart']]
        if not pc: pc = [len(e['cart']) for e in g if e['term'] == 'placed_order' and e['cart']]
        ic[t] = collections.Counter(pc).most_common(1)[0][0] if pc else None
    return ic
if __name__ == '__main__':
    ic50 = itemcount(50)
    old = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/paired50/itemcount.pkl', 'rb'))
    print('race50 agree with round-1 itemcount.pkl:', sum(ic50[t] == old.get(t) for t in ic50), 'of', len(ic50), [ (t, ic50[t], old.get(t)) for t in ic50 if ic50[t] != old.get(t)])
    ic49 = itemcount(49)
    pickle.dump({50: old, 49: ic49}, open(HERE + 'itemcount.pkl', 'wb'))
    for r, ic in ((50, old), (49, ic49)):
        print(r, collections.Counter(ic.values()), 'multi', sum((v or 1) >= 2 for v in ic.values()))
