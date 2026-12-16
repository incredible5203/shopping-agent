"""Fit verified repairs, mandatory duties and ending attempts to the remaining steps."""


def patch(src):
    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, (old, src.count(old))
        src = src.replace(old, new)

    edit('        if calls is None or len(calls) + 1 + order_msg + 1 + end_msg > obj.left():', '''        reserve = 0 if obj.incidents and not end_msg else 1 + end_msg
        if calls is None or len(calls) + 1 + order_msg + reserve > obj.left():''')
    edit('''            go, said = self.gate('order')
            if said:
                replies.append(said)''', '''            if self.incidents and (self.checkout_risks() or self.left() < 1):
                break
            go, said = self.gate('order')
            if said:
                replies.append(said)''')
    edit('''        cart, buy = (self.roles.get('cart'), self.roles.get('buy'))
        done = []
        for args in calls:
            faults: list[str] = []''', '''        cart, buy = (self.roles.get('cart'), self.roles.get('buy'))
        done = []
        for args in calls:
            if self.incidents and (self.left() <= len(calls) - len(done) or self.clock() >= TASK_SECONDS - 1):
                return ''
            faults: list[str] = []''')
    edit('''                    self.observe(refuse, reply.get('observation'))
                    v21_said = _v21_refused_note(self, reply.get('observation'), v21_before, not again)''', '''                    self.absorb(reply.get('observation'))
                    v21_said = _v21_refused_note(self, reply.get('observation'), v21_before, not again)
                    if not again and not self.finished and self.left() and self.version == v21_before and not self.gate_due('end'):
                        self.act(refuse, args)''')
    edit('''        if self.finished or self.broke or not self.incidents or self.left() < 2:
            return ''\n''', """        reserve = 1 + int(any(p['when'] == 'end' and p['messages'] for p in self.process))
        if self.finished or self.broke or not self.incidents or self.left() <= reserve:
            return ''
""")
    edit('            if self.finished or self.broke or self.left() < 2 or self.rushed():', '            if self.finished or self.broke or self.left() <= reserve or self.rushed():')
    edit("        for event in self.incidents:\n            if held & event['stock']:", """        if len(self.incidents) > 1 and self.repair_mark() == self.incidents[-1]['mark']:
            out.append('the repeated checkout failed without a verified change')
        for event in self.incidents:
            if held & event['stock']:""")
    edit("        text = event['notice']", """        text = ' '.join(s for s in re.split(r'[.!?;]', event['notice']) if re.search('sold|stock|unavailable|left|bought|ran out|snapped up|no longer available', s, re.I))""")
    return src
