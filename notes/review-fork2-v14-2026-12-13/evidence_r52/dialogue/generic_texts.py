import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core
runs = pickle.load(open(sys.argv[1], 'rb'))
ctx = core.annotate(runs)
for w in sorted({r['world'] for r in runs}):
    c = collections.Counter()
    for r in runs:
        if r['world'] != w: continue
        for m in r['msgs']:
            if m['cls'] in ('generic other', 'unclassed'):
                c[(m['cls'], m['reply'])] += 1
    print('==', w, sum(c.values()), 'distinct', len(c))
    for (k, t), n in c.most_common(60):
        print(f'  {n:4d} {k[:7]} {t[:150]}')
