"""Instrument the original methods without injecting a decision or calling the model."""
from pathlib import Path
import runpy
J=Path(__file__).parent
A=J.parent
R=runpy.run_path(str(A/'v84-plan/recipient-Codex.py'))
L=runpy.run_path(str(A/'v84-build/journals-Codex.py'))
D=runpy.run_path(str(J/'dialogue-Codex.py'))
fields='mandate price_hold pay_term scheduled_cap trait_at delivery_turn delivery_term msg_used cancelled_order checkout_blocked'.split()
def snapshot(ep):
    return dict({k:getattr(ep,k,None)for k in fields},chosen=bool(getattr(ep,'chosen',None)),
        events=sorted([list(i)for i in getattr(ep,'order_events',{})]),text=getattr(ep,'request',''))
def run(path):
    pair=L['H']['F']['load'](str(path))
    cls=pair[0].Loom
    names='read_request read_limits read_budget request_scope record_spending note_reply approval_context purchase_hold refusal_stands checkout_observed act whole_cart cart_basket'.split()
    before={n:getattr(cls,n)for n in names}
    def trace(n,f):
        def observe(self,*args,**kw):
            row=dict(method=n,before=snapshot(self))
            if n=='note_reply':row.update(question=args[3],observed=str(args[0])[:320])
            if n=='act':row['tool']=args[0]
            log.append(row)
            result=f(self,*args,**kw)
            row['after']=snapshot(self)
            if n in ('request_scope','purchase_hold','refusal_stands'):row['decision']=result
            return result
        return observe
    data={}
    try:
        for n,f in before.items():setattr(cls,n,trace(n,f))
        def record(group,key,fn,*args):
            log.clear()
            row=fn(pair,*args)
            data[group+'/'+key]=dict(row=row,log=log.copy())
        log=[]
        for key in ('ordinary/low/later','relative/low/later','relative/tie/later','relative/low/waive','team/low/wait','long/low/first','separate/tie/yes'):
            record('recipient',key+'/kit/0/direct',R['H']['one'],key,'kit',0,'direct')
        for key in ('personal/wait','personal/lower','personal/waiver','personal/pay','two facts/wait','longer date/wait','buyer/restart','unknown/checkout','plaque/quote'):
            record('journals-sparse',key+'/pair/0/direct',L['H']['one'],key,'pair',0,'direct')
        for key in ('sold','revised'):
            for who in ('personal','pay','cancel'):
                record('refusal',key+'/'+who+'/direct',L['event'],key,who,'direct')
        for case in ('signal','personal','renew','later','different'):
            record('dialogue','price/'+case+'/plain/direct',D['one'],'price',case,'plain','direct')
    finally:
        for n,f in before.items():setattr(cls,n,f)
    return data
