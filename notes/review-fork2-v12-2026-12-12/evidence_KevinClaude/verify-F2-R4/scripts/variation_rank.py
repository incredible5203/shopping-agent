# Context check for the finding's recommended alternative: rank an item's candidate properties by observed variation
# (distinct values among that category's products seen in the task), vs the generic 49-50 prior and random.
import pickle, collections, re, sys
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/'
sys.path.insert(0, D + 'scripts')
from task_items import norm
MIN = 2
held = pickle.load(open(D + f'heldpairs_min{MIN}.pkl', 'rb'))
glob_prior = collections.Counter()
for race in (49, 50):
    for t, item, p, _ in held[race]:
        glob_prior[p] += 1
def credit(score, cands, p, k):
    sp = score[p]
    higher = sum(1 for c in cands if score[c] > sp)
    ties = sum(1 for c in cands if score[c] == sp)
    slots = max(0, k - higher)
    return min(1.0, slots / ties) if slots > 0 else 0.0
for race in (49, 50, 51):
    runs = pickle.load(open(D + f'runs{race}.pkl', 'rb'))
    pidcat = runs['pidcat']
    taskpids = pickle.load(open(D + f'props{race}.pkl', 'rb'))['taskpids']
    pv = pickle.load(open(D + f'propvals{race}.pkl', 'rb'))
    items = pickle.load(open(D + 'task_items.pkl', 'rb'))[race]
    res = collections.defaultdict(float); m = 0
    for t, item, p, shape in held[race]:
        fam = items[t]['family']
        vals = collections.defaultdict(set)
        for pid in taskpids.get(t, ()):
            if norm(pidcat.get(fam, {}).get(pid, '')) == item:
                for k, v in pv.get(fam, {}).get(pid, {}).items():
                    if k != 'options': vals[k].add(v)
        cands = set(vals)
        if p not in cands or len(cands) < 2:
            continue
        m += 1
        var = {c: len(vals[c]) for c in cands}
        pri = {c: glob_prior.get(c, 0) for c in cands}
        for k in (1, 3):
            res[('variation', k)] += credit(var, cands, p, k)
            res[('random', k)] += min(1.0, k / len(cands))
            if race == 51:
                res[('prior49-50', k)] += credit(pri, cands, p, k)
    print(f'race {race}: held-back pairs with the property among the item candidates {m}; ' +
          '; '.join(f'{a} top-{k} {v / max(m, 1):.1%}' for (a, k), v in sorted(res.items())))
