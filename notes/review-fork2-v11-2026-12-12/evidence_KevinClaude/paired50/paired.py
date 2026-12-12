import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pickle, collections, json, math
HERE=os.path.dirname(os.path.abspath(__file__))
eps=pickle.load(open(os.path.join(HERE,'episodes50f.pkl'),'rb'))
A,B='train','sasu_v8'
bytask=collections.defaultdict(list)
for e in eps: bytask[e['task']].append(e)
# item count per task
itemcount={}; src={}
for t,g in bytask.items():
    pc=[len(e['f']['cart']) for e in g if e['f']['passed'] and e['f']['term']=='placed_order' and e['f']['cart']]
    if pc:
        c=collections.Counter(pc); itemcount[t]=c.most_common(1)[0][0]; src[t]=('passed',dict(c))
    else:
        pc=[len(e['f']['cart']) for e in g if e['f']['term']=='placed_order' and e['f']['cart']]
        c=collections.Counter(pc); itemcount[t]=c.most_common(1)[0][0] if pc else None; src[t]=('placed',dict(c))
fam={t:g[0]['family'] for t,g in bytask.items()}
rows=[]
for t in sorted(bytask):
    a=sorted([e for e in bytask[t] if e['agent']==A], key=lambda e:e['run'])
    b=sorted([e for e in bytask[t] if e['agent']==B], key=lambda e:e['run'])
    field=[e for e in bytask[t] if e['agent'] not in (A,B,'cruz')]
    rows.append({'task':t,'family':fam[t],'items':itemcount[t],'item_src':src[t],
                 'A':[(e['f']['cat'],e['f']['term'],e['f']['steps'],e['f']['n_msg'],e['validator'][:6]) for e in a],
                 'B':[(e['f']['cat'],e['f']['term'],e['f']['steps'],e['f']['n_msg'],e['validator'][:6]) for e in b],
                 'a':sum(e['f']['passed'] for e in a),'b':sum(e['f']['passed'] for e in b),
                 'field_rate':sum(e['f']['passed'] for e in field)/len(field)})
pickle.dump(rows,open(os.path.join(HERE,'rows.pkl'),'wb'))
pickle.dump(itemcount,open(os.path.join(HERE,'itemcount.pkl'),'wb'))
def binom_two_sided(k,n):
    # exact two-sided sign test p
    from math import comb
    pk=[comb(n,i)/2**n for i in range(n+1)]
    obs=pk[k]
    return min(1.0,sum(p for p in pk if p<=obs+1e-12))
print('passed episodes', A, sum(r['a'] for r in rows), B, sum(r['b'] for r in rows))
d=collections.Counter(r['a']-r['b'] for r in rows); print('task diff distribution (A-B):', sorted(d.items()))
worse=[r for r in rows if r['a']<r['b']]; better=[r for r in rows if r['a']>r['b']]
print('tasks A worse', len(worse), 'episodes lost', sum(r['b']-r['a'] for r in worse), '| tasks A better', len(better), 'episodes gained', sum(r['a']-r['b'] for r in better))
print('sign test on tasks (worse vs better): p=%.3f'%binom_two_sided(len(better), len(better)+len(worse)))
# permutation test: within each task, shuffle 4 episodes' labels between agents
import random
random.seed(1)
obs=sum(r['b']-r['a'] for r in rows)
pool=[[1]*(r['a']+r['b'])+[0]*(4-r['a']-r['b']) for r in rows]
n=200000; ge=0
for _ in range(n):
    s=0
    for p in pool:
        q=p[:]; random.shuffle(q); s+= (q[2]+q[3])-(q[0]+q[1])
    if abs(s)>=abs(obs): ge+=1
print('within-task permutation test, observed B-A=%d, two-sided p=%.4f'%(obs, ge/n))
# McNemar-like on episode pairs by run index (arbitrary pairing)
for pairing in ('run-index',):
    b01=b10=0
    for t in sorted(bytask):
        a=sorted([e for e in bytask[t] if e['agent']==A], key=lambda e:e['run']); b=sorted([e for e in bytask[t] if e['agent']==B], key=lambda e:e['run'])
        for x,y in zip(a,b):
            if x['f']['passed'] and not y['f']['passed']: b10+=1
            if y['f']['passed'] and not x['f']['passed']: b01+=1
    print('episode McNemar (pairing by run index): A-only %d, B-only %d, exact p=%.3f'%(b10,b01,binom_two_sided(b10,b10+b01)))
# split by item count
print()
for k in sorted({r['items'] for r in rows}, key=lambda x:(x is None, x)):
    g=[r for r in rows if r['items']==k]
    print('items=%s tasks=%d  A=%d B=%d  (of %d)  A worse tasks=%d better=%d  field rate=%.3f'%(k,len(g),sum(r['a'] for r in g),sum(r['b'] for r in g),2*len(g),sum(r['a']<r['b'] for r in g),sum(r['a']>r['b'] for r in g), sum(r['field_rate'] for r in g)/len(g)))
for lab,cond in (('single',lambda r:r['items']==1),('multi',lambda r:(r['items'] or 0)>=2)):
    g=[r for r in rows if cond(r)]
    print('%s tasks=%d A=%d B=%d diff=%d; A worse tasks %d (eps %d) better %d (eps %d)'%(lab,len(g),sum(r['a'] for r in g),sum(r['b'] for r in g),sum(r['a']-r['b'] for r in g),sum(r['a']<r['b'] for r in g),sum(r['b']-r['a'] for r in g if r['a']<r['b']),sum(r['a']>r['b'] for r in g),sum(r['a']-r['b'] for r in g if r['a']>r['b'])))
# failure categories
print()
for ag,key in ((A,'A'),(B,'B')):
    print(ag, collections.Counter(c for r in rows for c,*_ in r[key]))
    for lab,cond in (('single',lambda r:r['items']==1),('multi',lambda r:(r['items'] or 0)>=2)):
        print('   ',lab, collections.Counter(c for r in rows if cond(r) for c,*_ in r[key]))
# by family
print()
for f in sorted(set(fam.values())):
    g=[r for r in rows if r['family']==f]
    print(f, len(g), 'A',sum(r['a'] for r in g),'B',sum(r['b'] for r in g), 'items', collections.Counter(r['items'] for r in g))
with open(os.path.join(HERE,'paired_table.tsv'),'w') as fh:
    fh.write('task\tfamily\titems\tA_pass\tB_pass\tdiff\tA_run0\tA_run1\tB_run0\tB_run1\tfield_rate\n')
    for r in rows:
        fh.write('\t'.join(map(str,[r['task'],r['family'],r['items'],r['a'],r['b'],r['a']-r['b']]+['%s/%s/%dst/%dmsg/%s'%x for x in r['A']]+['%s/%s/%dst/%dmsg/%s'%x for x in r['B']]+['%.2f'%r['field_rate']]))+'\n')
