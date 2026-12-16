"""Reconcile a price warning with current evidence and the shopper's terms."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, (old, src.count(old))
        src = src.replace(old, new)

    edit("            event['price'].update(lines)", """            event['price'].update(lines)
            self.approved_sig = None""")
    edit("            gone = [g for g in gone if g in self.depleted]", """            gone = [g for g in gone if g in self.depleted]
            if got.get('price_moved') is True:
                event['price'].update(event['lines'])
                self.approved_sig = None""")
    src = src.replace('and (budget > 0) and (budget != self.budget):', '''and (budget >= 0) and (budget != self.budget):
            self.approved_sig = None''', 1)
    edit('        view = name == self.roles.get(\'cart_view\')\n        if view:', '''        view = name == self.roles.get('cart_view')
        if view or name == self.roles.get('cart'):
            quotes = {}
            got = _receipt_read(seen, self.rows, {}, quotes=quotes, price_key=self.price_key)
            if got and not got[2]:
                counts = got[1]
                total = seen.get('total') if isinstance(seen, dict) else None
                if total is not None and quotes and all(len(c) == 1 and c[0] and i in quotes and type(quotes[i][0]) in (int, float) for i, c in counts.items()):
                    amount = sum(c[0] * quotes[i][0] for i, c in counts.items())
                    if type(total) not in (int, float) or abs(amount - total) > 1e-09:
                        for i in quotes:
                            self.requote(i, None, counts[i][0])
                        return
                for i, values in quotes.items():
                    if counts.get(i) and len(set(counts[i])) == 1 and counts[i][0] and all(x == values[0] for x in values):
                        self.requote(i, values[0], counts[i][0])
        if view:''')
    edit('            if self.stock_key and _v18_out_value(row.get(self.stock_key)):', '''            if not view and self.price_key in row:
                self.requote(ident, row[self.price_key], None)
            if self.stock_key and _v18_out_value(row.get(self.stock_key)):''')
    edit('    def verify_cart(self):', '''    def requote(self, ident, value, units):
        for event in self.incidents:
            if ident not in event['price']:
                continue
            quotes = event.setdefault('quotes', {})
            old = quotes.get(ident)
            if old and old[1] and units is None:
                continue
            if type(value) not in (float, int) or not 0 <= value < float('inf') or old and old[1] == units and old[0] != value:
                value = None
            quotes[ident] = (value, units)

    def verify_cart(self):''')
    edit("            if held & event['price']:", """            due = held & event['price']
            quotes = event.get('quotes', {})
            valid = {i for i, (p, q) in quotes.items() if p is not None and p == self.price_of(i) and (q is None or q == (self.held_units(i) if i in held else event['lines'][i][0]))}
            if due and (due - valid or not any(quotes[i][0] != event['lines'][i][1] for i in valid)):""")
    edit("        if verdict == 'taken':\n            changed =", """        if verdict == 'taken':
            if self.incidents:
                self.cart_prices(seen, stated)
            changed =""")
    edit("    if not lines or not (view or (reply is not None and all((i in obj.cart_said for i, _ in lines)))):", """    if obj.incidents:
        current = [obj.price_of(i) for i, _ in lines]
        if current and None not in current:
            cost = max(current) if each else sum(p * q for p, (_, q) in zip(current, lines))
            if cost > budget + 1e-09:
                return 'the updated prices exceed the budget'
        return ''
    if not lines or not (view or (reply is not None and all((i in obj.cart_said for i, _ in lines)))):""")
    return src
