import json, re
d=json.load(open('neg_scan.json'))
def pk(k):
    run,side,rest=k.split('|',2); n,i=rest.rsplit('|',1); return (run,side,n,int(i))
res={pk(k):v for k,v in d.items()}
NEG = re.compile(r"\b(no|not|never|neither|nor|except|without|avoid|anything but|non)\b", re.I)
def neg_replies(rs): return [r for r in rs if NEG.search(r) and not re.fullmatch(r"\s*(no|nope)[.!]?\s*", r, re.I)]
def ids(b):
    if b is None: return None
    try: v=json.loads(b) if not b.endswith('...') else None
    except Exception: return b[:80]
    out=[]
    def walk(x):
        if isinstance(x,dict):
            for k in ('id','product_id','sku','variant'):
                if x.get(k): out.append(str(x[k]))
            for y in x.values():
                if isinstance(y,(list,dict)): walk(y)
        elif isinstance(x,list):
            for y in x: walk(y)
    walk(v)
    return tuple(sorted(set(out)))
keys={(n,i) for (run,s,n,i) in res}
lost=[]; changed=[]; same=0
for n,i in sorted(keys):
    c4=res.get(('release-tests-4','control',n,i)); b4=res.get(('release-tests-4','current',n,i)); b3=res.get(('release-tests-3','current',n,i))
    if not b4: continue
    nr=neg_replies(b4[1])
    if not nr: continue
    o4=ids(b4[0]); oc=ids(c4[0]) if c4 else 'n/a'; o3=ids(b3[0]) if b3 else 'n/a'
    if o4 is None and ((oc not in (None,'n/a')) or (o3 not in (None,'n/a'))):
        lost.append((n,i,oc,o3,o4,nr,b4[2],b4[3]))
    elif o4!=oc or o4!=o3:
        changed.append((n,i,oc,o3,o4,nr))
    else: same+=1
print('LOST (current v20 no order; control or v19 ordered):', len(lost))
for x in lost: print(' ', x[0], x[1], 'control',x[2],'v19',x[3],'v20',x[4],'steps',x[6],x[7], x[5][:3])
print('ORDER CHANGED:', len(changed))
for x in changed: print(' ', x[0], x[1], 'control',x[2],'v19',x[3],'v20',x[4], x[5][:3])
print('same', same)
