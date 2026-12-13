import json, glob, collections, os
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
runs=sorted(glob.glob(E+'*/events'))
nb=0; stages=collections.Counter(); stage_msgs=collections.Counter(); nruns=0
ep_with=collections.Counter(); diff_ep=collections.Counter(); end_examples=[]; whens=collections.Counter()
for r in runs:
    files=glob.glob(r+'/*.json'); got=False
    for f in files:
        try: d=json.load(open(f))
        except Exception: continue
        if not isinstance(d,list): continue
        for e in d:
            if isinstance(e,dict) and e.get('kind')=='brief':
                got=True; nb+=1
                proc=[p for p in (e['brief'].get('process') or []) if isinstance(p,dict) and str(p.get('step') or '').strip()]
                norm=[]
                for p in proc:
                    w=str(p.get('when') or '').strip().lower(); whens[w]+=1
                    w = w if w in ('choose','order','end') else 'order'
                    try: m=max(0,int(p.get('messages') or 0))
                    except Exception: m=0
                    norm.append((w,m)); stages[w]+=1; stage_msgs[(w, m>0)]+=1
                    if w=='end': end_examples.append((os.path.basename(os.path.dirname(r)), os.path.basename(f), p))
                most={s:max([m for w,m in norm if w==s and m] or [0]) for s in ('choose','order','end')}
                v14=most['choose']+max(most['order'],most['end']); v15=most['order']
                if v14!=v15:
                    diff_ep['total']+=1
                    if most['end']>most['order']: diff_ep['from_end']+=1
                    if most['choose']>0: diff_ep['from_choose']+=1
    nruns+=got
print('runs with briefs',nruns,'briefs',nb)
print('raw when values',dict(whens))
print('steps by normalised stage',dict(stages))
print('steps by (stage, needs message)',dict(stage_msgs))
print('briefs where v14 reserve != v15 reserve (before msg_limit cap)',dict(diff_ep))
print('end examples',end_examples[:10])
