import pickle,collections,sys
d=pickle.load(open('../rc4-alt/r50.pkl','rb'))
recs=d['recs']; items=d['items']
agents=sorted(set(r['agent'] for r in recs))
print(agents)
for a in agents:
    rs=[r for r in recs if r['agent']==a and r.get('fb')]
    c=collections.Counter((r.get('term'),r.get('end')) for r in rs)
    print(a, len(rs), sum(r['passed'] for r in rs), dict(c.most_common(8)))
