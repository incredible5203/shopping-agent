"""All M1 (basket_frontier) pytest episodes: RT3 current (v19) vs RT4 current (v20) vs RT4 control (v18) order ids."""
import gzip, json, re
P='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
def ids(e):
    w=e.get('world') or {}
    out=[]
    def walk(x):
        if isinstance(x,dict):
            for k in ('id','product_id','sku','variant','pid'):
                if isinstance(x.get(k),str): out.append(x[k])
            for y in x.values():
                if isinstance(y,(list,dict)): walk(y)
        elif isinstance(x,list):
            for y in x: walk(y)
    found=False
    for k in ('orders','purchases','bought','order_info'):
        if w.get(k): walk(w[k]); found=True
    if not found:
        for c in e.get('terminal_calls') or []:
            out.append(c['name']); found=True
    return tuple(sorted(set(out))) if found else None
def replies(e):
    out=[]
    for d in e.get('dialogue') or []:
        r=d.get('reply')
        if isinstance(r,dict): r=r.get('reply')
        if isinstance(r,str): out.append(r)
    return out
res={}
for run,side in (('release-tests-3','current'),('release-tests-4','current'),('release-tests-4','control')):
    for sh in range(4):
        with gzip.open(f'{P}{run}/{side}/shard-{sh}.jsonl.gz','rt') as f:
            for line in f:
                if 'basket_frontier' not in line: continue
                rec=json.loads(line)
                for i,e in enumerate(rec.get('episodes') or []):
                    if 'basket_frontier' not in ((e.get('candidate') or {}).get('identity') or ''): continue
                    res[(run,side,rec['node'],i)]=(ids(e), replies(e), e.get('env_steps'), rec.get('outcome'))
keys={(n,i) for (r,s,n,i) in res}
lost=[];new=[];chg=[]
for n,i in sorted(keys):
    v19=res.get(('release-tests-3','current',n,i)); v20=res.get(('release-tests-4','current',n,i)); c=res.get(('release-tests-4','control',n,i))
    if not v19 or not v20: continue
    if v19[0]!=v20[0]:
        (lost if v20[0] is None else new if v19[0] is None else chg).append((n,i,c and c[0],v19[0],v20[0],v20[1][:3],v19[2],v20[2]))
print('M1 episodes compared:', len(keys))
for name,L in (('v19 ordered -> v20 no order',lost),('v19 no order -> v20 order',new),('order changed',chg)):
    print(name, len(L))
    for x in L: print('  ', x[0].split('::',1)[1], x[1], 'control',x[2],'v19',x[3],'v20',x[4],'steps',x[6],'->',x[7], x[5])
