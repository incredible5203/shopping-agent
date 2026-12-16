"""Reconcile a refused price before asking the shopper about a new proposal."""


def patch(src: str) -> str:
    def edit(a, b):
        nonlocal src
        assert src.count(a) == 1, a
        src = src.replace(a, b)

    due = "sum(p['messages'] for p in self.process if p['when'] in ('order', 'end') and self.gate_due(p['when']))"
    edit('        due = ' + due, '        due = self.read_due()')
    edit('        reserve = 1 + ' + due, """        reserve = 1 + self.read_due()
        if self.price_approval():
            if max(1,reserve-1)>self.msg_limit-self.msg_used or self.model_room()<CALL_FLOOR+reserve:
                return ''
            reserve = max(3,reserve+1)""")
    edit('    def read_room(self):', """    def read_due(self):
        return """ + due + """

    def price_approval(self):
        return self.incidents and self.incidents[-1]['price'] and self.approval_due()

    def read_room(self):""")
    edit("                    if self.note_sold:\n                        self.find_sold()",
         """                    if self.price_approval() and self.checkout_risks() and self.read_room():
                        self.verify_cart()
                    if self.note_sold:
                        self.find_sold()""")
    edit('late = self.km_late_question()',
         "late = '; '.join(self.checkout_risks()) if self.price_approval() and self.msg_limit-self.msg_used<=max(1,self.read_due()) else self.km_late_question()")
    return src
