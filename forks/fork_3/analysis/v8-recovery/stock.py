"""Resolve store stock warnings independently of model-suggested identities."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == (2 if "self.note_read" in old or "self.unavailable.update" in old else 1), (old, src.count(old))
        src = src.replace(old, new, 1)

    edit('        self.incidents = []', '''        self.incidents = []
        self.depleted = set()''')
    edit("            event['stock'].update(lines)", "            self.stock_warning(event)")
    edit('    def checkout_risks(self):', r'''    def stock_warning(self, event):
        lines = set(event['lines'])
        text = event['notice']
        named = {i for i in lines if re.search(r'(?<!\w)' + re.escape(i) + r'(?!\w)', text)}
        if not named and len(lines) == 1:
            named = lines
        if named and not re.search('quantity|variant|insufficient|enough', text, re.I):
            self.depleted.update(named)
        else:
            event['stock'].update(named or lines)

    def fresh_evidence(self, name, seen):
        if not self.incidents or _failed(seen):
            return
        view = name == self.roles.get('cart_view')
        if view:
            rows = seen.get('lines', []) if isinstance(seen, dict) else []
            records = [(r.get('item_id'), r) for r in rows if isinstance(r, dict)]
        elif name == self.offer_tool():
            records = self.records_in(seen)
        else:
            return
        for ident, row in records:
            if not isinstance(ident, str) or ident not in self.rows:
                continue
            if self.stock_key and _v18_out_value(row.get(self.stock_key)):
                self.depleted.add(ident)
                for event in self.incidents:
                    if ident in event['stock'] and not re.search(r'\b(both|multiple|several|two)\b', event['notice'], re.I):
                        event['stock'].clear()

    def verify_cart(self):
        if self.finished or self.broke or not self.incidents or self.left() < 2:
            return ''
        def due():
            return [i for i in self.cart_ids() if i not in self.depleted and any(i in e['stock'] or i in e['price'] for e in self.incidents)]
        view = self.roles.get('cart_view')
        if due() and view in self.schemas and None not in self.examined:
            self.examined.add(None)
            bad = []
            args = _shape({}, self.schemas[view], 'args', bad)
            reply = self.act(view, args) if not bad else None
            if reply:
                self.cart_view = reply['observation']
                self.cart_seen_at = self.step
                self.settle_pending()
        for ident in due():
            if self.finished or self.broke or self.left() < 2 or self.rushed():
                break
            if ident in due() and ident not in self.examined:
                self.examined.add(ident)
                self.reread_offers([ident])
        return ''

    def checkout_risks(self):''')
    edit("        held = set(self.cart_ids())\n        out = []\n        for event", """        held = set(self.cart_ids())
        out = ['a held item sold out'] if held & self.depleted else []
        for event""")
    edit('                self.note_read(name, args, seen)', '''                self.fresh_evidence(name, seen)
                self.note_read(name, args, seen)''')
    edit('''                    if any((old.get(k) is True and v is False for k, v in node.items())):
                        self.unavailable.add(ident)
                    elif any((old.get(k) is False and v is True for k, v in node.items())):''', '''                    if self.stock_key and node.get(self.stock_key) is False:
                        self.unavailable.add(ident)
                    elif self.stock_key and old.get(self.stock_key) is False and node.get(self.stock_key) is True:''')
    edit('        return ident in self.unavailable or ident in self.gone', '        return ident in self.unavailable or ident in self.gone or ident in self.depleted')
    edit('        self.unavailable.update((g for g in gone if g in self.rows))', '''        if self.incidents and self.step == self.refused_at:
            event = self.incidents[-1]
            if gone or got.get('sold_out') is True:
                self.stock_warning(event)
            gone = [g for g in gone if g in self.depleted]
        self.unavailable.update((g for g in gone if g in self.rows))''')
    edit('    def find_sold(self) -> str:', '''    def find_sold(self) -> str:
        if self.incidents:
            return self.verify_cart()''')
    edit('def _v18_wrap_out(obj):\n    try:', '''def _v18_wrap_out(obj):
    try:
        if obj.incidents:
            obj.verify_cart()
            return [i for i in obj.cart_ids() if obj.sold_out(i) or _v18_page_out(obj, i)]''')
    edit('    def buy_repair(self, faults: list[str]) -> None:', '''    def buy_repair(self, faults: list[str]) -> None:
        self.verify_cart()''')
    return src
