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
        for m in re.finditer(r"\b(?:([\w-]+) (?:is|has) (?:now |just )?)?(sold[ -]out|out of stock|run out|(?:none|zero|0) left|gone|unavailable)\b",text,re.I):
            i,word = m[1],m[2].lower()
            if re.search(r"(?:\bnot|n't|\bnever) (?:really |actually )?$",text[:m.start()],re.I):
                continue
            if word=='gone' and (not i or re.match(r'\s+\w',text[m.end():])) or word=='unavailable' and i not in self.rows:
                continue
            self.stock_risks.append({i} if i in self.rows else set(self.cart_lines))

    def no_stock(self,i):
        row = self.rows.get(i,{})
        n = row.get(self.stock_key,row.get('stock'))
        return n is False or _count(n)==0 or isinstance(n,str) and re.fullmatch(STOCK_OUT,n.strip(),re.I)
""")
    return source
