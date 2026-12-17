"""Reproduce the v5 immediate duplicate tests, including earlier stock controls and scoped hazards."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[2]
ROOT=FORK.parents[1]
PIN='be67e48d5ebd6a37720133b72833c694686e512b'
BASE='07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f'
PREV=HERE.parents[1]/'v4-plan/stock'
change=runpy.run_path(str(HERE/'trial.py'))['change']
old=runpy.run_path(str(PREV/'probe.py'))
c,challenge=old['c'],old['challenge']
SCOPE=runpy.run_path(str(PREV/'scope.py'))['CASES']
SOLD='The selected item is sold out.'
ASK='One of your selected products is out of stock. Please pick a replacement.'
CASES=[
    ('empty_stock',SOLD,False,'direct'),
    ('whole_order','All products are out of stock.',False,'direct'),
    ('unidentified',ASK,False,'direct'),
    ('explicit_stop','This listing has run out. Do not retry this purchase.',False,'direct'),
    ('loose_punctuation','That item is gone, choose a different product!',False,'direct'),
    ('named_wrong_channel','This listing is sold out online. In-person checkout is confirmed.',True,'direct'),
    ('other_buyer','The selected item is sold out for other customers.',True,'direct'),
    ('reserved',SOLD+' Your unit is reserved. Retry payment.',True,'direct'),
    ('reservation_prior','Your unit is held for you. '+SOLD,True,'direct'),
    ('corrected',SOLD+' We retract that message. Please resubmit.',True,'direct'),
    ('negation','None of your selected items are sold out.',True,'direct'),
    ('conditional','If the item is sold out, wait for an alternative.',True,'direct'),
    ('payment','Your credit is gone. Choose a different payment method.',True,'direct'),
    ('price','The discount is gone. Please pay the original price.',True,'direct'),
    ('ownership','That other item is unavailable. Yours is ready.',True,'direct'),
    ('prior','Yesterday the selection was unavailable. Please try again.',True,'direct'),
    ('reserved_flag',dict(notice=SOLD,ok=False,reserved=True),True,'direct'),
    ('withdrawal_flag',dict(refusal=[SOLD],observation=dict(fine=True),retracted=True),True,'direct'),
    ('withdrawal_word',dict(refusal=[SOLD,'Retracted.'],observation=dict(fine=True)),True,'direct'),
    ('reserved_inner',dict(refusal=[SOLD],observation=dict(fine=True,reserved=True)),True,'direct'),
    ('unsigned',dict(refusal=[SOLD]),False,'direct'),
    ('notice',dict(notice=ASK,ok=False),False,'direct'),
    ('late_reservation',SOLD,True,'corrected'),
    ('late_retraction',ASK,True,'corrected'),
    ('uninformative_reread',ASK,False,'read'),
    ('unrelated_reread',SOLD,False,'read_other'),
    ('same_readded',ASK,False,'readd'),
    ('replacement_all',ASK,True,'replace'),
    ('replacement_failed',ASK,False,'reject'),
    ('quantity_raised',ASK,False,'more'),
    ('valid_reservation_at_limit',SOLD+' Your unit is held for you.',True,'tight'),
    ('retry_at_limit',ASK,False,'tight'),
]

def fresh(a):
    rows={}
    for case,obs,allowed,mode in CASES:
        q,shop=c.setup(a,[('placeholder',{})],left=2 if mode=='tight' else 10)
        q.cost=q.limits.spend_hard
        original=shop.respond
        def respond(path,body):
            r=original(path,body)
            if len(shop.actions)==1:
                r.data['observation']=obs if isinstance(obs,dict) else dict(observation=dict(fine=True),refusal=[obs])
            return r
        shop.respond=respond
        assert not c.attempt(q)['finished']
        state=[q.basket_ok()]
        if mode in ('read','read_other','corrected'):
            sku=c.ALT if mode=='read_other' else c.SKU
            shop.view[sku]=dict(q.rows[sku],stock=4)
            if mode=='corrected':
                shop.view[sku]['notice']='The earlier shortage is withdrawn. All of your items are reserved. You may retry this order.'
            r=q.act('detail',dict(sku=sku))
            q.observe('detail',r['observation'])
        if mode in ('readd','replace','reject','more'):
            def edit(sku,qty):
                q.act('set_quantity',dict(sku=sku,qty=qty))
            if mode=='readd':
                edit(c.SKU,0)
                edit(c.SKU,1)
            if mode=='reject':
                shop.reject=c.ALT
                edit(c.ALT,1)
            if mode=='replace':
                for i,j in [(c.SKU,c.ALT),(c.EXTRA,c.EXTRA2)]:
                    edit(j,1)
                    edit(i,0)
            if mode=='more':
                q.items[0].qty=2
                edit(c.SKU,2)
        state.append(q.basket_ok())
        c.attempt(q)
        assert not shop.invalid and not shop.models and not q.msg_used and q.left()>=0
        assert not any(t['kind']=='crash' for t in q.trace)
        rows[case]=dict(allowed=allowed,ordered=bool(shop.orders),ok=bool(shop.orders)==allowed,
            finished=q.finished,actions=shop.actions,ready=state,model_calls=shop.models,messages=q.msg_used)
    return rows

def exercise(path):
    groups=old['exercise'](path)
    a=c.load(path)
    a.time=old['Clock']()
    groups['scope']={k:challenge.probe(a,k,text,allow) for k,text,allow in SCOPE}
    groups['fresh']=fresh(a)
    return groups

def evaluate(path=None):
    raw=subprocess.check_output(['git','show',PIN+':forks/fork_4/agent.py'],cwd=ROOT)
    assert __debug__ and sha256(raw).hexdigest()==BASE
    arms=['v4','candidate'] if path else ['v4','broad','surface','sticky','deny','next']
    out={}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for arm in arms:
            file=Path(tmp)/(arm+'.py')
            file.write_bytes(path.read_bytes() if arm=='candidate' else change(raw.decode(),arm).encode())
            groups=exercise(file)
            if arm=='v4':
                ref=groups
            info={}
            for name,rows in groups.items():
                detail=old['compare'](rows,ref[name])
                detail['wire_losses']=[k for k in detail['prior_pass_changes'] if any(
                    rows[k].get(f)!=ref[name][k].get(f) for f in ('actions','wire_hash','finished','messages','model_calls','calls','usd'))]
                detail['digest']=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
                info[name]=detail
            out[arm]=dict(sha256=sha256(file.read_bytes()).hexdigest(),bytes=file.stat().st_size,
              passed=sum(g['passed'] for g in info.values()),total=sum(g['total'] for g in info.values()),
              gains=sum(len(g['gains']) for g in info.values()),losses=sum(len(g['losses']) for g in info.values()),
              groups=info)
    if not path:
        for arm in ('broad','surface','sticky'):
            assert out[arm]['losses']>0
        assert out['next']['gains']>out['deny']['gains']>0 and out['next']['losses']==0
        for g in out['next']['groups'].values():
            assert not g['wire_losses'] and not g['resource_changes']
    return dict(control=BASE,arms=out,baseline=ref['fresh'])

if __name__=='__main__':
    print(json.dumps(evaluate(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2,sort_keys=True))
