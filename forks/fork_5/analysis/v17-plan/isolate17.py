"""Separate offer enumeration from the provenance of injected readings."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cases17 as c
from core17 import ex,normalize,patch,orders15

def run(code):
    a=ex.load(code)
    data={}
    for brand in ('Z','North Shore'):
        for mode in ('bare','value','answer','reply','status','error','reason','multiple','nested'):
            expected=[2] if mode in ('bare','value','answer','reply') else []
            data[brand+'/'+mode]=c.episode(a,'plain',('Azure','coral','azure','azure',expected),brand,mode=mode)
        for label,case in {
            'numeric-match':('Series 38.','series','series 38','series',[2]),
            'numeric-missing':('Series 38.','series','series 39','series',[]),
            'numeric-order':('Series 38.','38 series','series 38','series',[2]),
            'numeric-mixed':('Series 38.','series 38 / gold','series 38','series',[2]),
            'negative-match':('No azure, only gold.','azure','gold','no azure',[2]),
            'negative-missing':('No azure, only gold.','azure','brass','no azure',[]),
            'negative-mixed':('No azure, only gold.','azure','gold / azure','gold',[]),
            'explicit-free':('No azure, only unknown.','azure','unknown','azure',[]),
            'confirmation':('Gold please.','gold','blue','gold',[1]),
            'withdrawal':('No, gold.','gold','blue','gold',[1]),
        }.items():
            data[brand+'/'+label]=c.episode(a,label,case,brand)
        real=orders15.p.setup
        for label,question in [('combined','Which finish or weight would you like?'),
                               ('unrelated','Which origin would you like?')]:
            def setup(agent,cfg):
                q=real(agent,cfg)
                send=q.send
                def replacement(items,*args,**kwargs):
                    if not q.msg_used:
                        assert len(items)==1 and items[0][1]=='finish'
                        items=[(1,'finish',question)]
                    return send(items,*args,**kwargs)
                q.send=replacement
                return q
            with patch.object(orders15.p,'setup',setup):
                data[brand+'/'+label]=c.episode(a,label,('Azure','coral','azure','azure',[]),brand)
    return normalize(dict(provenance=data))
