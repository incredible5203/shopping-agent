"""Test whether a narrower stop at note_reply suffices to admit the direction change."""
from pathlib import Path
from itertools import product
import json, runpy, sys

J=Path(__file__).parent
G=runpy.run_path(str(J/'trials-Codex.py'))
S=runpy.run_path(str(J/'shop-Codex.py'))
P,g=S['P'],S['g']

def narrow(s):
    old="if direct and limit=='stop'and self.cancelled_order and full(cancel_expr,instruction):"
    new="if direct and (limit=='stop'or topic and limit=='hold'and active and full(past_stop,instruction))and self.cancelled_order and full(cancel_expr,instruction):"
    assert s.count(old)==1
    return s.replace(old,new)

def check(q):
    # The second version also combines the repair with a changed cart reader.
    for arm,source in (('stop','pricedrop'),('stopverbs','joint')):
        (q/f'arms/{arm}.py').write_text(narrow(G['build'](source)))
    forms=['Cancel my purchase.','Cancel my order.','Please cancel my order.','Call off my order.','Abort this purchase.']
    out={}
    for arm in ('v84','pricedrop','joint','stop','stopverbs'):
        path=q/f'arms/{arm}.py'
        pair=g['F']['load'](str(path))
        data={}
        for text in forms:
            S['modes']['cancel']=('friend tie',False,(P['q'],text))
            rows=[S['visit'](pair,f,'cancel',0,rev,route) for f,rev,route in product(S['forms'],(0,1),('direct','finish'))]
            assert all(not r['public']['attempts'] and not r['public']['paid'] for r in rows)
            data[text]=[len(rows),sum(bool(r['edits'])for r in rows),sum(bool(r['public']['cart']) for r in rows)]
        out[arm]=dict(outcomes=data,bytes=path.stat().st_size)
        print(arm,data,flush=True)
    (q/'stop.json').write_text(json.dumps(out,sort_keys=True))

if __name__=='__main__':
    assert __debug__
    check(Path(sys.argv[1]))
