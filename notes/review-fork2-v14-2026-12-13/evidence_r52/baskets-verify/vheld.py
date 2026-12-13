import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vhear import *
from math import comb
D,R,by,T,info,held=build()
def status(r,c,p):
    if (c,p) in r['heard']: return 'heard'
    best=None
    for x in r['rep']:
        if x['mitem']!=c: continue
        if p in x['asked']:
            k=x['asked'].index(p); st=(0 if k==0 else 1, f"listed {'first' if k==0 else 'pos%d'%(k+1)}, reply {x['cls']}")
        else: st=(2,'item asked, prop not listed')
        if best is None or st[0]<best[0]: best=st
    return best[1] if best else 'item never asked'
def first_listed(r,c,p):
    qs=[x for x in r['rep'] if x['mitem']==c and x['asked']]
    if not qs: return None
    return qs[0]['asked'][0]==p
out=collections.defaultdict(collections.Counter)
for r in R:
    if r['agent'] not in ('train','sasu_v8','Curlew2'): continue
    t=T[r['task']]
    if t['npass']==0: continue
    sh='several' if t['shape']>1 else 'one'
    for fam in (r['family'][:6],'all'):
        k=(sh,fam,r['agent'])
        for c,p in held[r['task']]:
            out[k]['pairs']+=1; s=status(r,c,p); out[k][s]+=1
            fl=first_listed(r,c,p)
            if fl is not None: out[k]['first q for item lists held prop first']+=fl; out[k]['first q for item exists']+=1
for k in sorted(out):
    d=out[k]; print(k,'heard',d['heard'],'/',d['pairs'],'| first-listed',d['first q for item lists held prop first'],'/',d['first q for item exists'],'|',{a:b for a,b in d.items() if a not in('pairs','heard','first q for item lists held prop first','first q for item exists')})
# per-pair first-listing comparison train vs sasu (all shapes)
more=less=0; more8=less8=0
for t in T:
    if T[t]['npass']==0: continue
    for c,p in held[t]:
        a=sum(bool(first_listed(r,c,p)) for r in by[t] if r['agent']=='train'); b=sum(bool(first_listed(r,c,p)) for r in by[t] if r['agent']=='sasu_v8')
        if a>b: more+=1; more8+=T[t]['family'].startswith('w-8e8a')
        elif b>a: less+=1; less8+=T[t]['family'].startswith('w-8e8a')
print('per pair: train lists first more',more,'less',less,'| w-8e8a more',more8,'less',less8)
