import pickle, collections, math, sys
sys.dont_write_bytecode=True
def sp(w,l):
    n=w+l
    if n==0: return 1.0
    return min(1.0, 2*sum(math.comb(n,i) for i in range(min(w,l)+1))/2**n)
for race in ('50','51'):
    runs = pickle.load(open(f'out/r{race}_ts.pkl','rb'))
    R = collections.defaultdict(dict)
    for r in runs: R[(r['agent'], r['task'])][r['validator']] = r
    va = collections.Counter(r['validator'] for r in runs if r['agent']=='train'); vb = collections.Counter(r['validator'] for r in runs if r['agent']=='sasu_v8')
    shared = set(va)&set(vb)
    print('race', race, 'train', dict(va), 'sasu', dict(vb), 'shared', shared)
    print('  passes train', sum(r['body']['passed'] for r in runs if r['agent']=='train'), 'sasu', sum(r['body']['passed'] for r in runs if r['agent']=='sasu_v8'))
    tasks = sorted({r['task'] for r in runs})
    W=L=0; Ws=Ls=0
    for t in tasks:
        A = dict(R[('train',t)]); B = dict(R[('sasu_v8',t)])
        prs=[]
        for v in shared:
            if v in A and v in B: prs.append(('s', A.pop(v), B.pop(v)))
        for x,y in zip(sorted(A.items()), sorted(B.items())): prs.append(('o', x[1], y[1]))
        for k,a,b in prs:
            pa, pb = a['body']['passed'], b['body']['passed']
            if pa!=pb:
                if pa: W+=1; Ws += k=='s'
                else: L+=1; Ls += k=='s'
    print(f'  all pairs won {W} lost {L} p {sp(W,L):.3f}; shared won {Ws} lost {Ls}')
