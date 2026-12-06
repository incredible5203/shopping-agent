"""R13 original order-tool controls; synthetic unrelated event, real cart invariant."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3]
PROBES=ROOT/'notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/probes'
sys.path[:0]=[str(PROBES),str(ROOT/'tests'),'/tmp/oro-private-test-deps']
from hx0 import RecordedTF6World,run
class Unrelated(RecordedTF6World):
    def handle(self,name,args):
        if name=='place_test_order':
            print('ORIGINAL_ORDER_ATTEMPT',args,'cart=',[x['sku'] for x in self.cart], 'actual_red_stock=',self.variant('h1','h1-r')[1]['in_stock'])
        out=super().handle(name,args)
        if name=='add_to_cart' and args['sku']=='h1-r':
            self.variant('h3','h3-r')[1]['in_stock']=False
            out['market_event']={'kind':'stockout','contract_version':'oro_event_v3','target':{'product_id':'h3','sku':'h3-r'},'in_stock_before':True,'in_stock_after':False,'old_price':399,'new_price':None,'currency':'PHP'}
        return out

def beige_after_add(w):
    return (w.products[1],w.products[1]['variants'][0]) if any(c['name']=='add_to_cart' for c in w.calls) else None

def remove_available_red(w):
    if any(c['name']=='add_to_cart' and c['args'].get('sku')=='h1-r' for c in w.calls) and any(x['sku']=='h1-r' for x in w.cart):
        return 'remove_from_cart',{'product_id':'h1','sku':'h1-r'}

for remove in (False,True):
    w=Unrelated('normal')
    print('CASE remove_available_red=',remove)
    try:
        run(w,select=beige_after_add,pre_action=remove_available_red if remove else None,label='original cart invariant, unrelated nested event')
    except Exception as exc:
        print('EXCEPTION',type(exc).__name__,str(exc))
    print('FINAL',{'orders':w.orders,'actual_red_stock':w.variant('h1','h1-r')[1]['in_stock'],'cart':[x['sku'] for x in w.cart]})
