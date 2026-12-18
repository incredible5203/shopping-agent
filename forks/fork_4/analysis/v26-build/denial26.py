"""Compare each new veto with the ordinary v25 denial under the same scripted requests."""
import json,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import independent26 as i
b=i.b

def observe(file,denial=False):
    a=i.api['load'](file)
    shop=i.api['Shop']
    perform=shop.run
    writer=a.CartGate.message_evidence
    reports=[]
    def track(w):
        result=perform(w)
        reports.append(dict(phases=result['phases'],usd=result['usd'],wire=result['wire'],done=result['finished']))
        return result
    def normalize(q,text,obs,direct=False):
        if denial and q.order_question(text) and isinstance(obs,dict) and len(obs)>1:
            obs={'reply':'No.'}
        return writer(q,text,obs,direct)
    with patch.object(shop,'run',track),patch.object(a.CartGate,'message_evidence',normalize):
        rows=i.grants(a)
    return dict(zip(rows,reports,strict=True))

def run():
    from collections import Counter
    d=b.v.c.read(b.HERE/'out/new-grants.json')
    for f in b.FILES.values():b.actual(f)
    base=observe(b.CONTROL)
    source,distribution=map(observe,b.FILES.values())
    assert source==distribution
    denied=observe(b.CONTROL,True)
    result={}
    for k,old in base.items():
        new=source[k]
        if new==old:continue
        assert d['base']['rows'][k]['wrong'] and not d['source']['rows'][k]['wrong']
        assert old['wire'][-1]==['checkout',{}] and new['wire']==old['wire'][:-1]+[['decline',{}]]
        assert denied[k]==new and old['done'] and new['done']
        assert Counter(new['phases'])==Counter(old['phases'])+Counter(loop=3)
        assert round(new['usd']-old['usd'],7)==0.00045
        result[k]=dict(before=old,after=new,denial=denied[k])
    assert len(result)==16
    return dict(base=b.v.PIN,sha256=b.PIN,changes=result,additional_calls=48)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
