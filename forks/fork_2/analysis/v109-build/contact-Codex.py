"""Reconcile additional price withdrawals against the complete scheduled approval history."""
from pathlib import Path
import json,sys,hashlib
J=Path(__file__).resolve().parent
A=J.parent
def read(p):return json.loads(p.read_bytes())
def digest(r):return hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()
def compare(x,y):
    base=read(A/'v71-plan/own-Codex.json')['u70']['rows']|read(A/'v72-plan/contacts-Codex.json')['first']['lpcdsf']['changes']
    left,right=[base|r['changes'] for r in (x,y)]
    for before,r in [(left,x),(right,y)]:
        assert digest(before)==r['digest']and len(before)==r['cases']==120
        assert sum(not v['errors']for v in before.values())==r['correct']
        assert not r['loss']and not r['new']
    assert (x['correct'],y['correct'])==(86,102)
    rows={}
    for k,b in left.items():
        t=right[k]
        if b==t:continue
        steps,clause,limit,kind=k.split('/')
        assert kind in ('withdraw','new higher')and b['errors']==['missed order']
        a,z=b['public'],t['public']
        assert a['history']==z['history']and a['cart']==z['cart']and a['messages']==z['messages']
        assert a['calls'][:5]==z['calls'][:5]and len(z['calls'])<=len(a['calls'])<=int(steps)
        assert not a['payments'] and a['end']=='declined'
        if clause=='1':
            assert b['errors']==t['errors']
            assert a['model'][:9]+['gate']+a['model'][9:]==z['model']
            assert z['models']==a['models']+1 and round(z['cost']-a['cost'],5)==.00038
            assert dict(z,model=a['model'],models=a['models'],cost=a['cost'])==a
        else:
            assert a['calls'][5:-1]==(['search_items']if steps=='20'else [])and len(z['calls'])==6
            assert not t['errors']and z['end']=='bought'and z['calls'][-1]=='checkout 1487'
            assert len(z['payments'])==1 and z['payments'][0]['total']==1487
            assert z['receipt']==a['cart']and z['cost']<a['cost']and z['models']<a['models']
        rows[k]=[b,t]
    assert len(rows)==24 and sum(not t['errors']for b,t in rows.values())==16
    return dict(control=x,trial=y,changed=rows)
def audit(left,trial):
    v=compare(left['first']['close108'],trial['first']['scale109'])
    assert read(J/'contact-Codex.json')==v
    trial['first']={'scale109':v['control']}
if __name__=='__main__':
    a,b=[read(Path(n)/'contacts.json')['first'][k] for n,k in zip(sys.argv[1:],('close108','scale109'),strict=True)]
    print(len(compare(a,b)['changed']))
def controls(left,trial):
    v=read(J/'contact-Codex.json')
    x,y=[r['answers']for r in (left,trial)]
    for r,key in ((x,'control'),(y,'trial')):
        m=v[key]
        assert r['summary']==dict(answers=dict(both=0,cases=120,clean=m['correct'],digest=m['digest'],edit=0,pay=6))
    changes={k:dict(before=b,after=t)for k,(b,t)in v['changed'].items()}
    assert x['changes']['answers'].keys().isdisjoint(changes)
    assert y['changes']==dict(answers=x['changes']['answers']|changes)
    flags={k:sorted(vals)for k,vals in x['flags']['answers'].items()}
    for k,(b,t)in v['changed'].items():flags['more'if t['errors']else'gained'].append(k)
    assert {k:sorted(z)for k,z in y['flags']['answers'].items()}=={k:sorted(z)for k,z in flags.items()}
    trial['answers']=x
