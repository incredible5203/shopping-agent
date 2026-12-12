import pickle, collections, sys, json
eps = pickle.load(open(sys.argv[1], 'rb'))
c = collections.Counter(); keys = collections.defaultdict(collections.Counter); withmsg = collections.Counter()
sample = {}
for e in eps:
    for s in e['steps']:
        t = s['tool']
        c[(e['race'], t)] += 1
        if s['msg'] is not None or s['reply'] is not None:
            withmsg[(e['race'], t)] += 1
        if isinstance(s['args'], dict):
            keys[(e['race'], t)][tuple(sorted(s['args'].keys()))] += 1
        if (e['race'], t) not in sample:
            sample[(e['race'], t)] = (str(s['args'])[:150], str(s['obs'])[:200])
for k in sorted(c, key=lambda k: (k[0], str(k[1]))):
    print(k, c[k], 'msg', withmsg[k], keys[k].most_common(2), '|', sample[k][0], '|', sample[k][1][:160])
