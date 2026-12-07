"""Scan M1 (basket_frontier) episodes in RT3/RT4 shards for negative natural-exclusion replies; compare order state."""
import gzip, json, re, sys
P='/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
NEG = re.compile(r"\b(no|not|never|neither|nor|except|without|avoid|anything but|non)\b", re.I)
def replies(e):
    out=[]
    for d in e.get('dialogue') or []:
        r=d.get('reply')
        if isinstance(r,dict): r=r.get('reply')
        if isinstance(r,str): out.append(r)
    w=e.get('world') or {}
    for r in w.get('replies') or []:
        if isinstance(r,str) and r not in out: out.append(r)
        elif isinstance(r,(list,tuple)) and len(r)==2 and isinstance(r[1],str) and r[1] not in out: out.append(r[1])
    return out
def bought(e):
    w=e.get('world') or {}
    for k in ('orders','purchases','bought','order_info'):
        if w.get(k): return json.dumps(w[k],sort_keys=True)[:200]
    t=[c for c in e.get('terminal_calls') or [] ]
    if t: return json.dumps([[c['name'],c.get('args')] for c in t])[:200]
    return None
res={}
for run in ('release-tests-3','release-tests-4'):
    for side in ('control','current'):
        for sh in range(4):
            with gzip.open(f'{P}{run}/{side}/shard-{sh}.jsonl.gz','rt') as f:
                for line in f:
                    if 'basket_frontier' not in line: continue
                    rec=json.loads(line)
                    for i,e in enumerate(rec.get('episodes') or []):
                        if 'basket_frontier' not in ((e.get('candidate') or {}).get('identity') or ''): continue
                        rs=replies(e)
                        if not any(NEG.search(r) for r in rs): continue
                        res[(run,side,rec['node'],i)]=(bought(e), rs, e.get('env_steps'), rec.get('outcome'), (e.get('candidate') or {}).get('identity'))
json.dump({'|'.join(map(str,k)):v for k,v in res.items()}, open('neg_scan.json','w'))
keys={(n,i) for (run,s,n,i) in res}
rows=[]
for n,i in sorted(keys):
    c4=res.get(('release-tests-4','control',n,i)); b4=res.get(('release-tests-4','current',n,i)); b3=res.get(('release-tests-3','current',n,i))
    if not c4 or not b4: continue
    if (c4[0] is not None) and b4[0] is None:
        rows.append(('LOST vs control', n, i, c4, b4, b3))
    elif b3 and b3[0] is not None and b4[0] is None:
        rows.append(('LOST vs v19', n, i, c4, b4, b3))
    elif (c4[0]!=b4[0]):
        rows.append(('ORDER CHANGED', n, i, c4, b4, b3))
for r in rows:
    print(r[0], r[1], r[2]); print('    control', r[3][0], r[3][2], r[3][3], r[3][1][:4]); print('    current', r[4][0], r[4][2], r[4][3], r[4][1][:4]); print('    rt3cur ', (r[5] or [None])[0], (r[5] or [None,None,None])[2] if r[5] else None)
print(len(keys), 'M1 nodes/episodes with negative replies;', len(rows), 'with order changes')
