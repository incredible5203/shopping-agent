"""Survey shopper replies and observation shapes in races 49/50 (read-only)."""
import pickle, collections, json, re, sys
race=int(sys.argv[1])
eps=pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps{race}.pkl','rb'))
rep=collections.Counter(); keys=collections.Counter(); tools=collections.Counter()
for e in eps:
    b=e['body']
    if not b: continue
    for s in b['interaction']:
        if s.get('shopper_message'): rep[s['shopper_message']]+=1
        for c in s['calls']:
            o=c['observation']
            if isinstance(o,dict):
                keys[tuple(sorted(o.keys()))[:8]]+=1
            else: keys[type(o).__name__]+=1
print(len(rep),'distinct replies', sum(rep.values()))
for r,n in rep.most_common(40): print(n, r[:160])
print('---- rare replies sample')
import random; random.seed(1)
rare=[r for r,n in rep.items() if n<=3]
for r in random.sample(rare,min(40,len(rare))): print(' ', r[:200])
print('---- obs key shapes')
for k,n in keys.most_common(40): print(n,k)
