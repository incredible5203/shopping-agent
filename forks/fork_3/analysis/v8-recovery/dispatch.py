"""Capture checkout state and refusal evidence at the shared boundary."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, (old, src.count(old))
        src = src.replace(old, new)

    src = src.replace('        self.refused_at = -1', '''        self.refused_at = -1
        self.incidents = []
        self.examined = set()''', 1)
    edit('    def buy_faults(self) -> list[str]:', r'''    def record_refusal(self, seen):
        self.refused_at = self.step
        notice = ' '.join(seen.get('refusal') or []) or _dump(seen)
        lines = self.attempt['lines']
        event = dict(self.attempt, step=self.step, notice=notice, stock=set(), price=set())
        self.incidents.append(event)
        if re.search(r'sold[ -]?out|out of stock|unavailable|(?:zero|none|0) left|last .+ bought|ran out|snapped up|no longer available', notice, re.I):
            event['stock'].update(lines)
        if re.search(r'(?:price|cost).{0,30}(?:up|down|chang|rose|risen|increas|decreas|mov|drop)|gone (?:up|down)|more expensive|reprice', notice, re.I):
            event['price'].update(lines)

    def checkout_risks(self):
        held = set(self.cart_ids())
        out = []
        for event in self.incidents:
            if held & event['stock']:
                out.append('verify which held listing sold out')
            if held & event['price']:
                out.append('verify the changed amount payable')
        return out

    def buy_faults(self) -> list[str]:''')
    edit('''    def buy_faults(self) -> list[str]:
        self.settle_pending()
        out: list[str] = []''','''    def buy_faults(self) -> list[str]:
        self.settle_pending()
        out = self.checkout_risks()''')
    edit('''            data = _store_call(self, _env, name, args)
            if data is not None:''','''            ordering = self.is_buy(name, args)
            if ordering:
                self.attempt = dict(lines={i: (self.held_units(i), self.price_of(i)) for i in self.cart_ids()}, mark=self.repair_mark(), approval=self.__dict__.get('approved_sig'))
            data = _store_call(self, _env, name, args)
            if data is not None:
                if ordering and not self.finished:
                    if data['observation'] == {'issue': 'nothing selected'}:
                        self.order_hold = _cart_sig(self)
                    elif 'error' not in data['observation'] or data['observation'].get('refusal'):
                        self.record_refusal(data['observation'])''')
    edit('if self.left() >= 2 and self.unread_lines() and', 'if self.left() >= 9 and not self.incidents and self.unread_lines() and')
    edit('                    reread = self.reread_offers()', "                    reread = self.reread_offers() if self.left() >= 9 and not self.incidents else ''")
    return src
