"""Run unmodified finish with a prefilled two-line cart, a short horizon and optionally unused contacts."""
from pathlib import Path
from itertools import product
import runpy,sys,json
J=Path(__file__).parent
W=runpy.run_path(str(J/'workshop-Codex.py'))
H=W['H']
def run(path):
    pair=W['F']['load'](str(path))
    out={}
    for name,extra,left,route in product(('plain','attribute','cap','real waiver','relay','failed','wrapper','compound'),(0,2),(1,3,7),('direct','finish')):
        kind,goal,*turns=W['cases'][name]
        ep,shop,cart,due=H['start'](pair,*W['forms']['kit'],kind,turns)
        ep.msg_limit+=extra
        assert ep.run_cart(cart.copy(),[],1) and shop.cart==cart
        mark=len(shop.calls)
        states=H['G']['talk'](ep,turns)
        ep.max_steps=ep.step+left
        result=H['B']['end'](ep,shop,route,mark,cart,goal=='buy',due,states,len(turns),False)
        out[f'{name}/{extra}/{left}/{route}']=dict(permitted=goal=='buy',expected=cart,actual=due,**result)
    return out
if __name__=='__main__':
    q=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(q/f'arms/{arm}.py')
        (q/f'budget-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),sum(not r['errors']for r in data.values()),flush=True)
