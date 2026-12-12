import json, collections, sys
D='/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/'
arms={a:json.load(open(D+f)) for a,f in [('v12','more_agent_v12.json'),('src','more_src.json'),('v8','more_agent_v8.json')]}
for a,rows in arms.items():
    print(a,'rows',len(rows),'errors',sum(1 for r in rows if r['error']))
    byp=collections.defaultdict(lambda: collections.Counter())
    for r in rows:
        c=byp[r['process']]
        c['runs']+=1; c['sent']+=r['sent']; c['rev']+=len(r['revealed']); c['pts']+=r['points']
        c['over_free']+= r['sent']> r['limit']-r['reserve']   # spent into the reserve
        c['over_limit']+= r['sent']>r['limit']
    for p,c in byp.items(): print('  ',p,dict(c))
# total "spent a reserved message" across all arms
tot=sum(1 for rows in arms.values() for r in rows); bad=sum(1 for rows in arms.values() for r in rows if r['sent']>r['limit']-r['reserve'])
print('all arms runs',tot,'runs with sent > limit-reserve',bad)
