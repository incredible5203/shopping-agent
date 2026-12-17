"""Preserve procedure reserves and revisit viable candidates when checkout evidence changes."""


def patch(src):
    def edit(old,new):
        nonlocal src
        assert src.count(old)==1, old
        src = src.replace(old,new)

    edit("            reserve += 1\n        if self.price_approval():", """            exact = self.cart_touched and self.cart_at==self.invoice.get('at') and not self.unread_lines() and not self.read_due()
            if not exact:
                reserve += 1
        if self.price_approval():""")
    # Keep an unresolved read distinct from no match. A real refusal or
    # cancellation has separate handling. Never reorder through this branch.
    edit("        if refuse and REVIEW_BUY and go and (not self.finished):", """        if holding and self.cart_touched and self.missing_bill() and (self.bill_mark() in self.examined or self.left()==1 and self.cart_at==self.invoice.get('at')) and not self.veto() and not self.gate_due('end'):
            return 'Cannot confirm the current amount payable.'
        if refuse and REVIEW_BUY and go and (not self.finished):""")
    start = src.index("        return [sorted((limits or", src.index("    def cost_changes("))
    edit(src[start:src.index("\n",start)], """        conditions = self.__dict__.get('conditional_caps')
        changed = sorted((conditions or {}).items(),key=str)
        return [sorted((limits or {}).items(),key=str),parts,changed] if limits or parts or changed else []""")
    # Use known facts only for ranking a new plan. Checkout still validates
    # the complete confirmed basket, including fees, allocation and duties.
    edit("    def review_affordable(self, ident: str, qty: int) -> bool:",
         """    def shortlist(self,ids,number):
        if not ids:
            return ids
        limits = dict(_terms(self,self.request))
        limits.update(self.__dict__.get('amendments',{}))
        current = self.receipt()
        if not (self.incidents or current.get('parts') or any(n or each for n,each in limits)):
            return ids
        qty = self.items[number-1].qty
        changes = self.__dict__.get('conditional_caps',{})
        def viable(i):
            if i in self.depleted or i in self.gone or i in self.unavailable:
                return False
            block = _fact_block(self.full.get(i) or self.rows.get(i) or {}) or {}
            if block and any(n==number and (_shuns_ok(block,need,True) is False or _c0_broken(block,need)) for n,need in self.needs_now()):
                return False
            price = self.price_of(i)
            if price is None:
                return True
            for key,(cap,strict) in limits.items():
                n,each = key
                if key not in changes and (n==number or n==0 and each) and cap is not None:
                    cost = price if each else price*qty
                    if cost>cap+1e-9 or strict and cost>=cap-1e-9:
                        return False
            return True
        eligible = [i for i in ids if viable(i)]
        if len(eligible)>1 and current.get('parts') and self.price_limit() and len(self.items)==1:
            other = [i for i in eligible if i not in self.cart_lines]
            if other:
                return other
        return eligible

    def review_affordable(self, ident: str, qty: int) -> bool:""")
    edit("            ranked = bool(ids) and _v16_measured(self, ids)", """            ids = self.shortlist(ids, number)
            ranked = bool(ids) and _v16_measured(self, ids)""")
    edit("        if not fits:\n            return {}\n        ids = [i for i, _ in fits]", """        if not fits:
            return {}
        ids = obj.shortlist([i for i, _ in fits],number)
        if not ids:
            return {}""")
    return src
