import json, collections, sys
D='/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/'
arms={a:json.load(open(D+f)) for a,f in [('v12','more_agent_v12.json'),('src','more_src.json'),('v8','more_agent_v8.json')]}
for a,rows in arms.items():
    t=collections.defaultdict(collections.Counter)
    for r in rows:
        k=(r['process'],r['limit'])
        t[k]['runs']+=1; t[k]['sent']+=r['sent']; t[k]['rev']+=len(r['revealed']); t[k]['pts']+=r['points']
        t[k][('reserve',r['reserve'])]+=1; t[k][('free0',r['free0'])]+=1
        t[k]['late']+= any(x=='late_ask' for x in r['trace'])
    for k in sorted(t): print(a,k,dict(t[k]))
