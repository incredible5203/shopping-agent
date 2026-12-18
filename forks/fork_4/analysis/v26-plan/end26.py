"""Separate the cost of reserving two contacts from the effect of correct ending evidence."""
from collections import Counter
import json,re,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy26 import ARM,v
import probe26 as t
a=t.a
step='Tell me when ending without a purchase.'
notice='I am ending without a purchase.'

def measure(code,reserve,reply):
    agent=t.api['load'](v.write(code))
    pk=t.api['Shop']
    original=pk.infer
    def inferred(w,body):
        out=original(w,body)
        text=body['messages'][0]['content']
        if isinstance(text,list):text=''.join(v['text'] for v in text)
        if reply and 'STEPS DUE NOW:\n- '+step in text:
            seen=[int(n) for n,line in re.findall(r'(?m)^(\d+)\. ([^\n]*)',text) if notice in line]
            result=dict(steps=[dict(step=step,done=bool(seen),lines=seen)])
            if not seen:result['call']=dict(tool='ask',args=dict(message=notice))
            out=dict(content=json.dumps(result))
        return out
    def budget(q):return q.remaining_sends('order')+q.remaining_sends('end')
    rows={}
    with patch.object(pk,'infer',inferred),patch.object(agent.Heron,'reserved',budget if reserve else agent.Heron.reserved):
        for slots in (1,2,3):
            for n in (4,7,11):
                for form in ('direct','wait','conflict'):
                    r=a.one(agent,'quoted',form,n,True,slots)
                    r['notified']=any(name=='ask' and args.get('message')==notice for name,args in r['wire'])
                    assert not r['notified'] or not r['bought']
                    rows[f'{slots}/{n}/{form}']=r
    return rows

def run():
    report={}
    for code,summation,reply in [('base',False,False),(ARM,False,False),('N',False,False),('N',True,False),
                                  ('N',False,True),('N',True,True)]:
        rows=measure(code,summation,reply)
        if code=='base':base=rows
        totals={}
        for form in ('direct','wait','conflict'):
            counts=Counter()
            for k,r in rows.items():
                if not k.endswith('/'+form):continue
                b=base[k]
                counts.update(n=1,bought=r['bought'],done=r['done'],notice=r['notified'],
                              contacts=sum(x[0]=='ask' for x in r['wire']),calls=r['calls'],
                              open=b['done'] and not r['done'],lost=b['valid'] and not r['valid'],changed=b['wire']!=r['wire'])
            totals[form]=counts
        label=code+('-reserve' if summation else '')+('-reader' if reply else '')
        report[label]=dict(rows=rows,totals=totals,sha256=v.c.info(v.variant(code))['sha256'])
    return report
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
