import sys, pickle, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1')
import shopper_replies as S
import race_process_probe as P
from pacing_pool import POOL, FALSE
for race in ('race49', 'race51'):
    runs = pickle.load(open(race + '.pkl', 'rb'))
    missed = [t for t in POOL[race] if S.generic_class(t) != 'pacing'] + FALSE.get(race, [])
    for t in missed:
        w = collections.Counter()
        for r in runs:
            for m, rep in r['pairs']:
                if S.key(rep) == t:
                    w[min(len(P.asked_properties(m)), 2)] += 1
        print(race, 'repo class:', S.generic_class(t), '| after width 0/1/2+:', w[0], w[1], w[2], '|', t[:90])
