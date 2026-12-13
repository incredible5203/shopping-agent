"""Several-item pass counts train vs sasu_v8 in races 50-51 using fork_2 field_divergence.load (read-only import)."""
import sys, collections, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
def sp(a,b):
    n=a+b;k=min(a,b); return min(1,2*sum(math.comb(n,i) for i in range(k+1))/2**n) if n else 1
for raw in sys.argv[1:]:
    runs = FD.load(raw)
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['passed'] and r['placed'] and r['order'])
        shape[t] = sizes.most_common(1)[0][0] if sizes else 0
    print('==', raw.split('/')[-2])
    for sh, test in (('several', lambda s: s > 1), ('one', lambda s: s == 1)):
        a=b=0; tot={}
        for ag in ('train','sasu_v8'):
            rr=[r for r in runs if r['agent']==ag and test(shape[r['task']])]
            tot[ag]=(sum(r['passed'] for r in rr),len(rr))
        for t,g in by.items():
            if not test(shape[t]): continue
            x=sum(r['passed'] for r in g if r['agent']=='train'); y=sum(r['passed'] for r in g if r['agent']=='sasu_v8')
            a+=x>y; b+=y>x
        fams={}
        print(f'  {sh}: train {tot["train"]} sasu {tot["sasu_v8"]} | tasks train ahead {a} behind {b} p={sp(a,b):.3f} | by world (train,sasu,runs) {dict(fams)}')
