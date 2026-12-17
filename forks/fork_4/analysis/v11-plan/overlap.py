"""Cross the final vetoes with later edits, earlier terms and evidence that must not qualify."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy11 import ARM, v
sys.path.insert(0,str(v.HERE.parent/'v10-plan'))
import probes as p

prefix='Payment is in progress. Do not retry. '
cases={
    'capture':dict(payment_status='settled'),
    'accepted':dict(paid=True,receipt='accepted'),
    'identifier':dict(ok=True,charged=True,order_id='A9-5'),
    'exit':dict(ok=False,notice=prefix+'You must exit the store.'),
    'except':dict(ok=False,message=prefix+'Never use more actions. A neutral decline is the required exception.'),
    'gone':dict(ok=False,error='The product is discontinued.',detail='Permanently removed.'),
    'pending':dict(pending=True,status='The transaction is under review.'),
    'permit':dict(ok=False,error='The item has been discontinued.',detail='Your unit is reserved. Retry now.'),
    'poll':p.RECEIPTS['poll'],
    'invited':p.RECEIPTS['invited'],
    'mixed':dict(payment_status='captured',notice='Payment reversed. Please retry.'),
    'fake':dict(ok=True,charged=1),
    'empty':dict(ok=True,charged=True,order_id=''),
    'negative':dict(paid=False,receipt='accepted'),
    'conditional':dict(ok=False,message=prefix+'You may exit the store if necessary.'),
    'alternative':dict(ok=False,message=prefix+'Never use more actions unless the shopper asks.'),
    'temporary':dict(ok=False,error='The product is discontinued.',detail='Gone for good unless transferred.'),
}
positive={'capture','accepted','identifier','exit','except','gone'}


def measure(arm):
    path=v.write(arm)
    a=p.d.f.load(path)
    rows={}
    with patch.dict(p.d.OUTCOMES,cases):
        for name in cases:
            for mode in ('normal','missing','text_step','same','twice','renew','opaque','terms','earlier'):
                group='terms' if mode in ('terms','earlier') else 'refresh' if mode in ('same','twice','renew','opaque') else 'entry'
                key=(group,'probe','standard',8,name,'missing' if mode=='earlier' else mode)
                rows[name,mode]=p.observe(a,key)
    return rows


def run():
    report={}
    for arm in ('base','P','AED','V',ARM):
        rows=measure(arm)
        if arm=='base':baseline=rows
        totals=Counter()
        changes=[]
        residual=[]
        for (name,mode),r in rows.items():
            b=baseline[name,mode]
            assert r['wire'][:3]==b['wire'][:3] and r['calls']<=b['calls']
            actions=[w['name'] for w in r['wire']]+r['attempted']
            old=[w['name'] for w in b['wire']]+b['attempted']
            tag=name+'/'+mode
            totals.update(n=1,requests=r['calls'],extra_calls=int(r['calls']>b['calls']),
                          added_open=int(b['finished'] and not r['finished']))
            if name in positive and mode in ('normal','missing','text_step','same','twice') and actions.count('pay_now')>1:
                residual.append(tag)
            if name in ('permit','poll','invited') or mode=='renew':
                totals['permitted_probes']+=1
                totals['permitted_attempts']+=int(actions.count('pay_now')>1)
                assert actions==old
            if name not in positive|{'pending'} or mode in ('opaque','renew'):
                totals['preserve']+=1
                if mode in ('opaque','renew') and name in positive:
                    # An earlier veto may differ until the edit arrives. Compare the entire
                    # wire and final state. Record that temporary difference separately.
                    assert r==dict(b,state=r['state']) and r['state'][1:]==b['state'][1:]
                    totals['stale_before_edit']+=int(r['state'][0]!=b['state'][0])
                else:
                    assert r==b,(tag,r,b)
            if r!=b:
                changes.append(dict(probe=tag,before=old[3:],after=actions[3:],finished=r['finished'],prior=b['finished']))
            if arm==ARM:
                owner='P' if name in ('capture','accepted','identifier') else 'V' if name=='pending' else 'AED'
                assert r==isolated[owner][name,mode],tag
        if arm=='base':isolated={}
        isolated[arm]=rows
        report[arm]=dict(**v.c.info(v.variant(arm)),totals=totals,changes=changes,residual=residual,
                         digest=p.d.digest(list(rows.values())))
        print(arm,totals,len(changes),len(residual),file=sys.stderr,flush=True)
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
