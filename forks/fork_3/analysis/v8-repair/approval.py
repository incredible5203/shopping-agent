"""Reconcile current cart prices before the final budget and signature checks."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    # Refresh the same records used by price_of and _cart_sig. Only a
    # successful cart observation with a known current quantity may update them.
    edit('def _receipt_read(seen, known, prices, prior=None):',
         'def _receipt_read(seen, known, prices, prior=None, quotes=None, price_key=None):')
    edit('                ident = ids.pop()', '''                ident = ids.pop()
                if quotes is not None and price_key and price_key in node:
                    quotes.setdefault(ident, []).append(node[price_key])''')
    edit('    def settle_pending(self) -> None:', '''    def cart_prices(self, view, confirmed):
        quotes = {}
        _receipt_read(view, self.rows, {}, quotes=quotes, price_key=self.price_key)
        for i in confirmed:
            values = quotes.get(i)
            if values:
                value = values[0] if all(v == values[0] for v in values) else None
                if value == self.rows[i].get(self.price_key):
                    continue
                self.rows[i][self.price_key] = value
                if i in self.full:
                    self.full[i][self.price_key] = value
                if self.__dict__.get('budget_said'):
                    _dollar_check(self, i)

    def settle_pending(self) -> None:''')
    old = "                verdict, stated = _receipt(expect, prior, whole, out.get('observation'), self.rows, prices, True)"
    edit(old, old + """
                if verdict in ('taken', 'other'):
                    self.cart_prices(out.get('observation'), stated)""")
    edit('        for ident, counts in got[1].items():', '''        confirmed = []
        for ident, counts in got[1].items():''')
    edit('            if counts[0]:\n                self.cart_lines[ident] = counts[0]',
         '''            if counts[0]:
                confirmed.append(ident)
                self.cart_lines[ident] = counts[0]''')
    edit('    def approval_due(self) -> bool:', '''        self.cart_prices(self.cart_view, confirmed)

    def approval_due(self) -> bool:''')
    edit('''        if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and prices and all((p is not None for p in prices.values())):''',
         '''        capped = type(self.budget) in (int, float)
        if capped and None in prices.values():
            out.append('verify the current cart prices before checkout')
        elif capped and prices:''')
    edit('self.budget + 1e-09 < v <= 10 * self.budget for v in spend',
         'self.budget + 1e-09 < v for v in spend')
    for expr in ('prices[i]', 'total'):
        edit(expr + ' <= 10 * self.budget', expr)
    return src
