import pickle,collections
def load(path='/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify/r52.pkl'):
    D=pickle.load(open(path,'rb')); R=D['runs']; info=D['info']
    by=collections.defaultdict(list)
    for r in R: by[r['task']].append(r)
    T={}
    for t,g in by.items():
        orders=[r['final'] for r in g if r['passed'] and r['term']=='placed_order' and r['final']]
        sz=collections.Counter(len(o) for o in orders)
        shape=sz.most_common(1)[0][0] if sz else 0
        acc=set().union(*[set(o) for o in orders]) if orders else set()
        T[t]=dict(family=g[0]['family'],shape=shape,sizes=dict(sz),acc=acc,n=len(g),npass=sum(r['passed'] for r in g),
                  ndecl_pass=sum(1 for r in g if r['passed'] and r['term']!='placed_order'))
    return D,R,by,T,info
def cat_of(info,fam,pid):
    d=info.get((fam,pid),{})
    return d.get('category') or d.get('product_group') or d.get('product_class')
