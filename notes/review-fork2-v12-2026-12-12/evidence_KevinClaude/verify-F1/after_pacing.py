import sys, pickle, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1')
import shopper_replies as S
import race_process_probe as P
from pacing_pool import POOL
race = sys.argv[1]
runs = pickle.load(open(race + '.pkl', 'rb'))
pool = set(POOL[race])
c = collections.Counter(); shown = 0
for r in runs:
    idx = [i for i, (m, rep) in enumerate(r['pairs']) if S.key(rep) in pool]
    if not idx: continue
    rest = r['pairs'][idx[0] + 1:]
    c['paced runs'] += 1
    c['paced runs with later messages'] += bool(rest)
    c['later messages'] += len(rest)
    c['later widths'] += 0
    for m, rep in rest:
        c[('w', min(len(P.asked_properties(m)), 3))] += 1
    if rest and shown < 4 and r['agent'] in ('sasu_v8',):
        shown += 1
        print('---', r['agent'], r['task'])
        for m, rep in r['pairs']:
            print('   Q:', m[:150]); print('   A:', rep[:120])
print(race, dict(c))
