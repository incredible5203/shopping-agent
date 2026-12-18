"""Account for extra simple_sale calls on the earlier holds and billing panel."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy13 import ARM, FINAL, v
sys.path.insert(0,str(v.HERE.parent/'v9-plan'))
import holds


def inspect(arm):
    path=v.write(arm)
    a=holds.d.f.load(path)
    original=a.CartGate.simple_sale
    counters=Counter()
    rows={}
    def watch(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        purpose='receipt' if kwargs.get('receipt') else 'ordinary'
        counters[purpose]+=1
        if purpose=='receipt':
            counters['receipt_match']+=int(result)
            counters['receipt_'+key]+=1
        return result
    with patch.object(a.CartGate,'simple_sale',watch):
        for key in holds.CASES:
            for n in (4,8):
                for mode in ('normal','spent','disabled'):
                    record,q=holds.check(a,key,n,mode)
                    rows[key,n,mode]=record
    return dict(sha256=a.source_digest,counts=counters,episodes=len(rows),
                digest=holds.d.digest(list(rows.values())))


if __name__=='__main__':
    print(json.dumps({arm:inspect(arm) for arm in ('base',ARM,FINAL)},indent=2,sort_keys=True))
