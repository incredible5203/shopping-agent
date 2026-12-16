"""Check discovery against actual checkout prices and reevaluate prior price vetoes.
Run from private/oro. Only the pinned local candidate and the I9 fixture run.
"""
import hashlib
from pathlib import Path
import runpy
import subprocess
import tempfile

checks = runpy.run_path('forks/fork_2/checks/v22_review_correction.py')
fixture = checks['FIXTURE']
listing = fixture['LIB']['listing']
held, other = checks['COAT'], checks['OTHER']


def discovery(module, client, listed, transaction):
    facts = {'material': 'wool', 'color': 'blue'}
    current = dict(listing(held, 'Cardigans', 90, facts), title='Wool cardigan')
    rival = dict(listing(other, 'Cardigans', 120, facts), title='Blue wool cardigan')
    ep, store, prompts = checks['make_episode'](
        module, client, [current, rival], [('cardigan', 'Cardigans', 1, ['material: wool'])], [(held, 1)],
        {'ok': True})
    ep.request = 'Buy the cheapest wool cardigan.'
    ep.items[0].pick = ep.brief['pick'] = 'cheapest'
    store.events.append(('price', held, transaction))
    assert ep.act(ep.roles['buy'], {}) and not ep.finished
    original = store.respond

    def stale_offer(body):
        reply = original(body)
        if body['action']['name'] == 'open_item':
            reply['observation'] = dict(reply['observation'], price=listed)
        return reply

    store.respond = stale_offer
    ep.act(ep.roles['cart_view'], {})
    reread = ep.act(ep.roles['open'], {'item_id': held})
    ep.observe(ep.roles['open'], reread['observation'])
    lines = owners = {held: 1}
    candidates = ep.review_alternatives(lines, owners, [other])
    assert other in candidates
    result = ep.review_objective(lines, owners, [other], candidates, True)
    ep.check_cart()
    assert len(prompts) == 1
    visible = other in prompts[0].partition('OTHER LISTINGS THAT COULD CHANGE THE VERDICT')[2]
    print('catalog', listed, 'transaction quote', transaction, 'rival', 120, 'shown', visible,
          'objective', result['state'], 'store', store.calls)
    assert ep.price_of(held) == listed and ep.line_payment(held, lines)[0] == transaction
    assert not ep.checkout_quote_pending and ep.checkout_quote_checked is not None
    # Current behavior only. Discovery should follow the evidenced transaction price.
    assert visible == (listed > 120)
    assert (result['state'] == 'confirmed') == (transaction > 120)


def veto(module, client, first, second, color):
    facts = {'material': 'wool', 'color': color}
    current = dict(listing(held, 'Cardigans', 90, facts), title='Wool cardigan')
    cap = 'price: at most 120'
    complaints = [f'{held} has an excessive price.']
    about = [cap]
    if color == 'brown':
        complaints.append(f'{held} has brown color, not blue.')
        about.append('color: blue')
    ep, store, prompts = checks['make_episode'](
        module, client, [current], [('cardigan', 'Cardigans', 1, ['color: blue', cap])], [(held, 1)],
        {'ok': False, 'problems': complaints, 'about': about, 'better': []})
    ep.request = 'Buy one blue cardigan for at most 120.'
    store.events.append(('price', held, first))
    assert ep.act(ep.roles['buy'], {}) and not ep.finished
    ep.act(ep.roles['cart_view'], {})
    ep.check_cart()
    old = ep.check_key([held])
    r = next(x for x in ep.trace if x['kind'] == 'review_reconciled')
    store.listings[held]['price'] = second
    ep.act(ep.roles['cart_view'], {})
    ep.check_cart()
    lines = {held: 1}
    new = ep.check_key([held])
    price = ep.review_price(held, 1, cap, lines, True)
    reason = ep.purchase_hold()
    ordered = checks['checkout'](ep, store, 'act')
    assert old == new and len(prompts) == 1 and not ep.checkout_quote_pending
    assert price['state'] == ('confirmed' if second > 120 else 'refuted')
    # The 150-to-100 blue case documents a stale hold. The next build must allow it.
    assert ordered == (color == 'blue' and max(first, second) <= 120)
    print(first, second, color, 'first veto', r['veto'], 'same key', old == new, 'judge calls', len(prompts),
          'current price', price['state'], 'block', reason, 'ordered', ordered, store.calls)


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / 'agent.py'
    source = subprocess.check_output(['git', 'show', '97b8f55bf:forks/fork_2/agent.py'])
    assert hashlib.sha256(source).hexdigest() == '59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e'
    path.write_bytes(source)
    for listed, transaction in [(100, 100), (100, 150), (150, 150), (150, 100)]:
        discovery(*fixture['load'](str(path)), listed, transaction)
    for first, second, color in [(100, 100, 'blue'), (150, 150, 'blue'), (150, 100, 'blue'),
                                 (100, 150, 'blue'), (150, 100, 'brown'), (100, 100, 'brown')]:
        veto(*fixture['load'](str(path)), first, second, color)
