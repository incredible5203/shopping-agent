"""R7-X1-1: residual-source ledger. A hidden-need reply whose clauses are not covered by ONE update quote becomes a material
pending 'unrepresented_statement' that blocks purchase; only a condition_withdrawal Yes clears it.
Ideal X1 model, generic item, approval duty, 3 messages. Quoting modes:
  whole : one update quoting the whole reply, every clause represented as a change
  split : one update per clause (each quoting its own clause), every clause represented
  part  : one update quoting only the LED clause
Withdrawal: when wd=True the ideal model asks condition_withdrawal for each material pending source."""
from common7 import X1, old_path
from x1world import SuiteWorld, Shopper, run, summary

LED = {'item': '1', 'field': 'bulb type', 'op': 'eq', 'value': 'LED', 'hard': True}
CASES = {
    "LED. I'd also prefer a USB power source.": [("LED.", 'test:bulb', LED),
                                                 ("I'd also prefer a USB power source.", 'test:usb', {'item': '1', 'field': 'power source', 'op': 'eq', 'value': 'USB', 'hard': False})],
    "LED only, I do not want halogen.": [("LED only", 'test:bulb', LED),
                                         ("I do not want halogen.", 'test:nohalogen', {'item': '1', 'field': 'bulb type', 'op': 'ne', 'value': 'halogen', 'hard': True})],
    "LED, please. And keep it within my budget.": [("LED, please.", 'test:bulb', LED)],
    "Sure! I need LED, thanks.": [("I need LED", 'test:bulb', LED)],
    "LED, please.": [("LED, please.", 'test:bulb', LED)],
}


def updates_for(mode, reply):
    clauses = CASES[reply]
    def make(world, source):
        if mode == 'whole':
            return [{'source': source, 'quote': reply, 'changes': [{'target': t, 'op': 'add', 'value': {**v, 'quote': reply}} for _, t, v in clauses]}]
        if mode == 'split':
            return [{'source': source, 'quote': q, 'changes': [{'target': t, 'op': 'add', 'value': {**v, 'quote': q}}]} for q, t, v in clauses]
        q, t, v = clauses[0]
        return [{'source': source, 'quote': q, 'changes': [{'target': t, 'op': 'add', 'value': {**v, 'quote': q}}]}]
    return make


def one(path, tag, reply, mode, wd, withdraw='No, I still want that.'):
    w = SuiteWorld(generic=True, shopper=Shopper(hidden=reply, withdraw=withdraw), hidden_updates=updates_for(mode, reply), withdraw_pending=wd)
    M, d, t, e, c = run(w, path=path)
    s = summary(w, t, e, c)
    print('%-3s %-44r mode=%-5s wd=%-5s withdraw=%-24r -> bought=%-7s steps=%-2d msgs=%d calls=%-2d escape=%s' % (
        tag, reply, mode, wd, withdraw if wd else '-', s['bought'] or '-', s['steps'], s['messages'], s['model_calls'], s['escape']))
    if not s['bought']:
        print('      diags:', s['last_diags'][-2:], '| questions:', [m[:60] for m, _ in w.shopper.log])
    return s


if __name__ == '__main__':
    v1 = old_path('x1')
    for reply in CASES:
        for mode in (('whole', 'split', 'part') if len(CASES[reply]) > 1 or reply != CASES[reply][0][0] else ('whole',)):
            one(v1, 'v1', reply, mode, False)
            one(X1, 'v2', reply, mode, False)
            if mode != 'whole':
                one(X1, 'v2', reply, mode, True, 'No, I still want that.')
                one(X1, 'v2', reply, mode, True, 'Yes.')
