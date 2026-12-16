"""Build the scoped payable view or a separate diagnostic from the shared parent."""


def diagnostic(src):
    """Validation-only control. Never used by patch()."""
    anchor = '    def buy_faults(self) -> list[str]:\n'
    assert src.count(anchor) == 1
    return src.replace(anchor, '''    def buy_faults(self):
        original = self.price_of
        def price(i):
            if self.incidents:
                p, n = self.incidents[-1].get('quotes', {}).get(i, (None, None))
                if p is not None and n and self.cart_lines.get(i) == n:
                    return p
            return original(i)
        self.price_of = price
        try:
            return self.trial_faults()
        finally:
            del self.price_of

    def trial_faults(self):
''')


def patch(src: str) -> str:
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, (old, src.count(old))
        src = src.replace(old, new)

    def between(start, end, value):
        begin = src.index(start)
        edit(src[begin:src.index(end, begin)], value)

    # Keep raw catalog fields intact. Every numeric reader of a held offer uses
    # a single complete receipt for the latest event and cart revision.
    edit("    return '|'.join(sorted((f'{i}*", """    extra = obj.fees() if obj.__dict__.get('incidents') else 0
    return (f'+{extra:g}|' if extra else '') + '|'.join(sorted((f'{i}*""")
    price = '    def price_of(self, ident: str) -> float | None:\n'
    assert src.count(price) == 2
    src = src.replace(price, price + '''        if self.__dict__.get('incidents'):
            bill = self.payable()
            if ident in bill:
                return float(bill[ident][0])
''', 1)
    between('        if view or name == self.roles.get(\'cart\'):\n            quotes = {}',
            '        if view:\n            self.examined.add(None)', '''        if view or name == self.roles.get('cart'):
            self.read_bill(seen, view)
''')
    anchor = '    def requote(self, ident, value, units):\n'
    edit(anchor, r'''    def payable(self):
        if self.incidents:
            e = self.incidents[-1]
            bill = e.get('bill', {})
            if bill and e['at'] >= self.cart_at and e['terms'] == self.bill_terms(bill) and {i:n for i, (_, n) in bill.items()} == self.cart_lines:
                return bill
        return {}

    def bill_terms(self, bill):
        return self.brief.get('budget_unit'), {i:(self.rows[i].get('variant'), self.rows[i].get('currency')) for i in bill}

    def read_bill(self, seen, view):
        e = self.incidents[-1]
        quotes = {}
        got = _receipt_read(seen, self.rows, {}, quotes=quotes, price_key=self.price_key)
        if not quotes and 'bill' not in e:
            return
        old = self.payable()
        if not view and any(i in e['price'] and p != e['lines'][i][1] for i,(p,n) in old.items()):
            e['moved'] = True
        e['bill'] = {}
        if not got or got[2] or not quotes or quotes.keys() != got[1].keys():
            return
        while isinstance(seen, dict) and len(seen) == 1 and isinstance(next(iter(seen.values())), dict):
            seen = next(iter(seen.values()))
        if not isinstance(seen, dict):
            return
        tables = [v for v in seen.values() if isinstance(v, list)]
        if len(tables) != 1 or len(tables[0]) != len(quotes):
            return
        fee = 0
        total = []
        terms = self.bill_terms(quotes)
        for r in [seen] + tables[0]:
            if not isinstance(r, dict):
                return
            if r is not seen:
                ids = [v for v in r.values() if isinstance(v,str) and v in quotes]
                if len(ids) != 1 or r.get('variant') != terms[1][ids[0]][0]:
                    return
            for k, v in r.items():
                key = _words(k)
                if 'variant' in key and (k != 'variant' or r is seen):
                    return
                if key in ('currency','denomination','price unit','currency code') and (not terms[0] or _words(v) != _words(terms[0])):
                    return
                if re.search(r'\b(?:fee|fees|tax|shipping|delivery|charge|total|subtotal)\b', key):
                    if r is not seen or not _v22_number(v) or not 0 <= v < float('inf'):
                        return
                    if 'total' in key:
                        total.append(v)
                    else:
                        fee += v
        bill = {}
        for i, values in quotes.items():
            n = got[1][i]
            p = values[0]
            if len(n) != 1 or not n[0] or len(values) != 1 or not _v22_number(p) or not 0 <= p < float('inf'):
                return
            bill[i] = p, n[0]
        due = fee + sum(p*n for p, n in bill.values())
        if any(abs(v-due) > 1e-9 for v in total) or fee and not total or view and old and old != bill:
            return
        if fee != e.get('fee', 0):
            self.approved_sig = None
        e.update(bill=bill, at=self.step, fee=fee, terms=terms)
        for i, (p, n) in bill.items():
            self.requote(i, p, n)

    def price_limit(self):
        if not self.incidents:
            return ''
        held = self.cart_lines
        costs = {i:self.price_of(i) for i in held}
        each = self.brief.get('budget_scope') == 'each'
        if _v22_number(self.budget) and costs and None not in costs.values():
            due = max(costs.values()) if each else sum(p*held[i] for i,p in costs.items()) + self.fees()
            if due > self.budget + 1e-9:
                return 'the updated prices exceed the budget'
        if len(self.items) > 1:
            for part in re.split(r'\balso\b|[;\n]', self.request, flags=re.I):
                cap = re.search(r'\b(?:spend|at most|up to|budget(?: of)?)\s+(\d+(?:\.\d+)?)\s+(?:us )?cents?\b', part, re.I)
                n = self.owner_of(part) if cap else 0
                if n:
                    unit = re.match(r'\s*(?:each|per unit)\b',part[cap.end():],re.I)
                    for i,p in costs.items():
                        if _v22_owner(self,i) == n and (p is None or p*(1 if unit else held[i]) > float(cap[1])+1e-9):
                            return 'verify the item budget'
        return ''

    def fees(self):
        return self.incidents[-1]['fee'] if self.payable() else 0

''' + anchor)
    edit("if due and (due - valid or not any(", "if due and ('bill' in event and not self.payable() or due - valid or not (event.get('moved') and self.payable()) and not any(")
    edit("        out = self.checkout_risks()\n        pend", """        out = self.checkout_risks()
        limit = self.price_limit()
        if limit:
            out.append(limit)
        pend""")
    edit("def _v16_budget_reason(obj):\n", """def _v16_budget_reason(obj):
    if obj.incidents:
        return obj.price_limit()
""")
    between('    if obj.incidents:\n        current = [obj.price_of(i) for i, _ in lines]',
            '    if not lines or not (view', '')
    edit('        said = self.cart_total_said()\n        if said is not None:', '''        if self.payable():
            return self.fees() + sum(self.price_of(i)*n for i,n in lines.items()), lines
        said = self.cart_total_said()
        if said is not None:''')
    edit("and (budget > 0):\n            self.budget = budget", "and (budget >= 0):\n            self.budget = budget")
    return src
