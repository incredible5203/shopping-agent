"""Replay later demands and lookalikes through scripted shopper, reader, basket and terminal tool calls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from safety48 import *
import orders46 as shop
def design():
    for k,i,flip,price,steps in itertools.product(range(12),range(2),range(2),('low','high'),(13,30)):
        yield k,i,flip,price,steps
def run(a):
    cues=REQUIRE+STOP+[NEAR[i] for i in [0,1,2,3,6,7]]
    mod=shop.f.store.load(a)
    out={}
    for k,i,flip,price,steps in design():
        key='/'.join(map(str,(k,i,flip,price,steps)))
        args=('scope',i,flip,price,'probe','blank','direct',steps,4)
        with patch.object(shop,'cues',lambda f:{'probe':cues[k]}):
            out[key]=dict(text=cues[k],kind='duty' if k<3 else 'stop' if k<6 else 'near',**shop.one(mod,args))
        assert out[key]['result']['steps']<=steps
    print(a,len(out),Counter((v['kind'],v['result']['end']) for v in out.values()),flush=True)
    return out
if __name__=='__main__':
    shop.f.t,shop.f.reader,shop.f.store=setup(Path(sys.argv[1]))
    data={a:run(a) for a in ('B',FINAL,'Z')}
    write('dispatch.json.xz',data)
