"""PW world class extracted from p0_price.py."""
import copy
from common0 import *

class PW(RW):
    def __init__(self, mode='normal', chg_sku='h1-r', on_sku='h1-r', new=470, added='new', cart='new', event=None, ev_extra=None):
        super().__init__(mode)
        self.chg_sku, self.on_sku, self.new, self.w_added, self.w_cart, self.event_kind, self.ev_extra = chg_sku, on_sku, new, added, cart, event, ev_extra or {}
        self.fired = None
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'add_to_cart' and args['sku'] == self.on_sku and self.fired is None:
            self.fired = len(self.calls)
            pid = {'h1-r': 'h1', 'h2-b': 'h2', 'h3-r': 'h3'}[self.chg_sku]
            p, v = self.variant(pid, self.chg_sku); old = v['price']; v['price'] = self.new
            out = copy.deepcopy(out)
            if self.chg_sku == args['sku']:
                if self.w_added == 'new': out['added']['price'] = self.new
                elif self.w_added == 'old': out['added']['price'] = old
                else: out.pop('added', None)
            for line in out['cart']:
                if line['sku'] == self.chg_sku:
                    if self.w_cart == 'new': line['current_price'] = self.new
                    elif self.w_cart == 'old': line['current_price'] = old
                    else: line.pop('current_price', None)
            if self.event_kind:
                e = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': v['in_stock'], 'in_stock_before': v['in_stock'],
                     'kind': self.event_kind, 'new_price': float(self.new), 'old_price': float(old), 'target': {'product_id': pid, 'sku': self.chg_sku}}
                e.update(self.ev_extra)
                out['market_event'] = e
        return out

