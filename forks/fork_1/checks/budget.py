"""Offline cases for reading the request with the strong model, proving lines before the finish, and never ordering a
partial basket.

The request is read by the strong model whatever the basket's size. When the loop ends with steps left, whatever
the reason, code reads the unread lines it holds and the best unread candidates, and swaps a held line for a better
standing candidate. At the code finish, a basket with an item that has no candidate ends without a purchase instead of
ordering the other items (every task scores 0 or 1).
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
    ep.gateway.ask_json = lambda prompt, models, max_tokens=1800: sent.append(list(models)) or {'roles': {'buy': 'b'}}
    ep.kit.role_fault = lambda roles: ''
    ep.plan()
    return sent[0] if sent else None


single = plan_models(38, 6000)
basket = plan_models(128, 8000)
results.append(('one item, 38 steps: the request is read by the strong model', bool(single) and single[0] == a.STRONG_MODEL, single))
results.append(('four items, 128 steps: the request is read by the strong model', bool(basket) and basket[0] == a.STRONG_MODEL, basket))


class L:
    def __init__(self, ident):
        self.ident, self.full = ident, False


def proving_episode(spent):
    ep = episode(60)
    ep.brief.items = [a.Item('dresser', 'Dressers', 1, [])]
    held, fresh, proven = L('p-1'), L('p-2'), L('p-3')
    ep.shelf.listings = {'p-1': held, 'p-2': fresh, 'p-3': proven}
    cart = {'p-1': 1}
    acts = []
    ep.gateway.spent = spent
    ep.checkout.lines = lambda: dict(cart)
    ep.item_of = lambda listing, variant=None: 1
    state = {'p-1': 'open', 'p-2': 'out', 'p-3': 'eligible'}
    ep.assessor.standing = lambda listing, index, variant=None: (state[listing.ident] if listing.full else 'open', [], [])
    ep.assessor.is_read = lambda listing: listing.full
    ep.candidates = lambda index: [fresh, held, proven]

    def read_many(idents, limit=99):
        acts.append(('read', list(idents)))
        for i in idents:
            ep.shelf.listings[i].full = True
        return 1 if idents else 0
    ep.read_many = read_many
    ep.uncart_line = lambda ident: acts.append(('uncart', ident)) or cart.pop(ident, None) or True
    ep.cart_line = lambda ident, units: acts.append(('cart', ident)) or cart.update({ident: units}) or True
    return ep, acts, cart


if hasattr(a.Episode, 'prove'):
    for spent, label in ((a.SPEND_CAP, 'the cap spent'), (0.0, 'budget left')):
        ep, acts, cart = proving_episode(spent)
        ep.prove()
        read = {i for x in acts if x[0] == 'read' for i in x[1]}
        results.append((f'loop ended with steps left ({label}): the held line and the unread candidates are read, then the proven one replaces the held line',
                        {'p-1', 'p-3'} <= read and ('uncart', 'p-1') in acts and ('cart', 'p-3') in acts and cart == {'p-3': 1}, list(acts)))
else:
    results.append(('loop ended with steps left: lines are proven before the finish', False, 'no proving pass'))

if hasattr(a.Episode, 'finish_need'):
    ep, acts, cart = proving_episode(0.0)
    ep.brief.items = [a.Item(n, n, 1, []) for n in ('a', 'b', 'c', 'd')]
    cart.update({f'p-x{k}': 1 for k in range(4)})
    ep.gateway.max_steps, ep.gateway.step = 128, 100
    rooms = []
    ep.read_best = lambda room: rooms.append(room) or 0
    ep.prove()
    results.append(('proving reads leave the steps to take every held line out, cart one line per item and check out',
                    bool(rooms) and ep.gateway.steps_left() - rooms[0] >= len(cart) + 4 + 1, (rooms, ep.gateway.steps_left(), len(cart))))
    ep, acts, cart = proving_episode(0.0)
    ep.gateway.started -= a.EPISODE_SECONDS
    results.append(('no proving reads once the episode is close to its time limit', ep.read_best(20) == 0 and not acts, list(acts)))
else:
    results.append(('proving reads keep the steps and time the finish needs', False, 'no finish reserve'))

ep = episode(60)
ep.brief.items = [a.Item('dresser', 'Dressers', 1, []), a.Item('nightstand', 'Nightstands', 1, [])]
ep.kit.roles = {'buy': 'checkout'}
dresser = L('p-9')
dresser.full = True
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
