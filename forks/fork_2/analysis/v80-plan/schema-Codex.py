"""A read needs unambiguous product quantities and a matching visible amount."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).parent
M=runpy.run_path(str(J.parent/'v79-build/music-Codex.py'))
variants=dict(single={},agrees={'qty':1},conflict={'qty':1,'item_count':2},
              missing={'qty':1,'item_count':None},boolean={'qty':1,'item_count':True},
              fractional={'qty':1,'item_count':1.2},wrong={'item_count':2},other={'qty':2},
              ambiguous={'item_count':2,'qty':1,'units':1})
def run(path):
    pair=M['F']['load'](str(path))
    ep,store,lines,due=M['G']['start'](pair,1,M['BASIC'],[M['I']],0)
    sku=next(iter(lines))
    ep.price_key='amount'
    values={}
    for write in (False,True):
        for name,extra in variants.items():
            row=dict(id=sku,item_count=1,amount=due-39)|extra
            body=dict(current_bag=[row],order_cart_total=due-39)
            result=ep.quote_lines(ep.role('cart_view'),body,lines,write)
            values[('write/'if write else 'read/')+name]=result is not None
    return values
if __name__=='__main__':
    q=Path(sys.argv[1])
    print(json.dumps({arm:run(q/f'arms/{arm}.py')for arm in sys.argv[2:]},sort_keys=True))
