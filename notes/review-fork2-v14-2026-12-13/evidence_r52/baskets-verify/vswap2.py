import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
D,R,by,T,info=load()
def cat(r,p): return cat_of(info,r['family'],p) or '?'
A=['train','sasu_v8','Curlew2']
st=collections.defaultdict(collections.Counter); lst=collections.defaultdict(list)
for r in R:
    if r['agent'] not in A: continue
    t=T[r['task']]
    if t['shape']<2: continue
    acc=t['acc']
    hist=collections.defaultdict(list)  # cat -> list of pid sets over writes
    for s,k,c,a in r['seq']:
        if k!='w': continue
        bycat=collections.defaultdict(set)
        for p in c: bycat[cat(r,p)].add(p)
        for ct in set(bycat)|set(hist):
            cur=frozenset(bycat.get(ct,set()))
            if not hist[ct] or hist[ct][-1][1]!=cur: hist[ct].append((s,cur))
    for kk in [(r['agent'],r['family'][:6]),(r['agent'],'all')]:
        st[kk]['runs']+=1
    for ct,h in hist.items():
        # distinct nonempty sets in order
        ne=[(s,x) for s,x in h if x]
        for (s0,x0),(s1,x1) in zip(ne,ne[1:]):
            if x0!=x1:
                tag=('A' if x0&acc else 'N')+'->'+('A' if x1&acc else 'N')
                for kk in [(r['agent'],r['family'][:6]),(r['agent'],'all')]: st[kk]['swap '+tag]+=1
                if tag=='A->N': lst[r['agent']].append((r['task'],r['family'][:6],r['val'],ct,s1,sorted(x0),sorted(x1),r['passed'],r['cat']))
        if ne and ne[-1][1]!=h[-1][1] and (ne[-1][1]&acc):
            for kk in [(r['agent'],r['family'][:6]),(r['agent'],'all')]: st[kk]['accepted line dropped, item left empty']+=1
            lst[r['agent']].append((r['task'],r['family'][:6],r['val'],ct,'DROPPED',sorted(ne[-1][1]),r['passed'],r['cat'],'final n=',len(r['final'])))
for k in sorted(st): print(k,dict(st[k]))
for a in A:
    print(a)
    for x in lst[a]: print('   ',x)
