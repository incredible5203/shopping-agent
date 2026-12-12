import json, collections, sys
D='/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/'
v12=json.load(open(D+'out_v12.json')); v8=json.load(open(D+'out_v8.json'))
key=lambda r:(r['process'],r['items'],r['limit'],r['dialect'],r['single'],r['pattern'])
A={key(r):r for r in v12}; B={key(r):r for r in v8}
proc=sys.argv[1] if len(sys.argv)>1 else 'none'
print(f'process={proc}: per (items, limit, dialect/single): v8 vs v12 -- points revealed (sum over 5 patterns) / items touched (mean) / distinct (item,label) asked (mean) / msgs sent (mean)')
groups=collections.defaultdict(list)
for k in A:
    if k[0]!=proc: continue
    groups[(k[1],k[2],k[3]+'/'+k[4])].append(k)
tot=collections.Counter()
for g in sorted(groups):
    ks=groups[g]
    def agg(T):
        rev=sum(len(T[k]['revealed']) for k in ks); pts=sum(T[k]['points'] for k in ks)
        tch=sum(len(T[k]['touched']) for k in ks)/len(ks); dis=sum(T[k]['distinct'] for k in ks)/len(ks); snt=sum(T[k]['sent'] for k in ks)/len(ks)
        return rev,pts,tch,dis,snt
    a=agg(B); b=agg(A)
    tot['v8']+=a[0]; tot['v12']+=b[0]; tot['pts']+=a[1]
    flag='' if a[0]==b[0] else ('  v12+' if b[0]>a[0] else '  v12-')
    print(f'{g[0]} items, {g[1]} msgs, {g[2]:16s}: v8 rev {a[0]:2d}/{a[1]:2d} touch {a[2]:.1f} dist {a[3]:.1f} sent {a[4]:.1f} | v12 rev {b[0]:2d}/{b[1]:2d} touch {b[2]:.1f} dist {b[3]:.1f} sent {b[4]:.1f}{flag}')
print('TOTAL revealed: v8', tot['v8'], 'v12', tot['v12'], 'of', tot['pts'])
