"""Plan whole baskets using the same scoped comparisons as the final check."""


def apply(s):
    def edit(old,new):
        nonlocal s
        assert s.count(old)==1,old
        s=s.replace(old,new)

    def span(anchor,start,end,new):
        nonlocal s
        i = s.index(start,s.index(anchor))
        s=s[:i]+new+s[s.index(end,i+len(start)):]

    edit('def _condition(obj,text):','def _condition(obj,text,proposed=None):')
    span('def _condition(obj,text,proposed=None):','    for i,q in obj.cart_lines.items():','\n','    for i,q in (obj.cart_lines if proposed is None else proposed).items():')
    edit('    def price_limit(self,owners=None):\n        held = {i:n for i,n in self.cart_lines.items() if n}',
         '''    def price_limit(self,owners=None,proposal=None):
        held = {i:n for i,n in self.cart_lines.items() if n} if proposal is None else proposal
        preview = proposal is not None and held!=self.cart_lines''')
    edit('            applies = _condition(self,text)','            applies = _condition(self,text,held)')
    edit("""        only = self.total_only() if hasattr(self,'total_only') else None
        costs = {i:self.price_of(i) for i in held}
        if owners is None and any(n for n,_ in risks):""",
         """        only = self.total_only() if not preview and hasattr(self,'total_only') else None
        costs = {i:_v22_row_price(self,self.rows.get(i) or {}) if preview and self.price_key else self.price_of(i) for i in held}
        if proposal is None and owners is None and any(n for n,_ in risks):""")
    edit('sum(costs[i]*held[i] for i in held) + self.fees()', 'sum(costs[i]*held[i] for i in held) + (0 if preview else self.fees())')
    edit("        old = self.invoice if view and self.invoice.get('at',-1)>=self.cart_at else {}", """        previous = self.invoice
        if view and previous.get('at',-1)<self.cart_at and previous.get('rev',-1)>=0 and cart==previous.get('cart') and (type(rev) is not int or rev<=previous['rev']):
            self.view_applied = self.step
            return
        old = self.invoice if view and self.invoice.get('at',-1)>=self.cart_at else {}""")
    # A speculative basket has no acquired quote. Final writes that invalidate an
    # invoice must still obtain a current bill, including all applicable fees.
    edit('    def review_affordable(self, ident, qty):', '''    def basket_plan(self, ranked):
        if not ranked or len(ranked)>256 or any(not ids for ids in ranked):
            return {}
        qty = [item.qty for item in self.items]
        work = 256
        def choose(k, owners):
            nonlocal work
            if k==len(ranked):
                plan = {i:qty[ns[0]-1] for i,ns in owners.items()}
                if any(self.allocation_faults(owners)):
                    return {}
                if not self.price_limit(owners,plan):
                    return plan
                return {}
            for i in ranked[k]:
                if work<=0:
                    break
                work -= 1
                if i in owners:
                    continue
                found = choose(k+1,{**owners,i:[k+1]})
                if found:
                    return found
            return {}
        return choose(0,{})

    def review_affordable(self, ident, qty):''')
    edit('        if price is None or not isinstance(self.budget, (int, float)) or isinstance(self.budget, bool):\n            return True\n        return price <= self.budget',
         """        if price is None or not _v22_number(self.budget) or self.__dict__.get('conditional_caps'):
            return True
        return price <= self.budget""")
    edit('    if not cat_key or not obj.items or obj.bound:\n        return {}\n    live = {need for _, need in obj.needs_now()}', '''    if not obj.items or obj.bound:
        return {}
    live = {need for _, need in obj.needs_now()}''')
    edit('    plan = {}\n    ranked = []\n    for number, item in enumerate(obj.items, 1):','''    if not cat_key:
        if len(obj.items)!=1 or len(held)!=1 or obj.incidents or pick or obj.budget is not None or obj.fees() or obj.missing_bill() or obj.cost_changes():
            return {}
        item = obj.items[0]
        if not any(obj.allocation_faults({held[0]:[1]})):
            return {}
        def exact(i):
            row = obj.full[i]
            title = str(row.get('title') or '').removesuffix(i).strip()
            if _words(title)!=_words(item.name) or not _v22_number(row.get('price')) or row['price']<0:
                return False
            for need in live:
                part = _v16_plain(need)
                if part and _attribute(_words(part[1])) and _product_fact(obj,i,part[0])!=_spelling(part[1]):
                    return False
            return _v22_number(row.get('stock')) and row['stock']>=item.qty and obj.buyable(i) and i not in obj.unavailable and _v16_fit(obj,i,1)
        ids = [i for i in obj.full if i not in held and exact(i)]
        return obj.basket_plan([sorted(ids,key=lambda i:obj.full[i]['price'])])
    plan = {}
    ranked = []
    for number, item in enumerate(obj.items, 1):''')
    span('def _v16_rescue_plan(obj):','        ranked.append((order, item.qty))','\n\ndef _v16_rescue(obj):','''        ranked.append(order)
    return obj.basket_plan(ranked)
''')
    edit('        picks = dict(swap or {})','        picks = dict(swap or {})\n        choices = {n:[i] for n,i in picks.items()}')
    span('    def review_plan(self, swap=None):','            picks[number] = pick','    @_soft((False, \'\'))\n    def review_buy', '''            picks[number] = pick
            choices[number] = list(dict.fromkeys([pick]+ids))
        return self.basket_plan([choices[n] for n in range(1,len(self.items)+1)])

''')
    target = "        return any((isinstance(s, dict) and 'integer' in _kinds(s) and (s.get('minimum') == 0) for s in props.values()))"
    edit(target,r"""        counts = [s for s in props.values() if isinstance(s,dict) and 'integer' in _kinds(s)]
        if len(counts)==1 and 'minimum' not in counts[0] and any(
                re.match(r'\s*set (?:the )?(?:cart )?quantity\b[^.!;]*[.!;]\s*(?:zero|0) removes (?:it|the (?:item|listing))(?=[.!;]|$)',str(t.get('function',{}).get('description','')),re.I)
                for t in self.tools if t.get('function',{}).get('name')==name):
            return True
        return any(s.get('minimum')==0 for s in counts)""")
    edit('        done = []\n        for args in calls:\n            if self.incidents',"""        done = []
        if calls:
            order = sum(p['messages'] for p in self.process if p['when']=='order')
            reserve = sum(p['messages'] for p in self.process if p['when']=='end' and self.gate_due('end'))
            bill = bool(self.invoice)
            if bill and self.roles.get('cart_view') not in self.schemas and self.fees():
                return ''
            extra = int(not self.incidents or bool(reserve))
            if order>self.msg_limit-self.msg_used or len(calls)+order+reserve+1+bill+extra>self.left():
                return ''
        for args in calls:
            if self.incidents""")
    edit("            done.append(_dump(args))\n        faults = []", """            done.append(_dump(args))
            if self.veto() or self.__dict__.get('cart_pending') or any(not self.buyable(i) or self.rows.get(i,{}).get(self.stock_key or 'stock')==0 for i in lines):
                return ''
        if calls and self.cart_lines!=lines:
            return ''
        if calls and bill and not self.receipt():
            self.verify_cart()
            if not self.receipt() or self.cart_lines!=lines:
                return ''
        if calls and self.price_limit():
            return ''
        faults = []""")
    edit("        if calls is None or len(calls) + 1 + order_msg + reserve > obj.left():", """        if calls and not obj.incidents and not obj.approval_due() and not obj.veto() and obj.price_limit() and not obj.gate_due('end') and len(calls)+1+reserve+bool(obj.invoice)>obj.left():
            return None,'A fitting replacement is available but the remaining steps cannot cover the change.'
        if calls is None or len(calls) + 1 + order_msg + reserve > obj.left():""")
    edit("            bought, said = _v16_rescue(self)\n            if self.finished", """            bought, said = _v16_rescue(self)
            if bought is None:
                return said
            if self.finished""")
    edit("                bought, said = _v16_rescue(self) if not self.finished and (not self.is_buy(name, args)) else (False, '')\n                if bought:",
         "                bought, said = _v16_rescue(self) if not self.finished and (not self.is_buy(name, args)) else (False, '')\n                if bought is not False:")
    return s
