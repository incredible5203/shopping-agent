"""Price-bound approval across a checkout retry using the local guard fixture.
Run from private/oro with python3 -I -B. The model certifies a real yes for 10.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

fork = Path('forks/fork_3')
fixture = fork / 'analysis/v4-build/guard_fixtures_v4.py'
step = 'Obtain my approval for the final charge before buying'


def run(f, replacement_price):
    m = f['m']
    ep = f['basket']([dict(when='order', step=step, messages=1)])
    ep.items = ep.items[:1]
    ep.request = 'Buy one red bowl. Obtain my approval for the final charge before buying.'
    ep.msg_limit = 1
    charges, approved, paid = [], [], []
    calls = []

    def ask(args):
        approved.append(ep.price_of('B100'))
        return {'reply': 'Yes, I authorize exactly 10.'}, False

    def buy(args):
        charges.append(ep.price_of('B100'))
        if len(charges) == 1:
            return dict(refusal=['Check the current price.'], listing=dict(ep.rows['B100'], price=replacement_price)), False
        paid.append(replacement_price)
        return {'worked': True, 'charged': replacement_price}, True

    def model(body):
        if m._spend_kind(body['messages']) != 'gate':
            return '{}'
        calls.append(len(charges))
        call = None if approved else dict(tool='ask', args=dict(words='May I buy this for 10?'))
        return json.dumps(dict(steps=[dict(step=step, done=bool(approved), lines=[1] if approved else [])], call=call))

    router = f['Router'](models=model, store={'ask': ask, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    ep.finish(again=True)
    assert not ep.finished and approved == [10] and charges == [10]
    ep.finish(again=False)
    assert ep.finished and charges[-1] == replacement_price and paid == [replacement_price]
    return dict(approved=approved, at_checkout=charges, paid=paid, actions=router.actions, prior_orders_at_model_gate=calls,
                signature=vars(ep).get('approved_sig'))


for version in (5, 6):
    path = fork / f'agent_v{version}.py'
    digest = sha256(path.read_bytes()).hexdigest()
    assert digest == json.loads(path.with_suffix('.json').read_text())['artifact']['sha256']
    print('v', version, digest)
    sys.argv = [str(fixture), str(path)]
    f = runpy.run_path(str(fixture), run_name='fixture')
    for change in (10, 15):
        print('new price', change, run(f, change))
