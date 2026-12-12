import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import pickle, json, collections, replies as R, valuewords as V
rows=[]
for r in (49,50):
    eps=pickle.load(open(f'data/qa{r}.pkl','rb')); T=R.template_table(eps)
    rows+=[(m['a'],e['task']) for e in eps for m in e['msgs'] if R.klass(m['a'],m['q'],T)=='firm']
F=V.Frames(rows)
task_of={a:t for a,t in rows}
probe=[json.loads(l) for l in open('/work/_tensor/oro/private/oro/forks/fork_2/analysis/race_hear_probe.jsonl')]
ok=sub=sup=part=miss=0
for r in probe:
    ap,score=F.value(r['answer'], task_of.get(r['answer'],'?'), R.names_prop(r['answer'], r['props']) or r['props'], r['item'])
    real=set(w for n in r['needs'] for w in V.words(n.partition(':')[2]))-V.STOP
    s=set(ap)
    if s==real: ok+=1
    elif s and s<=real: sub+=1
    elif real<=s: sup+=1; print('SUPER', round(score,2), r['answer'][:100], '| real', sorted(real), '| approx', sorted(s))
    elif s&real: part+=1; print('PART', round(score,2), r['answer'][:100], '| real', sorted(real), '| approx', sorted(s))
    else: miss+=1; print('MISS', round(score,2), r['answer'][:100], '| real', sorted(real), '| approx', sorted(s))
print('exact',ok,'subset',sub,'superset',sup,'partial',part,'miss',miss,'of',len(probe))
