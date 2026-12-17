"""One disposable experiment on v2. Importing it reads and writes nothing."""


def transform(source: str) -> str:
    def insert(marker, code):
        nonlocal source
        if source.count(marker) != 1:
            raise ValueError('Stock trial requires one matching '+marker.strip())
        source = source.replace(marker, marker+code)

    insert('        self.sold_lines: Names = set()\n', '''        self.stock_risks = []
''')
    insert("                data['observation'] = self.unspelled(name, data.get('observation'))\n",
           r"""                if name==buy and order and not data.get('finished'):
                    self.stock_notice(data['observation'])
""")
    insert('    def basket_ok(self):\n', """        for ids in self.stock_risks:
            if ids.intersection(self.cart_lines) and not any(self.no_stock(i) for i in ids.difference(self.cart_lines)):
                return False
""")
    insert('        return self.basket_ok()\n', r"""
    def stock_notice(self,seen):
        text = self.spoken(seen)
        for m in re.finditer(r"(?<![\w-])([\w-]+) (is|has|are|have) (?:now |just |both |all )?(?:sold[ -]out|out of stock|run out|gone(?!\s+\w)|unavailable|no longer available)\b",text,re.I):
            i = m[1]
            if re.search(r'\b(?:if|unless|when|whether)\b[^.?!]*$',text[:m.start()],re.I):
                continue
            if i in self.rows:
                self.stock_risks.append({i} if m[2].lower() in ('is','has') else set(self.cart_lines))
            elif re.search(r'\b(?:this|that|your|the|one|selected|other) (?:items?|products?|articles?|listings?|pick|choice|selection)$',text[:m.end(1)],re.I):
                self.stock_risks.append(set(self.cart_lines))

    def no_stock(self,i):
        row = self.rows.get(i,{})
        n = row.get(self.stock_key,row.get('stock'))
        return n is False or _count(n)==0 or isinstance(n,str) and re.fullmatch(STOCK_OUT,n.strip(),re.I)
""")
    return source


def strict(source: str) -> str:
    """Bound plural exposure separately and recognize explicit purchase prohibitions."""
    source = transform(source)
    old = """            if i in self.rows:
                self.stock_risks.append({i} if m[2].lower() in ('is','has') else set(self.cart_lines))
            elif re.search(r'\\b(?:this|that|your|the|one|selected|other) (?:items?|products?|articles?|listings?|pick|choice|selection)$',text[:m.end(1)],re.I):
                self.stock_risks.append(set(self.cart_lines))
"""
    new = r"""            plural = m[2].lower() in ('are','have')
            if i in self.rows and not plural:
                self.stock_risks.append({i})
            elif i in self.rows or re.search(r'\b(?:this|that|your|the|one|selected|other) (?:items?|products?|articles?|listings?|pick|choice|selection)$',text[:m.end(1)],re.I) or i.lower()=='offer' and re.match(r" and (?:cannot|can't|may not) be (?:bought|ordered|purchased)\b",text[m.end():],re.I):
                ids = set(self.cart_lines)
                if plural:
                    pair = re.search(r'^([\w-]+) and $',text[:m.start()],re.I)
                    if pair and pair[1] in ids and i in ids:
                        ids = {pair[1],i}
                    self.stock_risks.extend({k} for k in ids)
                else:
                    self.stock_risks.append(ids)
"""
    if source.count(old)!=1:
        raise ValueError('Stock control has changed')
    return source.replace(old,new)


def scoped(source: str) -> str:
    """Exclude status predicates restricted to a location, audience or channel."""
    source = strict(source)
    anchor = "            plural = m[2].lower() in ('are','have')\n"
    if source.count(anchor)!=1:
        raise ValueError('Plural control has changed')
    return source.replace(anchor,r"""            if re.match(r'\s+(?:for|in|at|during|via|to|except|under|with)\b',text[m.end():],re.I):
                continue
"""+anchor)
