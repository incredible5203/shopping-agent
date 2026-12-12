import pickle, collections, json, re, sys, random
eps = pickle.load(open('eps51.pkl', 'rb'))
rep = collections.Counter(); rtask = collections.defaultdict(set)
for e in eps:
    b = e['body']
    for s in b['interaction']:
        r = s.get('shopper_message')
        if r: rep[r] += 1; rtask[r].add(b['task_id'])
generic = {r for r in rep if len(rtask[r]) >= 5}
spec = [r for r in rep if r not in generic]
print('distinct', len(rep), 'generic(>=5 tasks)', len(generic), 'specific', len(spec))
pickle.dump((rep, {k: sorted(v) for k, v in rtask.items()}, generic), open('replies51.pkl', 'wb'))
random.seed(7)
for r in random.sample(spec, 80): print(len(rtask[r]), rep[r], '|', r[:300])
