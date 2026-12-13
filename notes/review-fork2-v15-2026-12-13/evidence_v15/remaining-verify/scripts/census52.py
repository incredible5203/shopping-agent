"""Cart writes in the 5 steps before the first end call (steps fe-5..fe-1), per agent, race 52 cache."""
import sys, pickle, collections
sys.dont_write_bytecode = True
d = pickle.load(open(sys.argv[1], 'rb')); runs = d['runs']; TRAIN, SASU = sys.argv[2], sys.argv[3]
ENDS = {'order_end', 'TaskWrapUp', 'order_item', 'pass_request'}; CART = {'stash_to_basket', 'HoldToBasket', 'hold_item'}
per = collections.Counter(); runs_with = collections.Counter()
for r in runs:
    fe = next((e for e in r['ev'] if e[1] in ENDS), None)
    if not fe: continue
    k = sum(1 for e in r['ev'] if e[1] in CART and fe[0] - 5 <= e[0] < fe[0])
    per[r['aid']] += k
    runs_with[r['aid']] += k > 0
vals = sorted(per.values())
print('train', per[TRAIN], 'runs', runs_with[TRAIN], '| sasu', per[SASU], 'runs', runs_with[SASU], '| field range', vals[0], vals[-1], '| train rank (desc)', sorted(per.values(), reverse=True).index(per[TRAIN]) + 1, 'of', len(per))
