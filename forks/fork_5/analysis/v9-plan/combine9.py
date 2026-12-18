"""Factor the first receipt, subsequent success and real contents independently."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base9 import *
import trial9 as t, chains9 as seq

def run():
    c=next(c for c in p.panel.schedule() if len(c['lines'])==2 and not c['approval'] and c['hidden'] is None and c['mode']=='basket')
    results={}
    for arm in ('','H','J','HJ','K','R','KR','HKR','JKR',t.FINAL):
        a=d.load(t.trial(arm))
        results[arm or 'v8']={first:{k:seq.run(a,c,k,first) for k in ('good','lost','extra','final-group')}
                               for first in ('ancestor','status','units')}
    selected=results[t.FINAL]
    for first,q in selected.items():
        assert q['good']['finish']=='order' and q['good']['reads']==1
        assert q['lost']['finish']=='decline' and q['lost']['reads']==1
        assert q['extra']['finish']=='decline' and q['extra']['reads']==0
        assert q['final-group']['finish']=='order' and q['final-group']['reads']==0
        for arm in ('v8','HJ','KR'):
            assert results[arm][first]['lost']['result']=='line_count'
    return d.e.normalized(results)

if __name__=='__main__':
    assert __debug__
    print(o.encode(run()),end='')
