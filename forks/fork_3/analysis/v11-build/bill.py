"""Stage A. Resolve the visible charges without changing the observation or quantity confirmation."""


def patch(src: str) -> str:
    a = src.index('    def read_bill(self, seen, view):')
    b = src.index('    def price_limit(self):',a)
    body = src[a:b]

    def edit(old,new):
        nonlocal body
        assert body.count(old)==1, old
        body = body.replace(old,new)

    edit('        while isinstance(seen,dict)', '''        q = {}
        self.read_quote(seen,view,q)
        if q:
            self.invoice = q
            for i,(p,n) in q.get('bill',{}).items():
                self.requote(i,p,n)

    def read_quote(self,seen,view,q):
        while isinstance(seen,dict)''')
    doc = "        doc = next((_words(t['function'].get('description','')) for t in self.tools if t['function']['name']==self.roles.get('cart_view' if view else 'cart')),'')"
    edit(doc+'\n','')
    edit("        seen = {k:v for k,v in seen.items() if _words(k) not in ('previous','history','prior','old lines')}",
         doc.replace("_words(t['function'].get('description',''))","str(t['function'].get('description',''))")+r'''
        ignore = {'previous','history','prior','old lines'}
        for clause in re.split(r'[.;\n]',doc):
            text = _words(clause)
            if re.search(r'\b(?:display information|outside the cart|packing instructions|date (?:label|for)|warehouse software|already included)\b',text) and not re.search(r'\b(?:not|except|unless)\b',text):
                head = re.split(r'\b(?:is|are|records|list|lists)\b',text)[0].strip()
                for label in re.split(r',\s*|\s+and ',re.sub(r'^(?:the |fields? )| flag$','',head)):
                    if 'included' not in label or any(_words(k)==label and v is True for k,v in seen.items()):
                        ignore.add(label)
        doc = _words(doc)
        seen = {k:v for k,v in seen.items() if _words(k) not in ignore}''')
    edit("nested = ('charges','fees','billing','totals')",
         "nested = ('charges','fees','billing','totals','invoice','bill','payment summary','order summary','price breakdown')")
    edit('        if len(tables)<2 and not any(re.search(extra+', """        def monetary(group):
            return isinstance(group,dict) and any(re.search(extra+'|'+total,_words(key)) or monetary(v) for key,v in group.items())
        nested += tuple(k for k,v in top.items() if k not in nested and monetary(v))
        if len(tables)<2 and not any(re.search(extra+""")
    edit('        for r in layers + rows:', """        index = 1
        while index<len(layers):
            group = layers[index]
            for key,v in group.items():
                if isinstance(v,dict) and (_words(key) in nested or monetary(v)):
                    layers.append(v)
            index += 1
        for r in layers + rows:""")
    edit("            if isinstance(group,dict):", """            if k in top and not isinstance(group,(dict,list)) and k not in ('fees','charges'):
                return
            if isinstance(group,dict):""")
    edit("                suffix = re.search", """                minor = False
                suffix = re.search""")
    edit("                    if suffix[1] not in _words(unit)", """                    minor = suffix[1] in ('us cents','us cent') and _words(unit) in ('us dollars','usd') and scale==100
                    if not minor and suffix[1] not in _words(unit)""")
    edit("                if scale==100 and isinstance(v,str)", """                if minor:
                    if type(v) is not int or v<0 or v>=2**53 or round(v/100*100)!=v:
                        return
                    v = v/100
                if scale==100 and isinstance(v,str)""")
    edit('        if len(tables)<2 and not any(re.search(extra+', """        if len(tables)<2 and not any(k in nested or k in ('currency','denomination','stale','binding','price unit') or re.search(extra+""")
    edit("            return\n        rev = top.get('quote revision'", """            if not self.invoice or all(top.get(k,self.invoice.get(f))==self.invoice.get(f) for k,f in [('quote revision','rev'),('cart id','cart')]):
                return
        rev = top.get('quote revision'""")
    edit("        q = dict(at=self.step,rev=prior,cart=old.get('cart'))","        q.update(at=self.step,rev=prior,cart=old.get('cart'))")
    edit('        self.invoice = q\n        if type(rev)', '''        if any(_dump(top[_words(k)])!=_dump(v) for k,v in seen.items()):
            return
        if type(rev)''')
    edit('if not got or got[2] or len(rows)!=len(got[1]) or len(tables)>1:',
         'if not got or got[2] or len(tables)>1 or len(rows)<len(got[1]):')
    edit(' or i in lines or r.get(\'variant\')', " or r.get('variant')")
    edit('                lines[i] = n = ns[0]', '''                if i in lines and i not in bill:
                    return
                lines[i] = n = ns[0]''')
    edit('                if cost and not price or len(price)>1:', '''                if i in bill and (not price or bill[i][0] not in price) or cost and not price or len(price)>1:''')
    edit('        lines,bill,parts = {},{},{}','        lines,bill,parts,rates = {},{},{},{}')
    edit("                    if unit and _words(v)==_words(unit):", """                    if unit and (_words(v)==_words(unit) or {_words(v),_words(unit)}=={'usd','us dollars'}):""")
    edit("suffix[1] not in _words(unit) and not (", "suffix[1] not in _words(unit) and {suffix[1],_words(unit)}!={'usd','us dollars'} and not (")
    edit('                if scale==100 and isinstance(v,str)',r'''                if add and re.search(r'\b(?:percent(?:age)?|rate|pct)\b',k):
                    if line or not _v22_number(v) or not 0<=v<=100 or round(v*10000)/10000!=v:
                        return
                    if not re.search(r'\b(?:percent(?:age)?|pct)\b',k) or not re.search(r'\b'+re.escape(k)+r'\b.{0,50}(?:merchandise price|listed amount)',doc):
                        return
                    label = re.sub(r'\b(?:percent(?:age)?|pct)\b','',k).strip()
                    if rates.setdefault(label,v)!=v:
                        return
                    continue
                if scale==100 and isinstance(v,str)''')
    edit("        for label in ('fees','charges'):",r'''        for label,rate in rates.items():
            if not bill or label in parts:
                return
            amount,rest = divmod(sum(p*n for p,n in bill.values())*round(rate*10000),1000000)
            if rest:
                if not re.search(r'round(?:ed)? (?:half up|to (?:the )?nearest cent half up)',doc):
                    return
                amount += rest>=500000
            parts[label] = amount
        for label in ('fees','charges'):''')
    edit('        for i,(p,n) in bill.items():\n            self.requote(i,p,n)\n','')
    return src[:a]+body+src[b:]
