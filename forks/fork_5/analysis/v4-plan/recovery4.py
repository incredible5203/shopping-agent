"""Prescribe a replacement after a live stock failure. No search success is assumed."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import matrix4 as m
from worlds4 import p,d,o,deepcopy

def replay(a,case):
    q=p.initial(a,remaining=11)
    q.msg_limit=1 if case=='no-contact-left' else 2
    q.budget=10
    q.schemas['put']['properties']['units']['minimum']=0
    q.roles['offer']='inspect'
    tool=p.tool('inspect',sku='string')
    tool['function']['description']='Read the current offer and stock for this SKU.'
    d.e.add_tools(q,[tool])
    alt='C-452'
    q.rows[alt]=dict(p.ROW,sku=alt,price=11 if case=='above-cap' else 9)
    q.seen_order.append(alt)
    q.rows_rev+=1
    old=p.ARTICLE
    current={old:1}
    wire=[]
    bills=[]
    contacts=[]
    def route(path,body):
        if path!='/environment/call':
            bills.append(d.dump_request(body))
            text=d.stores.system(body)
            if 'STEPS DUE NOW:' not in text: return p.reply({})
            if len(contacts)<1+int(alt in current):
                amount=8 if alt not in current or case=='old-total' else 9
                return p.reply(dict(call=dict(tool='contact',args={'message':f'Do you approve this order at {amount}?'})))
            line=1 if case=='old-claim' else len(q.done_log)
            return p.reply(dict(call=None,steps=[dict(done=True,step=p.DUTY,lines=[line])]))
        action=body['action']
        name,args=action['name'],action['args']
        wire.append(deepcopy(action))
        assert body['step']==1+len(wire)<=q.max_steps
        if name=='contact':
            contacts.append(args['message'])
            obs={'reply':'No.' if case=='denied' and len(contacts)>1 else 'Yes.'}
        elif name=='inspect':
            ident=args['sku']
            obs=q.rows[ident].copy()
            if ident==old or case=='second-sold':obs['stock']=0
            if ident==alt and case=='second-repriced':obs['price']=10
        elif name=='put':
            if args['units']==0 and case!='removal-ignored':current.pop(args['sku'],None)
            if args['units']>0: current[args['sku']]=args['units']
            obs={'cart':[dict(sku=k,units=v) for k,v in current.items()],
                 'amount_due':sum(q.rows[k]['price']*v for k,v in current.items()),'ok':True}
            if case=='unconfirmed' and args['units']>0:obs['partial']=True
        else:
            assert name=='pay'
            obs={'ok':True}
        return p.result(dict(step=body['step'],finished=name=='pay',observation=obs))
    p.Proxy.target=route
    old_key=q.gate_key('order')
    assert q.gate('order')[0] and old_key in q.gate_ok
    q.verdicts[q.check_key([old])]=True
    q.act('pay',{})
    original_grant=old_key in q.gate_ok
    old_grade=q.verdicts.get(q.check_key([old]))
    first=q.finished
    if not first:
        q.act('pay',{})
        assert not q.finished
        q.cart_writes([dict(sku=old,units=0),dict(sku=alt,units=1)])
        q.act('pay',{})
        assert not q.finished
        if case!='no-second-proof':
            q.gate('order')
            q.act('pay',{})
    assert all(r['kind'] not in ('crash','soft_crash') for r in q.trace)
    assert q.msg_used==len(contacts)<=q.msg_limit and q.left()>=0 and q.billed+q.unknown<=48855
    return dict(actions=wire,contacts=contacts,first_paid=first,paid_basket=current if q.finished else None,
                original_grant=original_grant,old_grade=old_grade,steps=len(wire),requests=len(bills),models=bills,
                paid=q.billed,unknown=q.unknown,hold=q.dispatch_hold)

def study():
    o.pin()
    rows={}
    for flags in ('','FH',m.FINAL):
        a=m.source(flags)[1]
        rows[flags or 'v3']={case:replay(a,case) for case in ('valid','old-total','old-claim','second-sold','second-repriced',
                             'above-cap','denied','no-contact-left','unconfirmed','removal-ignored','no-second-proof')}
    return d.pack(rows)
if __name__=='__main__':
    assert __debug__
    print(o.encode(study()),end='')
