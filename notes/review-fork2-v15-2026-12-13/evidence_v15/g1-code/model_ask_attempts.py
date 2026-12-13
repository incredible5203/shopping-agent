# Count main-loop model turns that call the shopper-message tool (refused by call_reply: "Aura's interviewer handles every message"), per run, split by whether the brief has a choose-stage step.
import json, glob, os, sys, collections
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
for run in ['run66-f2v13-subject-replica','run67-f2v13-basket4-subject','run68-f2v14-subject-replica','run69-f2v14-basket4-subject','run70-f2v14-subject-replica-rerun','run71-f2v14-basket4-rerun','run72-f2v15-subject-replica','run73-f2v15-basket4-subject']:
    c=collections.Counter()
    for f in sorted(glob.glob(E+run+'/events/*.json')):
        d=json.load(open(f))
        b=next((e['brief'] for e in d if e.get('kind')=='brief'),{}) or {}
        ask=(b.get('roles') or {}).get('ask')
        choose=any(isinstance(p,dict) and p.get('when')=='choose' and (p.get('messages') or 0)>0 for p in b.get('process') or [])
        n=sum(1 for e in d if e.get('kind')=='turn' for cl in (e.get('calls') or []) if ask and cl.get('name')==ask)
        c[('choose' if choose else 'no-choose','episodes')]+=1
        c[('choose' if choose else 'no-choose','model ask calls')]+=n
        if n: c[('choose' if choose else 'no-choose','episodes with ask calls')]+=1
    print(run.ljust(36), dict(sorted(c.items())))
