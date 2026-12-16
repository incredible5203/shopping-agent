"""Preserve search availability semantics and avoid redundant verification."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, (old, src.count(old))
        src = src.replace(old, new)

    edit("if self.stock_key and node.get(self.stock_key) is False:", "if self.stock_key and old.get(self.stock_key) is True and node.get(self.stock_key) is False:")
    edit('''            if not view and self.price_key in row:''', '''            if not view:
                self.examined.add(ident)
            if not view and self.price_key in row:''')
    edit('''        if view:
            rows = seen.get('lines', [])''', '''        if view:
            self.examined.add(None)
            rows = seen.get('lines', [])''')
    edit('''        if self.incidents:
            return self.verify_cart()
        ids =''', '''        if self.incidents and self.checkout_risks():
            return self.verify_cart()
        ids =''')
    edit('''                    reread = self.reread_offers() if self.left() >= 9 and not self.incidents else ''\n''', """                    reread = self.reread_offers() if self.left() >= 9 and not self.checkout_risks() else ''
""")
    edit('''if self.left() >= 9 and not self.incidents and self.unread_lines()''', '''if self.left() >= 9 and not self.checkout_risks() and self.unread_lines()''')
    return src
