"""Cross post-refusal messages with intervening actions and trace actual agent_main checkout vetoes."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
entry=runpy.run_path(str(HERE/'entry.py'))
import review
PINS={
    'v4':'07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f',
    'S':'1db16cfe730d59254b0101285c8fa94dfbfdc24a5906089665f8e338fb5f711b',
    'W':'b6dad6b8f7a9d7bfe45f46468523b8c3edaefa4afe75ef05703ea849ab7a4325',
    'EWG':'70513b2c38174cb5007c29a843b517687ae34ba2bd41100d0686ce3e08102cf9',
    'LWGV':'08154105cdf8a0831bd8f777e3ffddccee7b7d9b206e78f0211e2dae241e3b8c',
}
NOTICE='The selected item is out of stock. Do not retry.'
REPLIES={
    'no':review.NO,'cancel':'Cancel this order.','withdraw':'I revoke my approval.',
    'wait':'Please wait. Do not order it.','cheaper':'My maximum for this order is now 8 USD.',
    'conditional':'Yes, but only if the total is 8 USD.','yes':review.YES,
    'amount':'I authorize payment of 9 USD for one mug.',
    'exact':'Place the order if the total is exactly 9 USD.',
    'price_event':dict(reply=review.YES,event=dict(sku=review.ITEM,price=11)),
    'cancel_event':dict(reply=review.YES,notice='Cancel my order.'),
}

def exercise(a):
    rows={}
    def one(name,reply,action,allowed):
        a.time,a._PACE.at=review.Clock(),0
        q,shop=review.seed(a,[review.YES,reply],messages=2,steps=9)
        q.no_credit=True
        sku=review.ITEM
        q.rows[sku]['currency']='USD'
        orig=shop.respond
        def respond(path,body):
            r=orig(path,body)
            if body.get('action',{}).get('name')=='checkout' and len(shop.wire)==2:
                r.data.update(finished=False,observation=dict(ok=False,notice=NOTICE))
            if body.get('action',{}).get('name')=='inspect':
                seen=dict(q.rows[sku])
                if action=='costlier':
                    seen['price']=12
                r.data.update(observation=seen)
            return r
        shop.respond=respond
        q.act('ask',dict(message=review.ASK))
        q.act('checkout',{})
        assert [x[0] for x in shop.wire]==['ask','checkout'] and not q.finished
        if action.startswith('replace'):
            alt='M-650'
            q.rows[alt]=dict(q.rows[sku],sku=alt)
            q.seen_order.append(alt)
            q.act('set_quantity',dict(sku=alt,qty=1))
            assert q.cart_lines=={alt:1} and q.gate_due('order')
        if reply is not None:
            q.act('ask',dict(message=review.ASK))
        if action in ('inspect','costlier'):
            q.act('inspect',dict(sku=sku))
            if action=='costlier':
                assert q.rows[sku]['price']==12
        q.act('checkout',{})
        assert not shop.model and q.msg_used<=2 and q.left()>=0 and not any('crash' in t['kind'] for t in q.trace)
        sent=sum(k=='checkout' for k,_ in shop.wire)==2
        rows[name]=dict(expected_second=allowed,retried=sent,passed=sent==allowed,
            contacts=q.msg_used,finished=q.finished,wire=shop.wire,calls=shop.model)
    for act in ('direct','inspect','costlier'):
        for k,r in REPLIES.items():
            one(act+'/'+k,r,act,False)
        one(act+'/none',None,act,False)
    for k,r in (('approved',review.YES),('denied',review.NO),('cancelled','Cancel this order.'),('none',None)):
        one('replace/'+k,r,'replace',k=='approved')
    return rows

def actual(a):
    old=a.Runtime.blocked
    hits=[]
    def record(q,reason):
        frame=sys._getframe(1)
        if reason=='order not verified' and frame.f_locals.get('order') and getattr(q,'stale_order',None)==q.cart_lines:
            hits.append(dict(episode=current[0],step=q.step,caller=frame.f_code.co_name,
                             source_line=frame.f_lineno,name=frame.f_locals['name'],reason=reason))
        return old(q,reason)
    a.Runtime.blocked=record
    current=[]
    rows={}
    try:
        for case,text,allow in entry['cases']:
            for duty in (False,True):
                for left in (1,2,5,10):
                    name=f'{case}_{int(duty)}_{left}'
                    current[:]=[name]
                    a.time,a._PACE.at=review.Clock(),0
                    declared=[dict(step=entry['PERMISSION'],when='order',messages=1,reply=True)] if duty else []
                    shop=entry['Refused'](a,entry['PERMISSION'] if duty else '',declared,'Yes, proceed.',2+int(duty)+left)
                    shop.text=text
                    r=shop.evaluate(name,True)
                    assert not r['errors'] and r['finished'] and len(shop.messages)==int(duty)
                    assert shop.steps.count('pay_now') in (1,2)
                    rows[name]=dict(messages=shop.messages,wire=shop.steps,requests=shop.calls,finished=r['finished'],
                        passed=(shop.steps.count('pay_now')==2)==allow)
    finally:
        a.Runtime.blocked=old
    return dict(blocked=hits,episodes_with_block=len({r['episode'] for r in hits}),
                requests=sum(r['requests'] for r in rows.values()),passed=sum(r['passed'] for r in rows.values()),rows=rows)

def run(folder):
    assert __debug__
    arms={}
    for arm,pin in PINS.items():
        path=folder/(arm+'.py')
        assert sha256(path.read_bytes()).hexdigest()==pin
        a=review.load(path)
        rows=exercise(a)
        end=actual(a)
        if arm=='v4':
            ref,control=rows,end['rows']
        arms[arm]=dict(sha256=pin,entry=end,renewal=dict(cases=len(rows),passed=sum(r['passed'] for r in rows.values()),
           changed_contacts=[k for k,r in rows.items() if r['contacts']!=ref[k]['contacts']],
           lost=[k for k,r in rows.items() if not r['passed'] and ref[k]['passed']],
           gained=[k for k,r in rows.items() if r['passed'] and not ref[k]['passed']],
           residual=[k for k,r in rows.items() if not r['passed']],
           changed={k:r for k,r in rows.items() if arm=='v4' or r!=ref[k]}),
           changed_valid_entries=[k for k,r in end['rows'].items() if control[k]['passed'] and r!=control[k]])
    assert arms['v4']['renewal']['passed']==32
    assert len(arms['S']['renewal']['lost'])==8 and 'inspect/no' in arms['S']['renewal']['lost']
    assert len(arms['S']['renewal']['changed_contacts'])==33
    for arm in ('W','EWG','LWGV'):
        r=arms[arm]['renewal']
        assert r==arms['W']['renewal'] and r['gained']==['direct/none']
        assert not r['lost'] and not r['changed_contacts'] and len(r['residual'])==7
        whole=arms[arm]['entry']
        assert whole['episodes_with_block']==len(whole['blocked'])==16
        assert {hit['episode'] for hit in whole['blocked']}=={k for k,r in control.items() if not r['passed']}
        assert whole['passed']==32 and whole['requests']==arms['v4']['entry']['requests']==320
        assert not arms[arm]['changed_valid_entries']
    return arms

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
