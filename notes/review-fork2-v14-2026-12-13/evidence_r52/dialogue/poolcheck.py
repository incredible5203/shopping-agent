import pickle, collections, sys
sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core, refined as R
import shopper_replies as S
runs=pickle.load(open(sys.argv[1],'rb'))
ctx=core.annotate(runs)
sp=ctx['spread']
for w in sorted({r['world'] for r in runs}):
    texts=collections.Counter(m['reply'] for r in runs if r['world']==w for m in r['msgs'] if sp.get(S.key(m['reply']),0)>=R.POOL)
    print('==',w)
    for t,n in sorted(texts.items(), key=lambda kv: R.pool_class(kv[0])):
        print(f'  {R.pool_class(t):13s} {n:4d} {t[:140]}')
    low=collections.Counter()
    for r in runs:
        if r['world']!=w: continue
        for m in r['msgs']:
            if sp.get(S.key(m['reply']),0) < R.POOL and m['reply'].strip():
                k,p=R.refined(m['reply'],sp,ctx['vocab'][r['task']])
                low[(tuple(sorted(p)), m['cls'])]+=1
    print('  low-spread replies: refined prop / original class:', sum(low.values()))
    for k,n in low.most_common(25): print('     ',n,k)
