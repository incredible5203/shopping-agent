import pickle, collections, math, sys
sys.dont_write_bytecode=True
runs = pickle.load(open('out/r52_all.pkl','rb'))
def sp(w,l):
    n=w+l
    if n==0: return 1.0
    k=min(w,l); return min(1.0, 2*sum(math.comb(n,i) for i in range(k+1))/2**n)
R = {}
for r in runs:
    R[(r['agent'], r['validator'], r['task'])] = r
fam = {r['task']: r['family'][:6] for r in runs}
P = lambda r: r['body']['passed']
# verdict vs body consistency
print('verdict/body mismatch', sum((r['verdict']=='passed') != bool(r['body']['passed']) for r in runs))
for a in ('train','sasu_v8','Curlew2'):
    c = collections.Counter(); tot=0
    for (ag,v,t),r in R.items():
        if ag==a and P(r): c[(v,fam[t])]+=1; tot+=1
    print(a, tot, dict(sorted(c.items())))
tasks = sorted({r['task'] for r in runs})
def pairs(a, va, b, vb):
    w=l=0; rows=[]
    for t in tasks:
        x=R.get((a,va,t)); y=R.get((b,vb,t))
        if not x or not y: continue
        if P(x)!=P(y):
            rows.append((t, fam[t], 'won' if P(x) else 'lost'))
            if P(x): w+=1
            else: l+=1
    return w,l,rows
for lab,(a,va,b,vb) in {'shared 5FRa6j train-sasu':('train','5FRa6j','sasu_v8','5FRa6j'),
                        'cross train5CAQ-sasu5Et5':('train','5CAQAg','sasu_v8','5Et5W6'),
                        'alt cross train5FRa-sasu5Et5':('train','5FRa6j','sasu_v8','5Et5W6'),
                        'alt cross train5CAQ-sasu5FRa':('train','5CAQAg','sasu_v8','5FRa6j'),
                        'self sasu 5Et5 vs 5FRa':('sasu_v8','5Et5W6','sasu_v8','5FRa6j'),
                        'self train 5FRa vs 5CAQ':('train','5FRa6j','train','5CAQAg'),
                        'shared 5CAQAg train-Curlew2':('train','5CAQAg','Curlew2','5CAQAg'),
                        }.items():
    w,l,rows=pairs(a,va,b,vb)
    byw=collections.Counter((f,o) for _,f,o in rows)
    print(f'{lab}: disc {w+l} won {w} lost {l} net {w-l:+d} p {sp(w,l):.3f}  by world', dict(sorted(byw.items())))
# Same for every pair of agents sharing a validator: distribution of discordance count (noise floor)
ag_v = collections.defaultdict(set)
for (a,v,t) in R: ag_v[a].add(v)
ds=[]
agents=sorted(ag_v)
for i,a in enumerate(agents):
    for b in agents[i+1:]:
        for v in ag_v[a]&ag_v[b]:
            w,l,_=pairs(a,v,b,v); ds.append(w+l)
ds.sort(); print('field same-validator agent pairs: n', len(ds), 'median disc', ds[len(ds)//2], 'quartiles', ds[len(ds)//4], ds[3*len(ds)//4])
