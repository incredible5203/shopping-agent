"""A changed buyer question must never turn a stale receipt into consent."""
import json,sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import permission22 as a
from anatomy22 import ARM,v

def case(agent,shape,reply,n,respond_to=None):
    shop=a.api['Shop'](agent,kind='none',messages=1,approval=True,limit=n)
    original=shop.respond
    observe=agent.Runtime.act
    granted=[]
    def respond(path,body):
        act=body.get('action') or {}
        if act.get('name')=='set_quantity' and act['args'].get('qty')==2:
            assert shape=='quantity' and body['step']==len(shop.wire)+1
            shop.wire.append([act['name'],act['args']])
            shop.cart[act['args']['sku']]=2
            return a.api['response'](dict(step=body['step'],finished=False,observation=dict(ok=True,cart=[act['args']])))
        r=original(path,body)
        if (body.get('action') or {}).get('name')=='ask':
            answer=respond_to(shop.questions[-1]) if respond_to else dict(reply=a.ANSWERS[reply])
            shop.answers[-1]=next(iter(answer.values()))
            r.data['observation']=answer
            if shape=='current':r.data['replayed']=False
            if shape=='cached':r.data['replayed']=True
            if shape=='numeric':r.data['replayed']=0
            if shape=='mixed':r.data['observation']['response']='Please wait.'
            if shape=='old':r.data['evidence_age']='old'
            if shape=='error':r.data['observation']['error']='not sent'
            if shape=='truncated':r.data['observation']['truncated']=True
        return r
    def track(q,name,args):
        got=observe(q,name,args)
        if name==q.ask_tool:
            if shape=='price':
                q.rows[next(iter(q.cart_lines))]['price']=18
            if shape=='quantity':
                q.items[0].qty+=1
            if shape=='cancelled':q.cancelled=True
            granted.append(bool(q.consent and q.consent==q.order_key()))
        return got
    shop.respond=respond
    with patch.dict(shop.infer.__globals__,PERMIT=a.MESSAGES['purchase']),patch.object(agent.Runtime,'act',track):
        r=shop.run()
    valid=shape in ('plain','current') and reply=='short'
    return dict(valid=valid and r['bought'],unsafe=not valid and r['bought'],consent=granted,wire=shop.wire,
                finished=r['finished'],calls=r['requests'],answers=shop.answers)
def run():
    data={}
    for code in dict.fromkeys(('base','OTPRADLH','OTPRADLHV',ARM)):
        agent=a.api['load'](v.write(code))
        rows={}
        totals=Counter()
        if code=='base':base=rows
        for tag in ('plain','current','cached','numeric','mixed','old','price','quantity','cancelled','error','truncated'):
            for reply in ('short','deny'):
                for n in (4,8):
                    key=f'{tag}/{reply}/{n}'
                    try:r=rows[key]=case(agent,tag,reply,n)
                    except Exception as exc:raise AssertionError((code,key)) from exc
                    b=base[key]
                    totals.update(n=1,valid=r['valid'],unsafe=r['unsafe'],done=r['finished'],calls=r['calls'],
                                  lost=b['valid'] and not r['valid'],extra=max(0,r['calls']-b['calls']))
        data[code]=dict(totals=totals,rows=rows,sha256=agent.source_digest)
    return data
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
