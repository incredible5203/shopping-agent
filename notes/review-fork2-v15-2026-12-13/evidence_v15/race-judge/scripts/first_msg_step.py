"""Step of the first shopper message and zero-message runs, per world, train / sasu_v8 / field median.
Usage: python3 -I -B first_msg_step.py PKL"""
import sys, pickle, collections, statistics, os
sys.dont_write_bytecode = True
runs = [r for r in pickle.load(open(sys.argv[1], 'rb')) if not r.get('missing')]
print('=====', os.path.basename(sys.argv[1]))
for w in sorted({r['world'] for r in runs}):
    g = [r for r in runs if r['world'] == w]
    zero = collections.Counter(r['agent'] for r in g if not [m for m in r['msgs'] if m['accepted']])
    first = collections.defaultdict(list)
    for r in g:
        acc = [m for m in r['msgs'] if m['accepted']]
        if acc:
            first[r['agent']].append(acc[0]['step'])
    fz = sorted(zero.values())
    print(f"  {w[:6]} zero-message runs: train {zero.get('train', 0)}, sasu_v8 {zero.get('sasu_v8', 0)}, field per agent median {statistics.median([zero.get(a, 0) for a in {r['agent'] for r in g}])}, max {max(zero.values()) if zero else 0}"
          f" | first-message step median: train {statistics.median(first['train']) if first['train'] else None}, sasu {statistics.median(first['sasu_v8'])}")
    zt = sorted({r['task'] for r in g if r['agent'] == 'train' and not [m for m in r['msgs'] if m['accepted']]})
    for t in zt:
        rr = [r for r in g if r['task'] == t]
        print(f"     {t}: zero-message runs by agent {dict(collections.Counter(r['agent'] for r in rr if not [m for m in r['msgs'] if m['accepted']]))}; steps used train {[r['steps'] for r in rr if r['agent']=='train']} sasu {[r['steps'] for r in rr if r['agent']=='sasu_v8']}")
