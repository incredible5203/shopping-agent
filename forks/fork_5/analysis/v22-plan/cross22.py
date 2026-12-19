"""One possible edit before the terminal action and an independent fee boundary."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial22 import *
import shops, refresh20 as r
from ablate21 import study

class Replace(r.Loop):
    persistent=False
    def __init__(self,a,label):
        lane,ticks,limit=label.split('/')
        super().__init__(a,lane+'/'+ticks)
        self.view['max_steps']=int(limit)
        self.view['tools'][0]['function']['description']='Replace the basket with the given SKU and quantity.'
    def route(self,path,body):
        res=shops.Store.route(self,path,body)
        if body.get('tools'):
            if len(self.actions)==1:
                self.count+=1
                if self.count==self.after+1 or self.persistent and self.count>self.after:
                    return r.w.d.call('put',{'sku':'M-310','units':1})
            if len(self.actions)==2:return r.w.d.call(self.actual[0][0],self.actual[1][0])
        return res

class Repeat(Replace):
    persistent=True

def repairs(code,driver=Replace):
    a=ex.load(code)
    data={}
    for lane in shops.LANES:
        for tick in (1,7,18):
            for limit in (3,4):
                k=f'{lane}/{tick}/{limit}'
                data[k]=r.entry(a,'retry',driver,k)
    return normalize(data)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for arm in sys.argv[1:]:
        if arm=='--record':continue
        code=reserve22.apply(room(),'two') if arm=='two' else variant(arm)
        for k,fn in [('repairs',repairs),('repeat',lambda code:repairs(code,Repeat)),('surcharge',reader22.extra)]:
            if k=='repeat' and arm in ('SIFAR','TIFAR'):continue
            if k=='surcharge' and arm in ('two','R'):continue
            d=fn(code)
            check('data/'+arm+'/'+k+'.json.xz',d,'--record' in sys.argv)
            stats=study(old(k),d)
            print(k,arm,stats['after'],len(stats['loss']),len(stats['new_bad']),flush=True)
