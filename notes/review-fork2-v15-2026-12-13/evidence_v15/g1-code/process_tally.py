# Tally the process steps read by the brief in every local recording: end-stage and choose-stage steps with messages.
import json, glob, os, sys, collections
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
rows=[]; tasks=collections.defaultdict(set); per_stage=collections.Counter(); eps=0
for f in sorted(glob.glob(E+'run*/events/*.json')):
    run=f.split('/')[-3]; task=os.path.basename(f)[:-5]
    try: d=json.load(open(f))
    except Exception: continue
    b=next((e['brief'] for e in d if isinstance(e,dict) and e.get('kind')=='brief'),None)
    if not b: continue
    eps+=1
    for p in b.get('process') or []:
        if not isinstance(p,dict): continue
        w=str(p.get('when') or '').lower(); m=p.get('messages') or 0
        per_stage[(w, m>0)]+=1
        if w in ('end','choose') and m:
            tasks[(w,task)].add(run)
            rows.append((run,task,w,m,p.get('step')))
print('episodes with a brief:',eps)
print('process steps by (stage, has messages):',dict(per_stage))
for (w,t),runs in sorted(tasks.items()):
    steps=sorted({r[4] for r in rows if r[1]==t and r[2]==w})[:3]
    late=[r for r in sorted(runs) if r>='run64']
    print(f'{w:6s} {t:40s} runs={len(runs):3d} (run64+: {len(late)})  e.g. {steps}')
