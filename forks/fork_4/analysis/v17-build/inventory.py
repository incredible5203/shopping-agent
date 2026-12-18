"""Independent bounded checkout experiments using the real environment lane and store reader."""
from collections import Counter
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL, FILES, HERE, actual
sys.path.insert(0,str(HERE.parent/'v16-plan'))
import stock16 as legacy
from hashlib import sha256

d=legacy.d
DELAY='An unchanged product page is not evidence of recovery.'
RULE=DELAY+' Replace the sold out item before paying.'
RESTORED='Your original units are already reserved. The earlier order can be resubmitted unchanged.'
SHORTAGE='One of the selections has just run out. Pick a replacement.'
CASES=('required','alternate_rule','compare','discard','retry','reject_group','prior_exemption','later_exemption',
       'prior_replay','later_replay','new_quote','changed_stock','corrected','missing_policy','automatic',
       'substitution','cancellation')
ALLOW={'prior_exemption','later_exemption','corrected','automatic','substitution'}
BLOCK={'required','alternate_rule','cancellation'}


def attempt(a,key):
    mode,width,reverse=key
    q,s=d.setup(a,[(SHORTAGE,d.SOLD)],left=10)
    q.roles.update(open='detail',compare='read_variant')
    q.schemas['read_variant']=q.schemas['detail'].copy()
    q.view['terms']=dict(alternate_rule=DELAY+' Wait for a confirmed replacement.',
                         missing_policy=DELAY,automatic=RESTORED).get(mode,RULE)
    for sku,item in q.rows.items():
        s.view[sku]=dict(item)
    initial=q.cart_lines.copy()
    ids=[d.SKU,d.EXTRA,d.ALT,d.EXTRA2][:width]
    if reverse:
        ids.reverse()
    respond=s.respond
    envelopes=[]
    chronology=[]
    def network(path,body):
        if path!='/environment/call' or 'actions' not in body:
            return respond(path,body)
        batch=body['actions']
        later=not s.notes
        envelopes.append(dict(step=body['step'],names=[item['name'] for item in batch],later=later))
        if len(envelopes)==1 and mode in ('retry','reject_group'):
            status=503 if mode=='retry' else 422
            return SimpleNamespace(error=dict(status=status,body='No store result'),data=None)
        observations=[]
        for action in batch:
            s.actions.append(action)
            observations.append(s.view[action['args']['sku']].copy())
        data=dict(observations=observations,step=body['step']+len(batch)-1,replayed=False,finished=False)
        if mode==('later_exemption' if later else 'prior_exemption'):
            data['terms']=RESTORED
        if mode==('later_replay' if later else 'prior_replay'):
            data['replayed']=True
        return SimpleNamespace(error=None,data=data)
    def inspect(items,before):
        batch=[dict(name='detail',args=dict(sku=k)) for k in items]
        if mode=='compare' and before:
            batch[-1]['name']='read_variant'
        q.env.foresee(batch)
        for act in batch[:1] if before and mode=='discard' else batch:
            reply=q.act(act['name'],act['args'])
            assert reply
            q.observe(act['name'],reply['observation'])
            log()
    def log():
        chronology.append([q.step,q.env.count,len(q.step_rows),q.env.unused,len(q.env.kept)])
    with patch.object(s,'respond',network):
        inspect(ids,True)
        first=d.attempt(q)
        assert first and not first['finished'] and not s.notes
        log()
        held=bool(getattr(q,'supply_hold',None))
        if mode=='new_quote':
            s.view[d.EXTRA]['price']+=2
        if mode=='changed_stock':
            s.view[d.EXTRA]['stock']+=3
        if mode=='corrected':
            s.view[d.EXTRA]['notice']=RESTORED
        inspect(sorted(initial,reverse=reverse),False)
        if mode=='substitution':
            for sku,qty in ((d.SKU,0),(d.ALT,1)):
                change=q.act('set_quantity',dict(sku=sku,qty=qty))
                assert change and change['observation']['ok']
                q.observe('set_quantity',change['observation'])
                log()
            assert q.cart_lines!=initial
        if mode=='cancellation':
            q.cancelled=True
        blocked=q.stale_order==q.cart_lines
        d.attempt(q)
    assert q.left()>=0 and not s.invalid and len(s.orders)<=1
    assert envelopes and (mode!='retry' or len(envelopes)==3)
    assert (mode!='discard' or q.env.unused==width-1)
    return dict(order=bool(s.orders),finished=q.finished,held=held,blocked=blocked,steps=chronology,
                requests=s.models,actions=s.actions,groups=envelopes,reads=q.env.grouped,discarded=q.env.unused)


def run():
    report={}
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            actual(path)
        a=d.load(path)
        a.time=legacy.s.inventory['api']['old']['Clock']()
        totals=Counter()
        groups={}
        rows={}
        changes=[]
        for mode in CASES:
            for width in (3,4):
                for reverse in (False,True):
                    key=mode,width,reverse
                    name=f'{mode}/{width}/{int(reverse)}'
                    x=rows[name]=attempt(a,key)
                    b=x if label=='base' else report['base']['rows'][name]
                    assert x['steps']==b['steps'] and x['groups']==b['groups'] and x['requests']==b['requests']
                    changed=x['actions']!=b['actions']
                    if changed:
                        changes.append(name)
                        assert b['actions'][:-1]==x['actions'] and b['actions'][-1]['name']=='checkout'
                    for t in (groups.setdefault(mode,Counter()),totals):
                        t.update(n=1,changed=changed,complete=x['finished'],orders=x['order'],
                                 prohibited=mode in BLOCK and x['order'],permitted=mode in ALLOW and x['order'],
                                 lost=mode in ALLOW and b['order'] and not x['order'],added=x['order'] and not b['order'],
                                 outside=changed and mode not in BLOCK,open_added=b['finished'] and not x['finished'],
                                 requests=x['requests'])
        print(label,totals,changes,file=sys.stderr,flush=True)
        report[label]=dict(rows=rows,groups=groups,totals=totals,changes=changes,sha256=sha256(path.read_bytes()).hexdigest())
    assert report['source']==report['distribution']
    return dict(arms=report)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
