import json, itertools, random, math, collections
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
RUNS={'v10a':['run57-f2v10-subject-replica'],'v10b':['run59-f2v10-subject-replica'],'v10c':['run61-f2v10-subject-replica'],
      'v11':['run62-f2v11-subject-replica'],'v12':['run64-f2v12-subject-replica'],'v13':['run66-f2v13-subject-replica'],
      'v14':['run68-f2v14-subject-replica','run70-f2v14-subject-replica-rerun'],'v15':['run72-f2v15-subject-replica']}
def capped(run):
    s=set()
    for l in open(E+run+'/calls.jsonl'):
        r=json.loads(l)
        if 'capped' in r or r.get('status') in ('refused','capped'): s.add(r['episode'].split(':',1)[1])
    return s
out={}; capinfo={}
for v,runs in RUNS.items():
    t={}
    for run in runs:
        cap=capped(run); capinfo[run]=sorted(cap)
        for l in open(E+run+'/episodes.jsonl'):
            ep=json.loads(l)
            if ep['task'] in cap: continue
            t[ep['task']]=ep['verdict']['category']
    out[v]=t
print('capped excluded', capinfo)
for v,t in out.items(): print(v, 'n', len(t), 'correct', sum(c=='correct' for c in t.values()), 'unjudged', sum(c=='unjudged' for c in t.values()))
# v14 vs v15
a,b=out['v14'],out['v15']; com=sorted(set(a)&set(b))
w14=[x for x in com if a[x]=='correct' and b[x]!='correct']; w15=[x for x in com if b[x]=='correct' and a[x]!='correct']
print('v14 vs v15 common', len(com), 'v14 only correct', w14, 'v15 only correct', w15)
def sign_p(k,n):
    if n==0: return 1.0
    tail=sum(math.comb(n,i) for i in range(0,min(k,n-k)+1))/2**n
    return min(1.0, 2*tail)
print('sign test two-sided p', sign_p(len(w15), len(w14)+len(w15)))
w14u=[x for x in w14 if b[x]!='unjudged']
print('unjudged counted correct: v14 wins', len(w14u), 'p', sign_p(0, len(w14u)))
# pairwise discordance
vs=list(RUNS); disc=[]
for x,y in itertools.combinations(vs,2):
    com=set(out[x])&set(out[y]); d=sum((out[x][t]=='correct')!=(out[y][t]=='correct') for t in com)
    disc.append(d)
print('pairs', len(disc), 'mean discordance %.2f'%(sum(disc)/len(disc)), 'min', min(disc), 'max', max(disc))
# per-task rate
tasks=sorted(set().union(*[set(t) for t in out.values()]))
rate={t: (sum(out[v][t]=='correct' for v in vs if t in out[v]), sum(1 for v in vs if t in out[v])) for t in tasks}
unstable={t:r for t,r in rate.items() if 0<r[0]<r[1]}
print('unstable tasks', len(unstable), unstable)
exp=sum(2*(k/n)*(1-k/n) for k,n in rate.values())
print('expected discordance under shared rates (with-replacement) %.2f'%exp)
random.seed(1); N=200000; ge3=0
for _ in range(N):
    s1=sum(random.random()< k/n for k,n in rate.values()); s2=sum(random.random()< k/n for k,n in rate.values())
    ge3+= abs(s1-s2)>=3
print('P(|diff|>=3) under shared rates %.3f'%(ge3/N))
print('totals', {v: sum(c=='correct' for c in t.values()) for v,t in out.items()})
