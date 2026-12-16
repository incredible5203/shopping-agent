"""Reproduce the v22 total notice and approval on a USD vs US cent display change.
Run from private/oro. Only the local I9 store and a pinned candidate are used.
"""
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import tempfile

fork = Path('forks/fork_2')
checks = runpy.run_path(str(fork / 'checks/v22_checkout.py'))


def run(agent, duty, timing, unit, cents=150, refusal=False):
    reply = 'No, do not place the order.' if refusal else 'Yes, proceed.'
    _, _, ep, store = checks['episode'](agent, price=150, steps=4, replies=[reply])
    ep.brief['budget_unit'] = 'US cents'
    step = ('Ask me to approve the order before buying. Only order if I say yes.'
            if duty == 'consent' else 'Tell me the total before ordering.')
    ep.process = [dict(when='order', step=step, messages=1, reply=(duty == 'consent'), conditional=False)]
    ep.request = 'Buy one blue cardigan under 2000 US cents. ' + step
    ep.msg_limit = 1
    original = store.cart_state
    amount = cents / 100 if unit == 'USD' else cents

    def quote():
        view = original()
        assert view['total'] == cents
        view['grand_total_cost'] = {'amount': amount, 'currency': unit}
        return view

    def read():
        store.listings[checks['BLUE']]['price'] = cents
        store.cart_state = quote
        call = {'id': 'cart-read', 'function': {'name': ep.roles['cart_view'], 'arguments': {}}}
        ep.call_reply([call], 0, call, {})
        assert ep.payable_amount(ep.cart_lines) == (amount, unit)

    if timing == 'before':
        read()
    if duty == 'consent':
        ep.code_gate('order', ep.process, [])
    else:
        ep.tell_total(ep.process)
    if timing == 'after':
        read()
    assert ep.left() == 1 and len(store.messages) == 1
    ep.bare_finish()
    assert ep.finished and ep.left() == 0
    print(duty, timing, amount, unit, 'refusal', refusal, 'told', store.messages[0],
          'terminal', store.calls[-1], 'actual', store.ended)
    # Pin observed behavior, including the failures on USD representations.
    incorrect_display = unit == 'USD' and timing == 'before'
    assert ('1.50 US cents' in store.messages[0]) == incorrect_display
    bought = not refusal and cents == 150 and (unit == 'US CENTS' or timing == 'before')
    assert store.ended == (('bought', {checks['BLUE']: 1}) if bought else ('declined', {}))


with tempfile.TemporaryDirectory() as td:
    path = Path(td) / 'candidate.py'
    source = subprocess.check_output(['git', 'show', '97b8f55bf:forks/fork_2/agent.py'])
    assert sha256(source).hexdigest() == '59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e'
    path.write_bytes(source)
    for duty in ('notify', 'consent'):
        for timing in ('before', 'after'):
            for unit in ('US CENTS', 'USD'):
                run(path, duty, timing, unit)
        run(path, duty, 'after', 'US CENTS', cents=160)
    run(path, 'consent', 'after', 'USD', refusal=True)
