import sys, pickle, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1')
import shopper_replies as S
import race_process_probe as P
from pacing_pool import POOL
for race in ('race49', 'race50', 'race51'):
    runs = pickle.load(open(race + '.pkl', 'rb'))
    pool = set(POOL[race])
    per = collections.Counter()
    after = collections.Counter()
    for r in runs:
        idx = [i for i, (m, rep) in enumerate(r['pairs']) if S.key(rep) in pool]
        per[min(len(idx), 3)] += 1
        if idx:
            # stacked questions sent after the first pacing reply, and how many of them were paced
            later = [(m, rep) for m, rep in r['pairs'][idx[0] + 1:] if len(P.asked_properties(m)) >= 2]
            after['later stacked'] += len(later)
            after['later stacked paced'] += sum(S.key(rep) in pool for m, rep in later)
    print(race, 'runs by number of pacing replies', dict(sorted(per.items())), '| stacked questions after a first pacing reply:', after['later stacked'], 'paced', after['later stacked paced'])
