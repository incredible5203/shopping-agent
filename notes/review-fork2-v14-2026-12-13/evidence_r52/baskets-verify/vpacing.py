import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
D,R,by,T,info,held=build()
lim={t:max(len(r['msgs']) for r in g) for t,g in by.items()}
out=collections.defaultdict(collections.Counter); lst=[]
for r in R:
    if r['agent'] not in ('train','sasu_v8','Curlew2'): continue
    t=T[r['task']]
    if t['npass']==0: continue
    sh='several' if t['shape']>1 else 'one'
    reps=r['rep']
    for i,x in enumerate(reps):
        if x['cls']!='pacing': continue
        nxt=reps[i+1] if i+1<len(reps) else None
        if nxt is None: tag='no later message (sent %d of %d)'%(len(reps),lim[r['task']])
        elif nxt['mitem']==x['mitem'] and nxt['asked'] and x['asked'] and nxt['asked'][0] in x['asked'] and len(nxt['asked'])<len(x['asked']): tag='re-asked narrower'
        else: tag='moved on'
        for fam in (r['family'][:6],'all'): out[(sh,fam,r['agent'])][tag]+=1
        if sh=='several' and r['family'].startswith('w-8e8a') and r['agent'] in ('train','sasu_v8'): lst.append((r['agent'],r['task'],r['val'],x['msg'][:70],'->',tag, (nxt['msg'][:60] if nxt else '')))
for k in sorted(out): print(k,dict(out[k]))
for x in sorted(lst): print('  ',*x)
