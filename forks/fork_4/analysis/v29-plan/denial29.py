"""Compare the entire new refusal suffix with an explicit negative answer in v28."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stores29 as t
from matrix29 import v,ARM,PIN,LAST
sys.path.insert(0,str(LAST))
import study28 as s
def measure(a,negative):
    shop=s.api['Shop']
    perform=shop.run
    send=a.CartGate.message_evidence
    reports=[]
    def record(w):
        result=perform(w)
        reports.append(dict(phases=result['phases'],usd=result['usd'],wire=result['wire'],done=result['finished']))
        return result
    def answer(q,text,obs,direct=False):
        if negative and q.order_question(text):obs=dict(reply='No.')
        return send(q,text,obs,direct)
    with patch.object(shop,'run',record),patch.object(a.CartGate,'message_evidence',answer):
        rows=t.statements(a,s)
    return dict(zip(rows,reports,strict=True))
def run():
    data=v.c.read(v.HERE/'out/chosen-fresh-statements.json')
    old=s.api['load'](v.write('base'))
    new=s.api['load'](v.write(ARM))
    base,trial,no=measure(old,False),measure(new,False),measure(old,True)
    changes={}
    for k,b in base.items():
        r=trial[k]
        if b==r:continue
        assert r==no[k] and r['done'] and b['done']
        assert r['wire']==b['wire'][:-1]+[['decline',{}]]
        assert b['wire'][-1]==['checkout',{}]
        assert Counter(r['phases'])==Counter(b['phases'])+Counter(loop=3)
        assert round(r['usd']-b['usd'],7)==0.00045
        changes[k]=dict(before=b,after=r,denial=no[k])
    assert changes.keys()==data[ARM]['changes'].keys() and len(changes)==48
    return dict(control=v.PIN,sha256=PIN,n=len(base),changes=changes,extra_calls=3*len(changes))
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
