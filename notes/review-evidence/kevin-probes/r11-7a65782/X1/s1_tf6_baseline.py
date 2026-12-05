"""S1: sanity + TF6 real shapes. Does X1 complete the public TF6 request?"""
import sys, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
from model import IdealModel

def show(tag, world, events, proxy, m):
    wf = m._captured[-1]
    print('==', tag)
    print('  calls   :', [c['name'] + ('(' + c['args'].get('sku', c['args'].get('product_id', '')) + ')' if c['args'] else '') for c in world.calls])
    print('  orders  :', world.orders, ' finished:', world.finished, ' inference attempts:', len(proxy.inference_requests))
    print('  last diagnostics:', wf.diagnostics[-3:])
    return wf

for variant in ('plain', 'fallback'):
    for mode in ('normal', 'stockout'):
        for complete in (False, True):
            m = load(); w = RealTF6World(mode, complete_flag=complete); model = IdealModel(w, variant)
            h, ev, px = run(m, w, model)
            wf = show('goals=%s mode=%s search_complete_flag=%s' % (variant, mode, complete), w, ev, px, m)
            if not w.finished or not w.orders:
                for key in [('h2', 'h2-b'), ('h1', 'h1-r'), ('h3', 'h3-r')]:
                    if key in wf.listings:
                        lines = [{'id': key[0], 'sku': key[1], 'quantity': 1, 'item': '1'}]
                        print('   feasible', key, '=', wf.feasible(lines), ' eligible =', wf.eligible('1', key), ' inventory_complete =', wf.inventory_complete('1'))
