# /work/_tensor/oro/private/oro/forks/fork_2/agent_v9.py:13069-13134
    @_part
    def finish(self, again: bool=False) -> str:
        if self.finished or self.broke or self.left() <= 0:
            return ''
        buy, refuse = (self.roles.get('buy'), self.roles.get('refuse'))
        fresh, holding = self.cart_holding(True)
        whole = self.whole_cart(holding, True)
        if self.finished or self.left() <= 0:
            return ''
        if whole and holding:
            _, stuck, _ = self.swap_ruled(1, loose=True)
            if stuck:
                self.trace.append({'kind': 'ruled_finish', 'lines': stuck})
                whole = False
            if self.finished or self.left() <= 0:
                return ''
        if whole and buy and (holding or (self.cart_touched and (not fresh) and (self.left() >= self.limits.blind_buy_steps))):
            faults: list[str] = []
            args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
            if not faults:
                go = True
                if self.left() >= self.limits.gate_steps:
                    go, said = self.gate('order')
                    if not go:
                        self.trace.append({'kind': 'forced_buy_held', 'again': again, 'said': said[:300]})
                        if again and (not self.finished) and (self.left() > 0):
                            return "the shopper's reply held the order: " + said
                        stuck = self.ruled_lines(read=True)
                        verdict = '' if stuck or self.refusal_stands() else self.check_cart()
                        if stuck or verdict:
                            self.trace.append({'kind': 'amended_ruled', 'lines': [line for line, _, _ in stuck], 'check': verdict[:200]})
                        go = not self.refusal_stands() and (not stuck) and (not verdict)
                elif self.refusal_stands():
                    go = False
                    self.trace.append({'kind': 'refusal_stands', 'reply': self.refusal_stands()[:160]})
                if go and holding:
                    found = self.basket_faults()
                    if found and self.mend_quantities(found):
                        found = self.basket_faults()
                    if found and (not self.finished) and self.rebuild_cart():
                        found = self.basket_faults()
                    if found:
                        go = False
                        self.trace.append({'kind': 'basket_invalid', 'where': 'finish', 'faults': found[:4]})
                if self.finished or self.left() <= 0:
                    return ''
                reply = self.act(buy, args) if go else None
                if go:
                    self.trace.append({'kind': 'forced_buy', 'reply': _clip(reply, 200)})
                if self.finished or self.left() <= 0:
                    return ''
                if reply is not None and again:
                    self.buys += 1
                    self.refused_at = self.step
                    self.observe(buy, reply.get('observation'))
                    return 'the checkout was refused: ' + self.show(reply.get('observation'))
                if reply is not None:
                    self.buys += 1
                    self.observe(buy, reply.get('observation'))
                    if self.rebuild_cart() and (not self.finished) and (self.left() > 0):
                        last = self.act(buy, args)
                        self.trace.append({'kind': 'rebuilt_buy', 'reply': _clip(last, 200)})
                    if self.finished or self.left() <= 0:
                        return ''
        if self.order_proven('finish'):
            return ''
        return self.decline_now(refuse)
