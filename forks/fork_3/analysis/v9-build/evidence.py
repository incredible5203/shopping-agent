"""Limit stock attribution and bind each verification to the affected cart."""


def patch(src):
    def edit(a, b):
        nonlocal src
        assert src.count(a) == 1, a
        src = src.replace(a, b)

    edit("        self.incidents.append(event)", """        self.incidents.append(event)
        self.examined.clear()""")
    edit("        if view:\n            self.examined.add(None)", """        if view:
            self.examined.add((None, self.cart_mark()))""")
    assert src.count('self.examined.add(ident)') == 2
    src = src.replace('self.examined.add(ident)', 'self.examined.add((ident, self.cart_mark()))')
    edit('None not in self.examined', '(None, self.cart_mark()) not in self.examined')
    edit('self.examined.add(None)', 'self.examined.add((None, self.cart_mark()))')
    edit('ident not in self.examined', '(ident, self.cart_mark()) not in self.examined')
    edit("        if not named and len(lines) == 1:", r"""        event['plural'] = bool(re.search(r'\b(both|multiple|several|some|many|two|three|more|items|lines|listings|products|units)\b', text, re.I))
        if not named and len(lines) == 1:""")
    edit(r"if ident in event['stock'] and not re.search(r'\b(both|multiple|several|two)\b', event['notice'], re.I):",
         "if ident in event['stock'] and not event.get('plural'):")
    return src
