"""Offline cases for spending one episode's spend cap where the basket needs it, and for ending when it is spent.

The request reading (plan) uses the strong model only when its expected cost (the prompt size at the strong model's
median cost per character) and a loop room for every step left fit under the cap; otherwise the light models read it.
When the cap is spent with steps left, a code-only pass reads unread candidates of an item whose cart line is not
proven, and swaps the line for a proven candidate when one appears. At the code finish, a basket with an item that has
no candidate ends without a purchase instead of ordering the other items (every task scores 0 or 1).
Usage: python3 -I checks/budget.py AGENT_PATH
"""
import sys
sys.path.insert(0, __import__('os').path.dirname(__file__)); from _load import load

a = load(sys.argv[1])
results = []


def episode(steps):
    ep = a.Episode({'environment': {'policy_view': {'query': 'A dresser and a nightstand.', 'tools': [], 'max_steps': steps}}})
    ep.gateway.no_credit = False
    return ep


def plan_models(steps, request_chars):
    ep = episode(steps)
    ep.brief.request = 'x' * request_chars
    sent = []
    ep.gateway.ask_json = lambda prompt, models, max_tokens=1800: sent.append(list(models)) or {}
    ep.plan()
    return sent[0] if sent else None


single = plan_models(38, 6000)
basket = plan_models(128, 8000)
results.append(('one item, 38 steps: the request is read by the strong model', bool(single) and single[0] == a.STRONG_MODEL, single))
results.append(('four items, 128 steps: the request is read by the light models', bool(basket) and a.STRONG_MODEL not in basket, basket))


class L:
    def __init__(self, ident):
        self.ident, self.full = ident, True


if hasattr(a.Episode, 'budget_pass'):
    ep = episode(60)
    ep.brief.items = [a.Item('dresser', 'Dressers', 1, [])]
    held, fresh, proven = L('p-1'), L('p-2'), L('p-3')
    ep.shelf.listings = {'p-1': held, 'p-2': fresh, 'p-3': proven}
    cart = {'p-1': 1}
    acts = []
    ep.gateway.spent = a.SPEND_CAP
    ep.checkout.lines = lambda: dict(cart)
    ep.item_of = lambda listing, variant=None: 1
    state = {'p-1': 'open', 'p-2': 'open', 'p-3': 'eligible'}
    read = set()
    ep.assessor.standing = lambda listing, index, variant=None: (state[listing.ident] if listing.ident in read or listing.ident == 'p-1' else 'open', [], [])
    ep.assessor.is_read = lambda listing: listing.ident in read or listing.ident == 'p-1'
    ep.candidates = lambda index: [held, fresh, proven]
    ep.read_many = lambda idents, limit=99: acts.append(('read', list(idents))) or read.update(idents) or len(idents)
    ep.best_candidate = lambda index: next((l for l in (proven, fresh, held) if ep.assessor.standing(l, index)[0] == 'eligible'), held)
    ep.uncart_line = lambda ident: acts.append(('uncart', ident)) or cart.pop(ident, None) or True
    ep.cart_line = lambda ident, units: acts.append(('cart', ident)) or cart.update({ident: units}) or True
    ep.budget_pass()
    results.append(('with the cap spent and steps left, unread candidates are read and the open line is swapped for the proven one',
                    ('read', ['p-2', 'p-3']) in acts and ('uncart', 'p-1') in acts and ('cart', 'p-3') in acts and cart == {'p-3': 1}, list(acts)))

    ep = episode(60)
    ep.brief.items = [a.Item('dresser', 'Dressers', 1, [])]
    ep.gateway.spent = 0.0
    acts.clear()
    ep.read_many = lambda idents, limit=99: acts.append(('read', list(idents))) or 0
    ep.budget_pass()
    results.append(('with budget left, the pass does nothing', acts == [], list(acts)))
else:
    results.append(('with the cap spent and steps left, unread candidates are read and the open line is swapped for the proven one', False, 'no budget pass'))
    results.append(('with budget left, the pass does nothing', False, 'no budget pass'))

ep = episode(60)
ep.brief.items = [a.Item('dresser', 'Dressers', 1, []), a.Item('nightstand', 'Nightstands', 1, [])]
ep.kit.roles = {'buy': 'checkout'}
dresser = L('p-9')
ep.best_candidate = lambda index: dresser if index == 1 else None
ep.cover = lambda index, room: 0
ep.interviewer.done = True
bought = []
ep.step = lambda tool, args: bought.append(tool) or {}
ep.read_many = lambda idents, limit=99: 0
ep.assessor.is_read = lambda listing: True
ep.checkout.direct_buy = lambda: False
ep.checkout.lines = lambda: {}
ep.cart_line = lambda ident, units: bought.append(('cart', ident)) or True
ep.uncart_line = lambda ident: True
done = ep.terminal_act()
results.append(('an item with no candidate: no partial order, the code finish does not buy', done is False and 'checkout' not in bought and ('cart', 'p-9') not in bought, (done, bought)))

for name, good, detail in results:
    print('ok ' if good else 'BAD', name, '|', str(detail)[:160])
print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))
