import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/scripts')
import lib
for race in (49, 50, 51):
    runs = lib.load(race)
    gen, fam, cnt, tasks = lib.pools(runs)
    per = collections.defaultdict(collections.Counter)
    for k, lab in gen.items():
        per[fam[k]][lab] += 1
    print(race, {f: dict(c) for f, c in per.items()})
    for k, lab in gen.items():
        if lab == 'UNLABELED':
            print('   UNLABELED', k)
    if '-v' in sys.argv:
        for f in per:
            for lab in ('pacing', 'confused', 'nopref', 'ack'):
                for k in [k for k in gen if fam[k] == f and gen[k] == lab]:
                    print(f'   {f} {lab:8s} | {k[:120]}')
