"""One remaining action, or a costly delay while an order is still repairable."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core22 import *
import products20 as p, refresh20 as r, shops

def apply(code,arm='last'):
    mark='        if self.finished or self.broke or self.left() <= 0 or self.loop_calls >= loop_cap or self.cost >= spend_cap:'
    assert code.count(mark)==1
    reason="self.dispatch_hold in ('unverified item assignment','quantity assigned to wrong item','wrong total quantity','unverified budget or limit exceeded')"
    test=dict(simple='self.left()==1 and not self.process and '+reason,last='self.left()==1 and '+reason,two='self.left()<=2 and '+reason,
              impatient='self.loop_calls>=5 and '+reason,wide='self.left()==1 and self.dispatch_hold')[arm]
    return code.replace(mark,'        if '+test+':\n            return False\n'+mark)

def run(code):
    a=ex.load(code)
    data={}
    class Short(p.Shop):
        def __init__(self,*args):
            super().__init__(*args)
            self.view['max_steps']=cap
            if reverse:self.view['opening']['results'].reverse()
    with patch.object(p,'Shop',Short):
        for cap in (3,4,8):
            for reverse in (False,True):
                for group in ('shared','mixed'):
                    for case in ('named','opposite','swap','dear','pending'):
                        row=p.one(a,'table',group,case)
                        assert row['steps']<=cap
                        data[f'goods/{cap}/{group}/{int(reverse)}/{case}']=row
    for lane in shops.LANES:
        for ticks in (1,5,12,24):
            key=f'{lane}/{ticks}'
            data['retry/'+key]=r.entry(a,'retry',r.Loop,key)
    return normalize(data)
