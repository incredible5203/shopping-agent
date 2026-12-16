"""Use the current cart's authoritative merchandise and charges at every order boundary."""


def patch(src: str) -> str:
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, (old, src.count(old))
        src = src.replace(old, new)

    def replace_before(left, right, value=''):
        start = src.index(left)
        edit(src[start:src.index(right, start)], value)

    # Replace the earlier minimum of two prices and the subtotal-only preflight.
    # All callers use the same policy with the confirmed order amount.
    replace_before('def _v16_line_price(', 'def _v17_every(', '''def _v16_budget_reason(obj):
    return obj.price_limit()


''')
    replace_before('    def cart_total_said(', '    def tell_total(', '''    def order_figures(self):
        lines = dict(self.cart_lines)
        if self.invoice:
            return self.receipt().get('due'), lines
        prices = {i:self.price_of(i) if self.price_key else self.rows.get(i,{}).get('price') for i in lines}
        if lines and all(_v22_number(v) for v in prices.values()):
            return sum(prices[i]*n for i,n in lines.items()), lines
        return None, lines

''')
    replace_before('        prices = {i: self.price_of(i) for i in self.cart_ids() if (self.held_units',
                   '        if self.approval_due()')
    edit('        self.incidents = []', '''        self.incidents = []
        self.invoice = {}''')
    edit('        self.incidents.append(event)', '''        self.incidents.append(event)
        q = self.invoice
        event['prior_fee'] = q.get('fee')
        self.invoice = dict(at=self.step,rev=q['rev'],cart=q['cart'],reset=True) if q and (q['rev']>=0 or q.get('parts') or not q.get('bill')) else {}''')
    edit('''        if self.__dict__.get('incidents'):
            bill = self.payable()
            if ident in bill:
                return float(bill[ident][0])''', '''        if self.__dict__.get('invoice') and ident in (bill := self.payable()):
            return float(bill[ident][0])''')
    edit('        if not self.incidents or _failed(seen):', '        if _failed(seen):')
    edit('            self.read_bill(seen, view)', '''            self.read_bill(seen, view)
        if not self.incidents:
            return''')

    # Do not copy an invoice into the stored catalog. The catalog can continue
    # to receive product observations without changing the amount due.
    edit("                if verdict in ('taken', 'other'):\n                    self.cart_prices(out.get('observation'), stated)\n", '')
    edit('            if self.incidents:\n                self.cart_prices(seen, stated)\n', '')
    replace_before('    def cart_prices(', '    def settle_pending(')
    edit('        confirmed = []\n        for ident, counts in got[1].items():', '        for ident, counts in got[1].items():')
    edit('                confirmed.append(ident)\n                self.cart_lines[ident]', '                self.cart_lines[ident]')
    edit('        self.cart_prices(self.cart_view, confirmed)\n', '')

    replace_before('    def payable(', '    def price_limit(', r'''    def receipt(self):
        q = self.invoice
        if 'due' in q and q['at'] >= self.cart_at and q['lines'] == self.cart_lines and q['terms'] == self.bill_terms(q['lines']):
            return q
        return {}

    def payable(self):
        return self.receipt().get('bill',{})

    def total_only(self):
        q = self.receipt()
        if not q.get('bill'):
            return q.get('due')

    def bill_terms(self, lines):
        return self.brief.get('budget_unit'), {i:_dump([self.rows.get(i,{}).get(k) for k in ('variant','currency','denomination')]) for i in sorted(lines)}

    def read_bill(self, seen, view):
        while isinstance(seen,dict) and len(seen)==1 and isinstance(next(iter(seen.values())),dict):
            seen = next(iter(seen.values()))
        if not isinstance(seen,dict):
            return
        seen = {k:v for k,v in seen.items() if _words(k) not in ('previous','history','prior','old lines')}
        top = {_words(k):v for k,v in seen.items()}
        nested = ('charges','fees','billing','totals')
        tables = [v for k,v in top.items() if k not in nested and isinstance(v,list) and any(isinstance(r,dict) for r in v)]
        rows = tables[0] if len(tables)==1 else []
        extra = r'\b(?:fees?|tax|charges?|surcharge|discount|vat|rebate)\b|^(?:shipping|delivery|postage|handling)(?: cost)?$'
        total = r'\b(?:total|subtotal|due|payable|balance)\b'
        item = r'(?:(?:item|unit|product) )?(?:price|cost)|(?:unit|item) amount'
        extension = r'(?:extended|line) (?:price|cost|amount)'
        if len(tables)<2 and not any(re.search(extra+'|'+total,k) for k in top) and not any(isinstance(r,dict) and any(k==self.price_key or re.search(RECEIPT_PRICE,_words(k)) or re.fullmatch(item+'|'+extension,_words(k)) for k in r) for r in rows):
            return
        rev = top.get('quote revision',top.get('revision',-1))
        cart = top.get('cart id')
        old = self.invoice if view and self.invoice.get('at',-1)>=self.cart_at else {}
        prior = old.get('rev',-1)
        if type(rev) is int and 0<=rev<prior and old.get('cart')==cart:
            self.view_applied = self.step
            return
        q = dict(at=self.step,rev=prior,cart=old.get('cart'))
        if not view and self.incidents:
            e = self.incidents[-1]
            if any(i in e['price'] and p!=e['lines'][i][1] for i,(p,n) in self.payable().items()):
                e['moved'] = True
        self.invoice = q
        if type(rev) is not int or rev<prior or old and _dump(old.get('cart'))!=_dump(cart) or rev<0 and ('quote revision' in top or 'revision' in top):
            return
        q.update(rev=rev,cart=cart)
        doc = next((_words(t['function'].get('description','')) for t in self.tools if t['function']['name']==self.roles.get('cart_view' if view else 'cart')),'')
        if any(top.get(k) for k in ('stale','echo','partial','cached','has more','is partial','next page','next cursor')) or any(top.get(k,True) is not True for k in ('complete','is complete','binding')) or re.search(r'\b(?:cached|echo|nonbinding|estimate only)\b',doc):
            return
        got = _receipt_read(seen,self.rows,{})
        if not got or got[2] or len(rows)!=len(got[1]) or len(tables)>1:
            return
        unit = self.brief.get('budget_unit')
        scale = 1 if _cents_budget(self) else 100
        lines,bill,parts = {},{},{}
        if not rows:
            if not view or got[3] or not self.cart_lines or not re.search(r'bind|(?:total|amount due).*includes all',doc):
                return
            lines = dict(self.cart_lines)
        due,sub = set(),set()
        layers = [seen]
        lists = []
        for k in nested:
            group = top.get(k)
            if isinstance(group,dict):
                layers.append(group)
            elif isinstance(group,list):
                lists.append(group)
                for entry in group:
                    if not isinstance(entry,dict):
                        return
                    key = _words(entry.get('type',entry.get('name')))
                    if not re.search(extra,key):
                        return
                    layers.append({key:entry.get('amount'),**{k:v for k,v in entry.items() if k not in ('type','name','amount')}})
        for r in layers + rows:
            if not isinstance(r,dict):
                return
            line = not any(r is h for h in layers)
            if line:
                ids = [v for v in r.values() if isinstance(v,str) and v in got[1]]
                if len(ids)!=1:
                    return
                i = ids[0]
                ns = got[1][i]
                if ns==[0] and not view:
                    continue
                if len(ns)!=1 or not ns[0] or i in lines or r.get('variant')!=self.rows[i].get('variant'):
                    return
                lines[i] = n = ns[0]
                price,cost = set(),set()
            for key,v in r.items():
                k = _words(key)
                if k in ('currency','denomination','price unit','currency code'):
                    if unit and _words(v)==_words(unit):
                        continue
                    if k.startswith('currency') and _words(v)=='usd' and _words(unit) in ('us cents','us dollars'):
                        continue
                    return
                if 'variant' in k and (not line or k!='variant'):
                    return
                suffix = re.search(r'\b((?:us )?cents?|(?:us )?dollars?|usd|eur|gbp|yen|jpy|points|credits)\b',k)
                if suffix and re.search(r'price|cost|amount|total|due|fee|tax|charge',k):
                    if suffix[1] not in _words(unit) and not (_cents_budget(self) and suffix[1] in ('cent','cents')):
                        return
                    k = (k[:suffix.start()]+k[suffix.end():]).strip()
                if any(v is h for h in layers+lists):
                    continue
                add = re.search(extra,k)
                final = re.search(total,k) or line and re.fullmatch(extension,k)
                if not (add or final or line and (key==self.price_key or re.fullmatch(item,k))):
                    if not line and r is not seen:
                        return
                    continue
                if scale==100 and isinstance(v,str) and re.fullmatch(r'\$\d+(?:\.\d{1,2})?',v):
                    v = float(v[1:])
                if not _v22_number(v) or not 0<=v<2**53/scale or round(v*scale)/scale!=v:
                    return
                v = round(v*scale)
                if line:
                    if add:
                        return
                    if k=='item amount' and n>1 and not any(re.search(total,a) for a in top):
                        return
                    (cost if final else price).add(v)
                elif add:
                    k = re.sub(' (?:fee|cost|charge)$','',k)
                    if parts.setdefault(k,v)!=v:
                        return
                elif 'subtotal' in k or 'sub total' in k:
                    sub.add(v)
                else:
                    due.add(v)
            if line:
                if cost and not price and len(cost)==1 and next(iter(cost))%n==0:
                    price.add(next(iter(cost))//n)
                if cost and not price or len(price)>1:
                    return
                if price:
                    p = price.pop()
                    if cost-{p*n}:
                        return
                    bill[i] = p,n
        if bill and lines.keys()!=bill.keys() or not bill and len(due)!=1:
            return
        for label in ('fees','charges'):
            if label in parts and any(k!=label and not re.search('discount|rebate',k) for k in parts):
                summary = parts.pop(label)
                if summary!=sum(v for k,v in parts.items() if not re.search('discount|rebate',k)):
                    return
        fee = sum(-v if re.search('discount|rebate',k) else v for k,v in parts.items())
        base = sum(p*n for p,n in bill.values()) if bill else next(iter(due))-fee
        if base<0 or base+fee<0 or due-{base+fee} or sub-{base}:
            return
        term = self.bill_terms(lines)
        bill = {i:(p/scale,n) for i,(p,n) in bill.items()}
        data = dict(lines=lines,bill=bill,terms=term,fee=fee/scale,due=(base+fee)/scale,parts=dict(sorted(parts.items())))
        if old and rev==prior and (rev>=0 or not old.get('reset')) and any(old.get(k)!=v for k,v in data.items()):
            return
        q.update(data)
        for i,(p,n) in bill.items():
            self.requote(i,p,n)

''')
    edit("        return self.incidents[-1]['fee'] if self.payable() else 0", "        return self.receipt().get('fee',0)")
    edit("old and old[1] == units and old[0] != value", "old and units is None and old[0] != value")
    edit("if due and ('bill' in event and not self.payable() or due - valid", "if due and (due - valid")
    edit("or not (event.get('moved') and self.payable())", "or not (event.get('moved') and self.payable()) and not (self.payable() and event.get('prior_fee') is not None and event['prior_fee']!=self.fees())")
    edit("        if len(self.incidents) > 1 and self.repair_mark()", """        if any(type(n) is not int or n<=0 for n in self.cart_lines.values()):
            out.append('verify the quantities')
        if not self.invoice:
            for i in held:
                p = self.price_of(i)
                if p is None and self.price_key in self.rows.get(i,{}) or p is not None and (not 0<=p<float('inf') or _cents_budget(self) and p!=int(p)):
                    out.append('verify the listed price')
        if self.invoice and not self.receipt() or self.total_only() is not None and self.brief.get('pick')=='cheapest':
            out.append('verify the current cart charges')
        if len(self.incidents) > 1 and self.repair_mark()""")
    edit("                total = sum((prices[i] * self.held_units(i) for i in ids))",
         "                total = self.receipt()['due'] if self.receipt() else sum((prices[i] * self.held_units(i) for i in ids))")
    return src
