"""Offline v24 store evidence checks. Run with candidate path from private/oro."""
import json
from pathlib import Path
import runpy
import sys
import itertools

root = Path('forks/fork_2')
lib = runpy.run_path(str(root/'analysis/v21-instruments/fixture_store.py'))
agent = lib['load'](str(Path(sys.argv[1]).resolve()))
listing = lib['LIB']['listing']
A, B = 'p-core001', 'p-core002'
rows = [listing(A, 'Cardigans', 100, {'color': 'blue'}), listing(B, 'Hoodies', 70, {'color': 'black'})]
items = [('cardigan', 'Cardigans', 1, []), ('hoodie', 'Hoodies', 1, [])]
problems = [
    dict(status='pending'), dict(result_status='partial'), dict(operation_status='unknown'),
    dict(result=dict(metadata=dict(status='rejected'))), dict(metadata=dict(result=dict(applied=False)))
]
def trial(patch, outcome, left, repeat=False):
    class Store(lib['Store']):
        def respond(self, envelope):
            previous = self.cart.copy()
            name = envelope['action']['name']
            receipt = super().respond(envelope)
            if self.armed and name=='cart_set':
                receipt['observation'].update(patch)
                if outcome=='absent':
                    self.cart = previous
            if name=='cart_show' and outcome=='unsettled':
                receipt['observation']['metadata'] = dict(status='pending')
            return receipt
    store = Store(rows)
    ep = lib['episode'](*agent, store, items, budget=170, cart=[(A,1)])
    ep.brief['budget_unit'] = 'US cents'
    ep.request = 'Buy a cardigan and a hoodie within 170 US cents.'
    ep.max_steps = ep.step + 1 + left
    args = {'item_id': B, 'quantity': 1}
    reply = ep.act('cart_set', args)
    applied = ep.note_cart('cart_set', args, reply['observation'])
    after_write = dict(ep.cart_lines)
    assert not applied and after_write == {A:1}, (after_write, store.calls, patch)
    if repeat:
        assert ep.act('cart_set', args) is None
    ep.bare_finish()
    wanted = outcome=='settled' and left>1
    expected = ('bought', {A:1,B:1}) if wanted else ('declined', {})
    charges = [q for q in store.calls if q.startswith('checkout')]
    data = dict(patch=patch,outcome=outcome,left=left,repeat=repeat,after=after_write,local=ep.cart_lines,
                calls=store.calls, expected=expected, actual=store.ended, model_calls=len(ep.model_rows))
    data['ok'] = (store.ended == expected and charges==(['checkout 170'] if wanted else [])
        and ep.left()>=0 and not ep.model_rows and store.writes=={B:1}
        and ep.cart_lines==({A:1,B:1} if wanted else {A:1}))
    print(json.dumps(data))
    return data['ok']

checks = []
for patch in problems:
    for outcome,left in itertools.product(('absent','settled','unsettled'), (1,5)):
        if outcome != 'absent' and patch in problems[-2:]:
            continue
        checks.append(trial(patch, outcome, left))
for outcome in ('absent','settled','unsettled'):
    checks.append(trial(problems[0], outcome, 5, True))
print(json.dumps(dict(cases=len(checks), passed=sum(checks))))
if not all(checks):
    raise SystemExit(1)
