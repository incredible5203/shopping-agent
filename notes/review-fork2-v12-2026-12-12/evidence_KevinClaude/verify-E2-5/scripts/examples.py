import pickle, json, collections, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/eps.pkl','rb'))
want = sys.argv[1:]
shown = collections.Counter()
for e in eps:
    for s in e['body']['interaction']:
        for c in s['calls']:
            n = c['tool_name']
            if n in want and shown[n] < 3:
                o = c.get('observation')
                if isinstance(o, dict) and set(o.keys()) & {'fasupo','rari','lozi','error','trouble','oops'}: continue
                shown[n] += 1
                print(n, json.dumps(c.get('args'))[:300], '=>', json.dumps(o)[:700])
