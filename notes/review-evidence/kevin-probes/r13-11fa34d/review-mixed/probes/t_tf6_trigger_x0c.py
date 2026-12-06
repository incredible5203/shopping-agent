from hx0 import *
class Restock(RecordedTF6World):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'remove_from_cart' and args['sku'] == 'h1-r':
            self.variant('h1', 'h1-r')[1]['in_stock'] = True
        return out
def beige_after_loss(w):
    if any(c['name'] == 'remove_from_cart' for c in w.calls):
        return (w.products[1], w.products[1]['variants'][0])
    return None
def reread_red(w):
    names = [(c['name'], c['args'].get('sku')) for c in w.calls]
    if ('remove_from_cart', 'h1-r') in names and names.index(('remove_from_cart', 'h1-r')) == len(names) - 1:
        return ('inspect_stock', {'product_id': 'h1', 'sku': 'h1-r'})
    return None
run(Restock('stockout'), label='N4b red lost; restock OBSERVED (inspect red after removal); planner pushes beige', select=beige_after_loss, ask_all=False, pre_action=reread_red)
