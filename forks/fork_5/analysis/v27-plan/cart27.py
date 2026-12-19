"""Locate writes made after an incomplete search, including outside the action loop."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial27 import *

def inspect_case(a,g,k):
    log=[]
    orig=a.Loom.act
    def track(self,name,args):
        if name!=self.roles.get('cart'):return orig(self,name,args)
        stack=[]
        frame=sys._getframe(1)
        while frame and len(stack)<12:
            stack.append(frame.f_code.co_name)
            if stack[-1]=='agent_main':break
            frame=frame.f_back
        entry=dict(early=None in self.page_gap,owed=any(x is not None for x in self.page_gap),
                   edited=self.cart_touched,stack=stack,step=self.step)
        data=orig(self,name,args)
        entry.update(returned=data is not None,reason=self.dispatch_hold)
        log.append(entry)
        return data
    with patch.object(a.Loom,'act',track):
        row=cases27.one(a,g,k)
    return normalize(row),log

def study(record):
    pinned()
    data={}
    for arm in (BASE,BASE+'Y',BASE+'Z',FINAL):
        a=fresh(variant(arm))
        group=data[arm]={}
        for g,keys in [('entry',['edge','price-sort']),('uncertain',['duplicate','empty','more','partial','stale']),
                       ('required',['quoted','no-price'])]:
            suffix=arm[len(BASE):]
            rows=get(BASE,g) if not suffix else read('ending/'+suffix+'/'+g+'.json.xz')
            for key in keys:
                for size in ('one','pair'):
                    k=key+'/0/0/'+size
                    row,events=inspect_case(a,g,k)
                    assert row==rows[k]
                    if key in ('edge','quoted'):
                        assert row['result']=='correct' and events and all(e['returned'] for e in events)
                    if g=='uncertain' or key=='price-sort':
                        assert not row['actual'] and all(e['early'] for e in events)
                        if 'Z' in suffix:assert not row['cart'] and all(not e['returned'] for e in events)
                        else:assert row['cart'] and any(e['returned'] for e in events)
                    group[g+'/'+k]=dict(outcome=row['result'],cart=row['cart'],writes=events)
        print(arm,Counter((e['stack'][0],e['returned']) for r in group.values() for e in r['writes']))
    check('cart.json',data,record)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    study('--record' in sys.argv)
