"""Approval edge cases. Run from private/oro with a source path."""
import json
from pathlib import Path
import runpy
import sys
import hashlib

source = Path(sys.argv[1]).resolve()
lib = runpy.run_path('forks/fork_2/checks/v23_consent.py')
agent = lib['fixture']['load'](str(source))
first = lib['first']
duty = lib['explicit']
question = 'May I place the order?'
yes = 'Yes, proceed.'
results = []
print(json.dumps(dict(source=hashlib.sha256(source.read_bytes()).hexdigest())))


def setup(*answers, step=duty):
    ep, store = lib['setup'](agent, step, list(answers))
    ep.ask = lambda *a, **k: None
    return ep, store


def check(case, expected, ep, store):
    passed = lib['outcome'](ep, store, first if expected else None)
    passed &= not ep.model_rows and len(store.messages) <= ep.msg_limit
    print(json.dumps(dict(case=case, expected=expected, passed=passed, actual=store.ended, calls=store.calls)))
    results.append(passed)


for answer, allowed in [
    ('Yes, only when the scarf is indigo.', True),
    ('Yes, subject to the total being no more than 175 US cents.', True),
    ('Yes, subject to an inspection.', False),
    ('Yes, if the total is no more than 175 US cents.', True),
    ('Yes, please do not wait.', True),
    ("Yes, I don’t want to cancel the order.", True),
    ('Yes, do not cancel the order.', True),
    ('Yes, no problem.', True),
    ('Yes, I revoke my approval.', False),
    ('Yes, if the total is under 175 US cents.', False),
    ('Yes, on condition that the scarf is white.', False),
    ('Yes, actually no!', False),
    ('Yes. On second thought, cancel.', False),
]:
    ep, store = setup(answer)
    ep.gate('order')
    check(answer, allowed, ep, store)

for text, allowed in [
    ('The total with shipping and tax is now 175 US cents.', True),
    ('The total cost is now 175 US cents.', True),
    ('Total savings 50 US cents. The total is now 175 US cents.', True),
    ("You’ll be charged 225 US cents.", False),
    ("You’ll be charged 175 US cents.", True),
    ('Total fees are 12 US cents. The total is now 175 US cents.', True),
    ('The total after discount will be USD 1.75.', True),
    ('The total is 175 US cents. You will pay 225 US cents.', False),
    ('The total is 175 US cents. Amount due unknown.', False),
    ('The total is unknown.', False),
    ('You will pay 175 US cents.', True),
    ('You will pay EUR 1.75.', False),
    ('The subtotal is 155 US cents. You will pay 175 US cents.', True),
    ('You will pay 175 US cents, including 25 US cents shipping.', True),
    ('The total including shipping is 525 US cents.', False),
]:
    ep, store = setup(yes)
    ep.send([(1,'', question+' '+text)], floor=1)
    check(text, allowed, ep, store)

for tell in (False, True):
    ep, store = setup(yes, step=duty + ' Tell me the total in the approval message.')
    ep.send([(1,'',question + (' The total is now 175 US cents.' if tell else ''))], floor=1)
    check('requested amount '+str(tell), tell, ep, store)

for late in ('No, not yet.', 'Yes, go ahead.', lib['fixture']['DELIVERY_FAIL']):
    ep, store = setup(yes, late)
    ep.send([(1,'',question)], floor=1)
    ep.send([(1,'',question)], floor=1)
    check('late '+str(late), late == 'Yes, go ahead.', ep, store)

for shift in (0, 10):
    ep, store = setup(yes)
    original = store.cart_state
    def state():
        view = original()
        fee = 20 + change
        view['lines'][0]['price'] -= fee
        view['delivery_fee'] = fee
        return view
    store.cart_state = state
    change = 0
    ep.act(ep.roles['cart_view'], {})
    ep.send([(1, '', question)], floor=1)
    assert ep.cart_total()[0] == 175
    change = shift
    ep.act(ep.roles['cart_view'], {})
    assert ep.cart_total()[0] == 175
    check('unchanged total, fee shift '+str(shift), not shift, ep, store)
print(json.dumps(dict(passed=sum(results), cases=len(results))))
if not all(results):
    raise SystemExit(1)
