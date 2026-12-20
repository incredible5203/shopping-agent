"""Probe the disputed price role after separately interpreted item facts, including an unrelated fact."""
from pathlib import Path
from itertools import product
from functools import lru_cache
import runpy,sys,json
J=Path(__file__).parent
A=J.parent
P=runpy.run_path(str(J/'products-Codex.py'))
M=runpy.run_path(str(A/'v79-build/music-Codex.py'))
G=M['G']
modes={'none':[],'true':['color: navy'],'false':['color: sand'],'irrelevant':['finish: matte'],
       'both':['color: navy','finish: matte'],'conflicting':['color: navy','finish: gloss']}
def run(path):
    pair=M['F']['load'](str(path))
    out={}
    for mode,changed,conflict in product(modes,(False,True),(False,True)):
        ep,store,lines,due=G['start'](pair,1,M['BASIC'],[M['I']],0)
        sku=next(iter(lines))
        assert ep.run_cart(lines.copy(),[],1)
        ep.take_heard(dict(needs=[dict(item=1,need=x)for x in modes[mode]]),[])
        facts=ep.needs_now()
        holds=[ep.need_holds(sku,t,True)for _,t in facts]
        ep.price_key='amount'
        amount=due-39+int(changed)
        line=dict(id=sku,item_count=1+int(conflict),qty=1,amount=amount)
        observed=dict(current_bag=[line],order_cart_total=amount)
        value=ep.quote_lines(ep.role('cart_view'),observed,lines,False)
        out[f'{mode}/{int(changed)}/{int(conflict)}']=dict(accepted=value is not None,verified=holds)
    return out
if __name__=='__main__':
    q=Path(sys.argv[1])
    results={a:run(q/f'arms/{a}.py')for a in ('v80',*P['arms'])}
    (q/'evidence.json').write_text(json.dumps(results,sort_keys=True))
    print({k:sum(r['accepted']for r in rows.values())for k,rows in results.items()})
