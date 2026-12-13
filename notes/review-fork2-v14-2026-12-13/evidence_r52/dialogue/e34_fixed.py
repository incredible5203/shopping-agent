"""E3-4 / E3-5 recomputed with heard_by_shape.py's definitions (original shopper_replies classes, held = heard in 2+
runs) but task shapes from a cart parser that reads race 52's whole-cart tools (field_divergence.load leaves every
w-8e8a order empty, so heard_by_shape.py classes all w-8e8a tasks 'one item'). Also the refined-class version.
Usage: python3 -I -B e34_fixed.py ANN_PKL"""
import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
by = collections.defaultdict(list)
for r in runs: by[r['task']].append(r)
for label, H, HD in (('original classes', 'heard', 'held'), ('refined classes', 'heard2', 'held2')):
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in runs:
        if r[HD]:
            per[(r['agent'], r['shape'])][r['task']].append(len(r[H] & r[HD]) / len(r[HD]))
    print('==', label)
    for name in ('train', 'sasu_v8', 'Curlew2'):
        for sh in ('one', 'several'):
            mine = per.get((name, sh), {}); ref = per.get(('sasu_v8', sh), {})
            share = sum(sum(v) for v in mine.values()) / sum(len(v) for v in mine.values())
            diffs = [sum(mine[t]) / len(mine[t]) - sum(ref[t]) / len(ref[t]) for t in mine if t in ref]
            print(f'   {name:8s} {sh:7s} heard {share:5.1%} ({len(mine)} tasks)  ' + (f'{sum(diffs) / len(diffs) * 100:+.1f} points vs sasu_v8' if name != 'sasu_v8' else ''))
