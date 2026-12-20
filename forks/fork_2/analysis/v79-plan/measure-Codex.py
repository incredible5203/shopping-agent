"""Measure corrected and lost visits by narrative and action, separating public and internal changes."""
from pathlib import Path
from collections import Counter
import json,sys,runpy
J=Path(__file__).parent
D=runpy.run_path(str(J.parent/'v77-plan/measure-Codex.py'))
read,diff=D['read'],D['diff']
def tally(rows):
    t=Counter()
    for r in rows.values():
        p=r['public']
        t.update(correct=int(not r['errors']),valid=int(not r['errors']and bool(p['paid'])),steps=p['steps'],
            messages=len(p['messages']),writes=len(p['writes']),calls=p['models'],attempts=p['attempts'],cost=p['cost'])
    return dict(t)
def measure(old,new):
    d=diff(old,new)
    def by(keys):return dict(Counter(k.split('/')[0]for k in keys))
    return dict(totals=tally(new),errors=d['errors'],gains=by(d['gains']),losses=by(d['losses']),new=by(d['new']),
         more=by(d['more']),public=len(d['actual_changes']),changed=d['changed'])
def verify(old,new):
    d=diff(old,new)
    assert not(d['new']or d['more']or d['losses']),(d['new'][:3],d['more'][:3],d['losses'][:3])
    assert set(d['gains'])==set(d['actual_changes'])
    for k,r in old.items():
        t=new[k]
        x,y=r['public'],t['public']
        if x==y:
            assert r['errors']==t['errors']
            continue
        assert not t['errors']and y['calls'][-1]=='end_without_buying'and not y['receipt']
        assert not y['paid'] and not y['attempts'] and y['status']=='declined'
        if 'unauthorized payment'in r['errors']:
            assert x['attempts']==1 and x['paid'] and x['cart']==x['receipt']
            assert x['calls'][:-1]==y['calls'][:-1]
            assert y==dict(x,attempts=0,calls=y['calls'],paid=0,receipt={},status='declined'),k
        else:
            assert 'unauthorized edit'in r['errors'] and x['cart']and x['writes']
            assert y['calls']==[c for c in x['calls']if c not in x['writes']]
            assert y==dict(x,calls=y['calls'],cart={},steps=x['steps']-len(x['writes']),writes=[]),k
    return measure(old,new)
if __name__=='__main__':
    q=Path(sys.argv[1])
    for name in sys.argv[2:]:
        base=read(q/f'{name}-v78.json')
        for p in sorted(q.glob(f'{name}-*.json')):
            m=measure(base,read(p))
            print(name,p.stem.split('-')[-1],*(sum(m[k].values())for k in ('gains','losses','new','more')),m['public'],m['losses'])
