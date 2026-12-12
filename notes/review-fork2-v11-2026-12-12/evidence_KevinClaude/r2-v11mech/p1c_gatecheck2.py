import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import json, pickle, collections, re, agents, replies as R, valuewords as V
m11 = agents.load('v11')
rows=[]; 
for r in (49,50):
    eps=pickle.load(open(f'data/qa{r}.pkl','rb')); T=R.template_table(eps)
    rows+=[(m['a'],e['task']) for e in eps for m in e['msgs'] if R.klass(m['a'],m['q'],T)=='firm']
F=V.Frames(rows); task_of=dict(rows)
df=collections.Counter(); 
for w,ts in ((w,{t for a,t in rows if w in V.words(a)}) for w in {w for a,_ in rows for w in V.words(a)}): df[w]=len(ts)
pickle.dump(dict(df), open('data/firm_df.pkl','wb'))
probe=[json.loads(l) for l in open('/work/_tensor/oro/private/oro/forks/fork_2/analysis/race_hear_probe.jsonl')]
agree=collections.Counter()
for p in probe:
    real=p['needs'][0].partition(':')[2].strip()
    ap,_=F.value(p['answer'], task_of.get(p['answer'],'?'), R.names_prop(p['answer'],p['props']) or p['props'], p['item'])
    c=V.core(ap,df)
    a=m11._value_grounded(m11._bare_value(real), p['answer']); b=m11._value_grounded(' '.join(c), p['answer'])
    agree[(a,b)]+=1
    if a!=b: print('DISAGREE real',repr(real),'core',c,'|',p['answer'][:120])
print('v11 gate-path grounded (real value, core proxy):', dict(agree))
