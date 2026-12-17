"""One disposable experiment on v2. Importing it reads and writes nothing."""


def transform(source: str) -> str:
    def insert(marker, code):
        nonlocal source
        if source.count(marker) != 1:
            raise ValueError('Stock trial requires one matching '+marker.strip())
        source = source.replace(marker, marker+code)

    insert('        self.sold_lines: Names = set()\n', '''        self.stock_risks = []
        self.stock_attempt = (-1,set())
''')
    insert("                data['observation'] = self.unspelled(name, data.get('observation'))\n",
           """                if name==buy and order and not data.get('finished'):
                    self.stock_attempt = self.step,set(self.cart_lines)
                    if any(s in self.spoken(data['observation']) for s in self.sold_lines):
                        self.stock_risks.append(self.stock_attempt[1])
""")
    insert("        self.note_sold = bool(gone) or got.get('sold_out') is True\n",
           r"""        step,ids = self.stock_attempt
        if self.note_sold and self.step==step:
            named = [{i} for i in ids.intersection(gone) if re.search(r'(?<![\w-])'+re.escape(i)+r'(?![\w-])',' '.join(lines))]
            self.stock_risks.extend(named or [ids])
""")
    insert('    def basket_ok(self):\n', """        for ids in self.stock_risks:
            if ids.intersection(self.cart_lines) and not any(self.no_stock(i) for i in ids.difference(self.cart_lines)):
                return False
""")
    insert('        return self.basket_ok()\n', """
    def no_stock(self,i):
        row = self.rows.get(i,{})
        n = row.get(self.stock_key,row.get('stock'))
        return n is False or _count(n)==0 or isinstance(n,str) and re.fullmatch(STOCK_OUT,n.strip(),re.I)
""")
    return source
