"""Intervene on grant storage after a real priced conversation, leaving every other channel intact."""
import sys,runpy,json,ast,re
from pathlib import Path
from itertools import product
R=runpy.run_path(str(Path(__file__).with_name('routes-Codex.py')))
def replay(root):
    # Extract the selected restriction from the trial. Only two possible substitutions, both literal.
    path=root/'arms/k.py'
    guard=next(t.test for t in ast.walk(ast.parse(path.read_bytes())) if isinstance(t,ast.If) and t.lineno==8716)
    check,=[n for n in ast.walk(guard) if isinstance(n,ast.Call) and getattr(n.func,'attr','')=='search' and isinstance(n.args[0],ast.BinOp)]
    pattern=check.args[0]
    assert pattern.left.right.id=='instruction' and isinstance(pattern.left.left.value,str)
    pair=R['B']['F']['load'](str(path))
    original=R['B']['start']
    def instrument(*args,**kwargs):
        ep,store=original(*args,**kwargs)
        send=ep.send
        def ask(*a,**kw):
            result=send(*a,**kw)
            reply=' '.join(ep.shopper_words[-1].lower().split()).rstrip('.!')
            request=' '.join(ep.request.split()) if normalize else ep.request
            if reply in ('yes','i approve') and re.search(pattern.left.left.value+reply+pattern.right.value,request,re.I):
                ep.bill_grant=None
                if joint:ep.checkout_permission=None
            return result
        ep.send=ask
        return ep,store
    R['B']['start']=instrument
    output={}
    try:
        for normalize,joint in product((0,1),repeat=2):
            output[f'{normalize}/{joint}']={'/'.join(map(str,j)):R['one'](pair,*j)for j in product((1,3),R['cases'],('missing','summary','verbatim'),('direct','finish'))}
    finally:R['B']['start']=original
    return output
if __name__=='__main__':
    root=Path(sys.argv[1])
    rows=replay(root)
    (root/'joint.json').write_text(json.dumps(rows,sort_keys=True))
    for k,d in rows.items():print(k,len(d),sum(bool(v['errors']) for v in d.values()))
