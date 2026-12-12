import sys, pickle, collections, re
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1')
import shopper_replies as S
from pacing_pool import POOL
race = sys.argv[1]
runs = pickle.load(open(race + '.pkl', 'rb'))
pool = set(POOL[race])
tasks = collections.defaultdict(set); count = collections.Counter()
for r in runs:
    for _, rep in r['pairs']:
        k = S.key(rep); tasks[k].add(r['task']); count[k] += 1
pat = re.compile(r"one at a time|one question|single|in turn|the first|just one|one thing|one matter|separately|apiece|stack|lone|pace|in sequence|singly|one subject|split that", re.I)
hits = [(count[k], len(tasks[k]), k) for k in tasks if len(tasks[k]) < 5 and pat.search(k)]
hits.sort(reverse=True)
print(race, 'non-generic replies with pacing-like words:', len(hits), 'texts,', sum(h[0] for h in hits), 'replies')
for n, t, k in hits[:25]:
    print(f'  {n:3d} {t:2d} {k[:220]}')
# pool texts that are pool substrings of longer replies
sub = collections.Counter()
for k in tasks:
    if k not in pool and any(p in k for p in pool):
        sub[k] += count[k]
print('replies containing a pool text plus more:', len(sub), sum(sub.values()))
for k, n in sub.most_common(10):
    print('   ', n, k[:250])
