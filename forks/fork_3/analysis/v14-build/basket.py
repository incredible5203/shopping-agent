"""Public checkout experiments B (physical stock) and D (safe improvement)."""


def edit(s, before, after):
    assert s.count(before) == 1, before
    return s.replace(before, after)


def quantity(s):
    anchor = '    def buyable(self, ident):'
    s = edit(s, anchor, r'''    def short_stock(self,lines):
        for i,q in lines.items():
            n=self.rows.get(i,{}).get(self.stock_key)
            if type(n)!=int or type(q)!=int or n>=q:
                continue
            doc=' '.join(t['function'].get('description','') for t in self.tools).lower()
            if re.search(r'(?:^|[.!?])\s*(?:i )?(?:allow|accept|permit) backorders?(?:[.!?]|$)',self.request,re.I) and not re.search(r'\b(?:no|not|never) .{0,14}backorder',self.request,re.I) and 'backorder' in doc:
                continue
            if re.search(r'\b(?:excluding|excludes|minus|unreserved|reserved for)\b',doc):
                continue
            if re.search(r'\bstock (?:counts|in|is|shows)(?: the number of)?(?: available| individual| physical)* units\b',doc):
                return True
            pack=re.search(r'\bstock counts (?:packs|boxes|cartons) of (\d+) (?:available )?units\b',doc)
            if pack and 0<int(pack[1]) and n*int(pack[1])<q:
                return True
        return False

''' + anchor)
    s = edit(s, '                if any(self.allocation_faults(owners)):',
             '                if self.short_stock(plan) or any(self.allocation_faults(owners)):')
    anchor = "            if faults:\n                self.__dict__['c0_faults'] = faults"
    return edit(s, anchor, '''            if self.short_stock(self.cart_lines):
                if not faults and not args and not self.process:
                    _v16_rescue(self)
                return
''' + anchor)


def objective(s):
    anchor = '    def review_on(self):'
    s = edit(s, anchor, r'''    def improve(self):
        pick=self.brief.get('pick')
        cart=self.roles.get('cart')
        if pick not in ('cheapest','most','least') or len(self.items)!=1 or len(self.cart_lines)!=1 or self.process or self.incidents or self.invoice or self.buys or self.left()<7 or self.rushed() or not self.cart_sets(cart):
            return True
        old=next(iter(self.cart_lines))
        doc={t['function']['name']:_words(t['function'].get('description','')) for t in self.tools}
        pay=doc.get(self.roles.get('buy'),'')
        if self.cart_lines[old]!=1 or old.lower() in self.request.lower() or re.search(r'\b(keep|retain|do not (replace|switch)|no substitutions)\b',self.request,re.I) or 'no extra charges' not in pay or 'listed' not in pay or re.search(r'\b(fees?|tax|shipping|except|unless|discount|surcharge)\b',pay) or not re.search(r'\bzero removes\b',doc.get(cart,'')):
            return True
        plan=_v16_rescue_plan(self)
        if not plan or old in plan:
            return True
        new=next(iter(plan))
        n=self.rows[new].get(self.stock_key)
        if n is not True and (type(n)!=int or n<1):
            return True
        if pick=='cheapest':
            a,b=self.price_of(old),self.price_of(new)
            if a is None or b>=a:
                return True
        else:
            a,b=(_v16_measure_at(self,i) for i in (old,new))
            if not a or not b or not a[1] or a[1]!=b[1] or (a[0]-b[0])*(1 if pick=='least' else -1)<=0:
                return True
        calls=self.cart_calls(plan,[old])
        if not calls or len(calls)!=2:
            return True
        for j,args in enumerate(calls[::-1]):
            faults=[]
            args=_shape(args,self.schemas[cart],'args',faults)
            if faults or len(args)!=2:
                return False
            want=plan if j else {**self.cart_lines,**plan}
            for k in range(2):
                reply=self.act(cart,args)
                seen=(reply or {}).get('observation')
                if type(seen)!=dict or type(seen.get('lines'))!=list or self.finished or any(type(r)!=dict or r.keys()!=args.keys() for r in seen['lines']):
                    return False
                got=_receipt_read(seen['lines'],self.rows,{})
                if not got or len(got[1])!=len(seen['lines']) or got[1]!={i:[q] for i,q in (self.cart_lines if 'error' in seen else want).items()}:
                    return False
                if set(seen)=={'lines'}:
                    self.note_cart(cart,args)
                    self.observe(cart,seen)
                    break
                if k or set(seen)!={'lines','error'} or not re.fullmatch(r'(?:cart )?(?:write|change|update|edit) (?:refused|rejected)',str(seen['error']),re.I):
                    return False
            if self.veto() or self.invoice or not self.buyable(new) or self.rushed():
                return False
        return self.cart_lines==plan and not self.buy_faults()

''' + anchor)
    anchor = '''                self.__dict__['c0_blocks'] = int(self.__dict__.get('c0_blocks') or 0) + 1
                return None'''
    s = edit(s, anchor, anchor + '''
            if not args and not wire and not self.improve():
                self.edit_hold=self.step
                return''')
    anchor = '        role = self.ending(name,args)\n        original = role and _dump(args)'
    return edit(s,anchor,anchor+'''
        if self.__dict__.get('edit_hold',-2)>self.cart_seen_at and (role or name==self.roles.get('cart')) and not self.veto():
            return''')
