"""Repeat the parent measurement and classify refusal shapes without running its code."""
from collections import Counter
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sim5 as s
from sim5 import o,d,w

def observe(agents):
    parent=o.earlier.archive()
    assert parent==o.earlier.read('archive.json')
    q={name:d.p.initial(a) for name,a in agents.items()}
    shapes=Counter()
    repeated={}
    for record,body in o.o.records():
        calls=[c for t in body['interaction'] for c in t['calls']]
        end=calls[-1]
        for i,c in enumerate(calls[:-1]):
            if c['tool_name']!=end['tool_name'] or c['args']!=end['args']:continue
            obs=c['observation']
            refusal=obs.get('refusal')
            key=record['episode']+'/'+str(i)
            shape=type(refusal).__name__
            if isinstance(refusal,list):shape+='['+','.join(sorted({type(x).__name__ for x in refusal}))+']'
            shapes[shape]+=1
            repeated[key]=dict(payload=o.sha(o.encode(obs).encode()),shape=shape,
                               recoverable={k:v.purchase_refused(dict(observation=obs)) for k,v in q.items()})
    return dict(parent_sha=o.sha(o.encode(parent).encode()),groups=parent['groups'],shapes=shapes,repeat=repeated)

if __name__=='__main__':
    assert __debug__
    o.pin()
    print(o.encode(observe(dict(v4=d.load(o.SOURCE.decode())))),end='')
