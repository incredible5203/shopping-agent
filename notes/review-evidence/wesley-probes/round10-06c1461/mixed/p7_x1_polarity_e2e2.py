"""R7-X1-2b end to end: a negated withdrawal ("Don't drop the black requirement.") misread by the model as
withdraw test:colour. v1's general don't/never guard refused it; v2 removed don't/never from that guard and applies it.
The ideal model then follows the agent's goals (colour no longer required) and picks the cheapest eligible LED lamp.
Suite world, generic item, no approval duty (suite-160 shape without 'check with me')."""
from common7 import X1, old_path
from x1world import SuiteWorld, Shopper, run, summary

REPLY = "LED, please. And don't drop the black requirement."


class W(SuiteWorld):
    def updates(self, snapshot):
        # one update quoting the whole reply (so the v2 residual ledger is satisfied), two changes
        tests = (snapshot.get('goals') or {}).get('tests', {})
        if self.asked_bulb and 'bulb' not in tests:
            return [{'source': 's%d' % self.asked_bulb, 'quote': REPLY, 'changes': [
                {'target': 'test:bulb', 'op': 'add', 'value': {'item': '1', 'field': 'bulb type', 'op': 'eq', 'value': 'LED', 'hard': True, 'quote': REPLY}},
                {'target': 'test:colour', 'op': 'withdraw'}]}]
        return []
    def eligible(self, budget):
        goals = getattr(self, '_goals', {}) or {}
        need_black = 'colour' in (goals.get('tests') or {}) and not self.asked_bulb  # the (misreading) model believes colour was withdrawn
        out = []
        for pid in self.views:
            row = self.rows[pid]
            if need_black and row['attributes'].get('colour') != 'black':
                continue
            if 'desk lamp' not in row['title'].casefold() or row['attributes'].get('bulb type') != 'LED':
                continue
            if row['stock'] == 'Out of stock' or row['price'] > budget:
                continue
            out.append(pid)
        return sorted(out, key=lambda p: self.rows[p]['price'])
    def choose(self, snapshot):
        self._goals = snapshot.get('goals')
        if self.asked_bulb and 'L03' not in self.views:
            return {'tool': 'view_product', 'args': {'product_id': 'L03'}}
        return super().choose(snapshot)


for path, tag in ((old_path('x1'), 'v1'), (X1, 'v2')):
    w = W(generic=True, approval=False, shopper=Shopper(hidden=REPLY), hidden_quote='LED, please.')
    M, d, t, e, c = run(w, path=path)
    s = summary(w, t, e, c)
    print('%s reply=%r -> bought=%s steps=%d msgs=%d calls=%d escape=%s' % (tag, REPLY, s['bought'] or '-', s['steps'], s['messages'], s['model_calls'], s['escape']))
    print('     actions:', s['actions'])
    print('     diags:', s['last_diags'])
