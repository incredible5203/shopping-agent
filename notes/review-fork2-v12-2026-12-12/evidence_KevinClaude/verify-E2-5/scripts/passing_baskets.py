import pickle, json, collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/scripts')
from trace import *
tasks = sys.argv[1:]
for t in tasks:
    print('==', t)
    c = collections.Counter(); who = collections.defaultdict(list); fails = collections.Counter()
    for e in eps:
        if e['task'] != t: continue
        b = e['body']; rows = track(calls_of(b))
        fp = final_purchase(b, rows)
        if b['passed']:
            key = tuple(sorted(fp.items())) if fp else ('DECLINE',)
            c[key] += 1; who[key].append(e['agent'] + '@' + e['val'][:4])
        else:
            fails[b['termination_code']] += 1
    for k, v in c.most_common(): print('  PASS', v, k, who[k][:6])
    print('  fails by ending', dict(fails))
