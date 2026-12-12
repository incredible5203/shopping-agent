import pickle, collections, sys
eps = pickle.load(open(sys.argv[1], 'rb'))
mx = collections.defaultdict(int); cnt = collections.defaultdict(collections.Counter)
for e in eps:
    t = e['task']; s = e['body']['step_count']
    mx[t] = max(mx[t], s); cnt[t][s] += 1
dist = collections.Counter(mx.values())
print('distribution of per-task max step_count:', sorted(dist.items()))
# how many runs reach the max on each task
reach = collections.Counter()
for t in mx:
    reach[(mx[t], cnt[t][mx[t]])] += 1
print(sorted(reach.items()))
