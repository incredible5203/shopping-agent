"""Resolve receipt scope once, keep contradictory evidence and compare the actual checkout terms."""


def apply(s: str) -> str:
    def edit(old, new):
        nonlocal s
        assert s.count(old) == 1, old
        s = s.replace(old, new)

    start = s.index("    def read_bill(self, seen, view):")
    end = s.index("        ignore = ", start)
    # A product table can live below several documented containers. Billing groups
    # without product rows retain their existing handling. Never mutate the reply.
    edit(s[start:end], r'''    def read_bill(self, seen, view):
        if not isinstance(seen,dict):
            return seen
        doc = next((str(t['function'].get('description','')) for t in self.tools if t['function']['name']==self.roles.get('cart_view' if view else 'cart')),'')
        uncertain = undeclared = False
        def basket(d):
            return any(basket(v) if isinstance(v,dict) else isinstance(v,list) and (re.search(r'\b(lines|items|rows)\b',_words(k)) or any(isinstance(r,dict) and any(isinstance(i,str) and i in self.rows for i in r.values()) for r in v)) for k,v in d.items())
        for _ in range(5):
            boxes = [k for k,v in seen.items() if isinstance(v,dict) and (len(seen)==1 or basket(v)) and _words(k) not in ('previous','history','prior','old lines')]
            if not boxes:
                break
            key = boxes[0]
            name = _words(key)
            outer = {k:v for k,v in seen.items() if k!=key}
            if outer and not re.search(r'\b'+re.escape(name)+r'\b',_words(doc)):
                undeclared = True
            if len(boxes)>1 or basket(outer) or re.search(r'\b(prior|previous|old|echo|example|sample|preview|history|suggest\w*|recommend\w*|cached|stale)\b',name):
                uncertain = True
            seen = dict(seen[key])
            for k,v in outer.items():
                if isinstance(v,str) and re.search(r'\b'+re.escape(_words(k))+r' is (?:(?:for )?tracking only|display information)\b',_words(doc)):
                    continue
                if k in seen and _dump(v)!=_dump(seen[k]):
                    uncertain = True
                    if _words(k) in ('quote revision','revision') and type(v) is int:
                        seen[k] = max(v,seen[k]) if type(seen[k]) is int else v
                else:
                    seen[k] = v
            if len(boxes)>1:
                break
        q = {}
        self.read_quote(seen,view,q,doc,uncertain,undeclared)
        if q:
            self.invoice = q
            for i,(p,n) in q.get('bill',{}).items():
                self.requote(i,p,n)
        return {} if uncertain or undeclared else seen

    def read_quote(self,seen,view,q,doc,uncertain,undeclared):
        fields = {_words(k):v for k,v in seen.items()}
''')
    edit('            self.read_bill(seen, view)', '            seen = self.read_bill(seen, view)')
    edit("    def fresh_evidence(self, name, seen):\n        if _failed(seen):", """    def fresh_evidence(self, name, seen):
        if _failed(seen):
            if name==self.roles.get('cart_view') and any(_words(k) in ('revision','quote revision') for k in seen):
                self.read_bill(dict(seen,partial=True),True)""")
    edit("        if not (bad or any(isinstance(v,list) for v in top.values())", r"""        required = view and re.search(r'\b(?:quote|bill|payable amount|total due|unit price) is (?:mandatory|required)\b',doc)
        if not (required or bad or any(isinstance(v,list) for v in top.values())""")
    # An untrusted revision does not supersede an earlier usable quote with a
    # valid one. Keep the highest observed counter for the same cart on failure.
    edit("""        cart = top.get('cart id')
        previous = self.invoice""", r"""        cart = top.get('cart id')
        previous = self.invoice
        versions = [v for k,v in seen.items() if _words(k) in ('quote revision','revision')]
        if len(set(map(_dump,versions)))>1:
            bad = True
            rev = max((v for v in versions if type(v) is int),default=-1)
        if undeclared or cart is not None and type(cart) not in (int,str) or re.search(r'\b(?:opaque|unordered) (?:quote )?revision\b',doc):
            bad = True
        floor = previous.get('rev',-1)
        if not view and floor>=0 and _dump(cart)==_dump(previous.get('cart')) and (type(rev) is not int or rev<=floor):
            q.update(at=self.step,cart=cart,rev=floor)
            return""")
    edit("""        if any(_dump(top[_words(k)])!=_dump(v) for k,v in seen.items()):
            return""", """        bad |= any(_dump(top[_words(k)])!=_dump(v) for k,v in seen.items())""")
    edit("        prior = old.get('rev',-1)", """        if old and ('due' not in old or old.get('at')==self.cart_at and old.get('lines')==self.cart_lines and not self.__dict__.get('approved_sig') and not self.incidents) and old['rev']<0 and old['cart'] is None and cart is not None and type(rev) is int and rev>=0:
            old = {}
        prior = old.get('rev',-1)""")
    edit("        if self.clock() > LATE_STOP and name not in {self.roles.get(k) for k in ('cart', 'cart_view', 'buy', 'refuse')}:",
         """            checked = self.terms(args),self.quote_key()
        if self.clock() > LATE_STOP and name not in {self.roles.get(k) for k in ('cart', 'cart_view', 'buy', 'refuse')}:""")
    edit("            if role and wire!=self.extras(name,args,role):", """            if ordering and (checked!=(self.terms(args),self.quote_key()) or self.approval_due() and not self.approval_matches(args)):
                return
            if role and wire!=self.extras(name,args,role):""")
    return s
