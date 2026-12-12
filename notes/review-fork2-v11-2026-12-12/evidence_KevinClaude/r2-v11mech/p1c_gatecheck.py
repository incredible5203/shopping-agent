"""Gate-path (by_value) check: real LLM values (fork race_hear_probe, 78) vs this proxy's values; and the firm reply
frames that v11's _value_grounded/_polarity_agrees rejects."""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import json, pickle, collections, re, agents, replies as R, valuewords as V
m11 = agents.load('v11')
rows=[]
for r in (49,50):
    eps=pickle.load(open(f'data/qa{r}.pkl','rb')); T=R.template_table(eps)
    rows+=[(m['a'],e['task']) for e in eps for m in e['msgs'] if R.klass(m['a'],m['q'],T)=='firm']
F=V.Frames(rows); task_of=dict(rows)
probe=[json.loads(l) for l in open('/work/_tensor/oro/private/oro/forks/fork_2/analysis/race_hear_probe.jsonl')]
agree=collections.Counter()
for p in probe:
    real=p['needs'][0].partition(':')[2].strip()
    ap,_=F.value(p['answer'], task_of.get(p['answer'],'?'), R.names_prop(p['answer'],p['props']) or p['props'], p['item'])
    a=m11._value_grounded(m11._bare_value(real), p['answer']); b=m11._value_grounded(' '.join(ap), p['answer'])
    agree[(a,b)]+=1
    if not a: print('REAL value rejected by v11 gate path:', repr(real), '|', p['answer'][:140])
print('v11 _value_grounded (real value, proxy value):', dict(agree))
# which frames fail polarity (all agents, both races)
rows_all=[]
for r in (49,50):
    eps=pickle.load(open(f'data/qa{r}.pkl','rb')); T=R.template_table(eps)
    for e in eps:
        for m in e['msgs']:
            if R.klass(m['a'],m['q'],T)!='firm': continue
            props=R.asked_props(m['q']); named=R.names_prop(m['a'],props)
            vw,_=F.value(m['a'],e['task'],named or props, R.parse(m['q'])[0][0] if R.parse(m['q']) else '')
            if not vw: continue
            ok=m11._value_grounded(' '.join(vw), m['a'])
            rows_all.append((r,e['agent'],V.opening(m['a'],3),ok,m['a']))
for r in (49,50):
    sub=[x for x in rows_all if x[0]==r]
    print(f'race {r}: firm replies (all agents) {len(sub)}; v11 gate-path value grounded {sum(x[3] for x in sub)} ({sum(x[3] for x in sub)/len(sub):.1%})')
    fr=collections.defaultdict(lambda:[0,0,''])
    for x in sub:
        fr[x[2]][0]+=1; fr[x[2]][1]+=(not x[3]); fr[x[2]][2]=x[4]
    bad=[(k,v) for k,v in fr.items() if v[1]>=max(3,0.5*v[0])]
    for k,v in sorted(bad,key=lambda kv:-kv[1][1])[:14]: print(f'   frame "{k}": rejected {v[1]}/{v[0]}  e.g. {v[2][:120]}')
