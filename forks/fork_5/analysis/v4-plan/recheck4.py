"""Look for receipt resurrection and contact waste on a second pass of the same gate."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import follow4 as f
from matrix4 import d,o
p=d.p

def probe(a,case):
    q=p.initial(a,remaining=10)
    q.msg_limit=2 if case in ('room','repeat') else 1
    tool=p.tool('live',sku='string')
    tool['function']['description']='Read the current offer and stock for this SKU.'
    q.roles['offer']='live'
    d.e.add_tools(q,[tool])
    sent=[]
    def route(path,body):
        if path=='/environment/call':
            name=body['action']['name']
            sent.append(name)
            if name=='live':obs=dict(p.ROW,stock=4 if case=='positive' else 0)
            elif name=='contact':obs={'reply':'Yes.'}
            else:obs={'ok':True}
            return p.result(dict(step=body['step'],finished=name=='pay',observation=obs))
        if not sent or (case=='repeat' and len(sent)==2):
            return p.reply(dict(call=dict(tool='contact',args={'message':'Do you approve this order at 8?'})))
        return p.reply(dict(call=None,steps=[dict(done=True,step=p.DUTY,lines=[1])]))
    p.Proxy.target=route
    key=q.gate_key('order')
    assert q.gate('order')[0] and key in q.gate_ok
    q.act('pay',{})
    state=dict(receipt=1 in q.receipts,grant=key in q.gate_ok)
    before=q.calls
    if not q.finished:
        q.gate('order')
        q.act('pay',{})
    assert not [t for t in q.trace if t['kind'] in ('crash','soft_crash')]
    return dict(actions=sent,finished=q.finished,after_first=state,grant=key in q.gate_ok,
                used=q.msg_used,paused=q.order_paused==key,more_requests=q.calls-before,paid=q.billed)

def study():
    o.pin()
    rows={}
    for flags in ('','FH','FHW','FHWQ',f.PRE,f.FINAL):
        a=d.load(f.code(flags))
        rows[flags or 'v3']={case:probe(a,case) for case in ('positive','last','room','repeat')}
    return d.pack(rows)
if __name__=='__main__':
    assert __debug__
    print(o.encode(study()),end='')
