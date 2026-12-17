"""Reserve outstanding messages and make one supported read for unresolved charges."""


def patch(src):
    def edit(old,new):
        nonlocal src
        assert src.count(old)==1, old
        src=src.replace(old,new)

    edit("""        talk = any((p['when'] == 'order' and p['messages'] > 0 for p in self.process))
        return (2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1) + len(self.unread_lines())""",
         """        return 1 + min(max(0,self.msg_limit-self.msg_used),self.read_due()) + len(self.unread_lines())""")
    edit("    def verify_cart(self):\n        reserve = 1 + self.read_due()", """    def bill_mark(self):
        return self.roles.get('cart_view'),self.cart_mark(),self.cart_at,self.invoice.get('rev')

    def missing_bill(self):
        return not self.incidents and self.invoice and not self.receipt() and self.cart_lines and not self.__dict__.get('cart_pending') and not self.veto()

    def verify_cart(self):
        missing = self.missing_bill()
        reserve = 1 + self.read_due()
        if missing:
            if reserve-1>self.msg_limit-self.msg_used or self.read_due() and self.model_room()<CALL_FLOOR+reserve:
                return ''
            reserve += 1""")
    edit("if self.finished or self.broke or not self.incidents or self.left() <= reserve:",
         "if self.finished or self.broke or not (missing or self.incidents) or self.left() <= reserve:")
    edit("        if due() and not self.rushed() and view in self.schemas and (None, self.cart_mark()) not in self.examined:\n            self.examined.add((None, self.cart_mark()))",
         """        mark = self.bill_mark() if missing else (None,self.cart_mark())
        if (missing or due()) and not self.rushed() and view in self.schemas and mark not in self.examined:
            self.examined.add(mark)""")
    edit("            self.read_bill(seen, view)", """            self.read_bill(seen, view)
            if view and self.missing_bill():
                self.examined.add(self.bill_mark())""")
    edit("    def gate(self, stage: str) -> tuple[bool, str]:", """    def gate(self, stage: str) -> tuple[bool, str]:
        if stage=='order' and self.approval_due() and self.missing_bill():
            self.verify_cart()
            if self.finished or self.missing_bill():
                return False,'Verify the amount payable before asking for approval.'""")
    edit("    def review_mark(self) -> str:", """    def cost_changes(self):
        limits = self.__dict__.get('amendments')
        parts = self.receipt().get('parts')
        return [sorted((limits or {}).items()),parts] if limits or parts else []

    def review_mark(self) -> str:""")
    edit("return _dump([sorted(self.needs_now()), self.budget] + (", "return _dump([sorted(self.needs_now()), self.budget] + self.cost_changes() + (")
    edit("mark = _dump([self.needs_now(), self.budget, sorted(self.gone)])",
         "mark = _dump([self.needs_now(), self.budget, sorted(self.gone)] + self.cost_changes())")
    return src
