"""Attribute every additional message-model request to an actual phase and compare a denial control."""
from collections import Counter
import json,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy26 import ARM,v
import negative26 as n, scope26
t=n.t

def sample(code,measure,denial):
    a=t.api['load'](v.write(code))
    shop=t.api['Shop']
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
        rows=measure(a)
    data=dict(zip(rows,reports,strict=True))
    for k,row in rows.items():
        assert data[k]['wire']==row['wire'] and len(data[k]['phases'])==row['calls']
    return data

def run():
    report={}
    for name,measure in [('physical-duties',t.b.duties),('physical-authorization',t.a.observe),('extra-grants',n.grants),('scope',scope26.observe)]:
        record=v.c.read(v.HERE/'out'/('pilot-'+name+'.json'))
        base=sample('base',measure,False)
        trial=sample(ARM,measure,False)
        negative=sample('base',measure,True)
        changed={k for k in base if base[k]!=trial[k]}
        assert changed==set(record['NJ']['changes'])
        details={}
        counts=Counter()
        for k in sorted(changed):
            b,r=base[k],trial[k]
            assert b['done'] and r['done'] and r['wire']==b['wire'][:-1]+[['decline',{}]]
            assert b['wire'][-1]==['checkout',{}]
            assert r==negative[k],(k,r,negative[k])
            delta=Counter(r['phases'])
            delta.subtract(b['phases'])
            extra=len(r['phases'])-len(b['phases'])
            assert 0<extra<=6 and round(r['usd']-b['usd'],7)==round(0.00015*extra,7)
            counts.update(delta)
            details[k]=dict(before=b,after=r,denial=negative[k])
        report[name]=dict(n=len(base),extra=counts,details=details)
    return dict(base=v.PIN,trial=v.c.info(v.variant(ARM))['sha256'],panels=report)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
