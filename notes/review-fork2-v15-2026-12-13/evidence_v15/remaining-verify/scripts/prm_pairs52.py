"""Race 52: per task, PRM and pass for train vs sasu by validator; list tasks that differ; dump train/sasu messages
(with step index relative to first cart write) for those tasks."""
import sys, pickle, collections, json
sys.dont_write_bytecode = True
d = pickle.load(open(sys.argv[1], 'rb')); runs = d['runs']; TRAIN, SASU = sys.argv[2], sys.argv[3]
ASK = {'message', 'BuyerSay', 'ask_shopper'}; CART = {'stash_to_basket', 'HoldToBasket', 'hold_item'}
by = collections.defaultdict(dict)
for r in runs:
    if r['aid'] in (TRAIN, SASU):
        by[r['task']][('train' if r['aid'] == TRAIN else 'sasu', r['val'][:6])] = r
tot = collections.Counter()
diff = []
for t, x in by.items():
    tp = sum(1 for (a, v), r in x.items() if a == 'train' and r.get('fail') == 'process_requirement_missed')
    sp = sum(1 for (a, v), r in x.items() if a == 'sasu' and r.get('fail') == 'process_requirement_missed')
    tot['train_prm'] += tp; tot['sasu_prm'] += sp
    if tp != sp: diff.append((t, tp, sp))
    # shared validator
    for (a, v), r in x.items():
        if v == '5FRa6j': tot[a + '_5FRa6j_prm'] += r.get('fail') == 'process_requirement_missed'
print(dict(tot))
print('tasks train PRM < sasu PRM:', sum(1 for t, a, b in diff if a < b), ' runs', sum(b - a for t, a, b in diff if a < b))
print('tasks train PRM > sasu PRM:', sum(1 for t, a, b in diff if a > b), ' runs', sum(a - b for t, a, b in diff if a > b))
def msgs(r):
    ev = r.get('ev', [])
    first_cart = next((e[0] for e in ev if e[1] in CART), None)
    out = []
    for e in ev:
        if e[1] in ASK:
            txt = next((v for v in (e[2] or {}).values() if isinstance(v, str)), '')
            rep = e[3].get('value') if isinstance(e[3], dict) else e[3]
            out.append(f"    [{e[0]}{'<cart' if first_cart is None or e[0] < first_cart else '>cart'}] {txt[:150]} || {str(rep)[:110]}")
    return out
for t, a, b in sorted(diff, key=lambda z: z[1] - z[2]):
    print('=' * 70); print(t, 'train PRM', a, 'sasu PRM', b, next(iter(by[t].values()))['fam'][:6])
    for k in sorted(by[t]):
        r = by[t][k]; print('  ', k, r['verdict'], r.get('fail')); print('\n'.join(msgs(r)))
