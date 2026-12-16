"""Count actual remaining work before a voluntary preflight read."""


def patch(src):
    def edit(a, b):
        nonlocal src
        assert src.count(a) == 1, a
        src = src.replace(a, b)

    edit("    def verify_cart(self):", """    def read_room(self):
        due = sum(p['messages'] for p in self.process if p['when'] in ('order', 'end') and self.gate_due(p['when']))
        if due > self.msg_limit - self.msg_used or self.rushed() or self.broke or self.finished:
            return False
        n = max(1, len(self.cart_ids()))
        repair = n + 3 if n > 1 and not self.incidents else 0
        return self.left() >= 2 + due + n + repair

    def verify_cart(self):""")
    assert src.count('self.left() >= 9 and not self.checkout_risks()') == 2
    src = src.replace('self.left() >= 9 and not self.checkout_risks()', 'self.read_room() and not self.checkout_risks()')
    edit("        reserve = 1 + int(any(p['when'] == 'end' and p['messages'] for p in self.process))",
         """        reserve = 1 + sum(p['messages'] for p in self.process if p['when'] in ('order', 'end') and self.gate_due(p['when']))""")
    edit("        if due() and view in self.schemas", "        if due() and not self.rushed() and view in self.schemas")
    return src
