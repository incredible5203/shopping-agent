"""Recheck direct availability of unreserved lines after cart insertion."""
def apply(s):
    needle='        found = _learn_id([node])'
    assert s.count(needle)==1
    s=s.replace(needle, '''        if any(_words(k) in ('cart id','quote id','request id') for k in node) and any(isinstance(v,list) for v in node.values()):
            return None
'''+needle)
    anchor="                self.fresh_evidence(name, seen)"
    assert s.count(anchor)==1
    s=s.replace(anchor,anchor+r'''
                if self.cart_lines and name in (self.roles.get('open'),self.roles.get('offer')):
                    i=args.get(self.single_target(name))
                    if isinstance(i,str) and i in self.cart_lines:
                        doc=_words(' '.join(t['function'].get('description') or '' for t in self.tools))
                        if re.search(r'\b(?:no (?:inventory|stock) is reserved|not reserved|(?:does|do) not reserve|(?:no|without) (?:(?:cart|stock|inventory) )?reservations?|zero stock (?:means|cannot)|backorders are prohibited)\b',doc):
                            row=seen if isinstance(seen,dict) else {}
                            n=row.get(self.stock_key or 'stock')
                            units=re.search(r'\bstock (?:field )?(?:in|counts|is|shows)(?: available| individual| physical)* units\b',doc)
                            invalid=any(row.get(k) for k in ('stale','partial','cached','historical','preview','expired')) or row.get('current') is False
                            self.__dict__.setdefault('refresh_failed',{})[i]=bool(invalid or data.get('replayed') or self.ident(row)!=i or n is False or n==0 or units and (type(n)!=int or n<self.cart_lines[i]))''')
    anchor="        for i,q in lines.items():\n            n=self.rows.get(i,{}).get(self.stock_key)"
    assert s.count(anchor)==1
    return s.replace(anchor,"""        for i,q in lines.items():
            if self.__dict__.get('refresh_failed',{}).get(i):
                return True
            n=self.rows.get(i,{}).get(self.stock_key)""")
