"""Known answer fields and genuine compound questions, used to falsify broad blockers."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cases17 as c
from core17 import ex,normalize,patch,orders15

def run(code):
    a=ex.load(code)
    data={}
    for brand in ('Z','North Shore'):
        for mode,question in [('bare','Which finish would you like?'),
                              ('value','For the card, which finish would you like?'),
                              ('answer','Which finish would you like for the card and its matching sleeve?'),
                              ('nested','Which finish would you like?')]:
            real=orders15.p.setup
            def setup(agent,cfg):
                q=real(agent,cfg)
                send=q.send
                def replacement(items,*args,**kwargs):
                    if not q.msg_used:items=[(1,'finish',question)]
                    return send(items,*args,**kwargs)
                q.send=replacement
                return q
            with patch.object(orders15.p,'setup',setup):
                data[brand+'/'+mode]=c.episode(a,mode,('Azure','coral','azure','azure',[2]),brand,mode=mode)
    return normalize(dict(valid=data))
