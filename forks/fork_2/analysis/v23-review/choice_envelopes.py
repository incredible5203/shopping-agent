"""Check shopper replies and group substitutions. Run from private/oro with an optional source and --check."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

fork = Path('forks/fork_2')
lib = runpy.run_path(str(fork/'checks/v23_choice.py'))
fx = lib['F']
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', nargs='?', type=Path)
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
path = args.source or fork/'agent.py'
pin = hashlib.sha256(path.read_bytes()).hexdigest()
if args.source is None:
    assert pin=='3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9'
agent = fx['load'](str(path.resolve()))
print(json.dumps(dict(source=pin)))


results = []


def record(ep, store, expected, **details):
    wanted = ('bought', expected) if expected else ('declined', {})
    charges = [call for call in store.calls if call.startswith('checkout ')]
    target = sum(store.listings[i]['price'] * q for i, q in expected.items())
    good = store.ended == wanted and charges == ([f'checkout {target}'] if expected else [])
    good &= not ep.model_rows and ep.left() >= 0 and len(store.messages) <= ep.msg_limit
    if details.get('changed'):
        good &= len(store.messages) == 2 and 'p-c102' in store.messages[-1]
    elif details['group'] == 'delivery':
        good &= len(store.messages) == 1
    results.append(good)
    print(json.dumps(dict(**details, asked=store.messages, order=store.ended, expected=wanted,
                          charges=charges, ok=good)))


def execute(ep, store, plain, change=False):
    if plain:
        previous=store.respond
        def unwrapped(body):
            result=previous(body)
            if 'reply' in result.get('observation',{}):
                result['observation']=result['observation']['reply']
            return result
        store.respond=unwrapped
        fx['install'](agent[1],store)
    ep.offer_choices()
    if change:
        later=fx['LIB']['listing']('p-c102','Cardigans',190,{'color':'blue','material':'cotton'})
        store.listings[later['item_id']]=later
        ep.absorb({'results':[{k:v for k,v in later.items() if k!='attributes'}]})
        ep.absorb(later)
        store.listings['p-c101']['in_stock']=False
        ep.observe(ep.roles['open'],store.listings['p-c101'])
    ep.finish()
    if text == 'Yes.':
        expected = {} if change else {'p-c101': 1, 'p-h101': 1}
    else:
        expected = {} if text == 'No.' else {lib['BROWN' if text == 'Brown.' else 'BLUE']: 1}
    history = getattr(ep, 'prior_choices', [])
    parsed = history[0][2] if history and isinstance(history[0], (list, tuple)) and len(history[0]) > 2 else None
    record(ep, store, expected, group='delivery', plain=plain, changed=change, reply=text,
           parsed=parsed, choice=getattr(ep, 'chosen', None))


for plain in (False,True):
    for text in ('Blue.','Blue please.','Brown.','No.'):
        execute(*lib['episode'](agent,[text]),plain)
    for change in (False,True):
        text='Yes.'
        rows=[fx['LIB']['listing']('p-c101','Cardigans',240,{'color':'blue','material':'wool'}),
              fx['LIB']['listing']('p-h101','Hoodies',130,{'color':'black','material':'wool'})]
        store=fx['Store'](rows,replies=[text,'No.'])
        ep=fx['episode'](*agent,store,[('cardigan','Cardigans',1,[]),('hoodie','Hoodies',1,[])],
                         budget=1500,steps=15)
        step='Show me what the shelf offers before choosing.'
        ep.request='Buy a cardigan and a hoodie. '+step
        ep.brief['process']=[dict(when='choose',step=step,messages=1)]
        ep.read_process(ep.brief)
        ep.msg_limit=2
        ep.keep_messages()
        execute(ep,store,plain,change)

for first in ('prior', 'resolved'):
    for answer in ('Brown please.', 'No, not blue.', 'Cancel my order.'):
        ep, store = lib['episode'](agent, ['Blue please.', answer], limit=3)
        if first == 'prior':
            assert ep.send([(1, 'color', 'What color would you like?')], floor=1)
        else:
            assert ep.offer_choices()
        assert ep.send([(1, 'color', 'Any change to the color?')], floor=1)
        ep.finish()
        expected = {lib['BROWN']: 1} if answer == 'Brown please.' else {}
        record(ep, store, expected, group='correction', first=first, reply=answer)

for answer in ('Blue please.', 'The first one, please.', 'Blue is terrible.', 'Blue isn’t right.',
               'Blue is a color I dislike.', 'Maybe blue, please.', "I don't want blue."):
    ep, store = lib['episode'](agent, [answer])
    ep.finish()
    expected = {lib['BLUE']: 1} if answer == 'Blue please.' else {}
    if answer == 'The first one, please.':
        prompt = store.messages[0].lower()
        assert 'brown' in prompt and 'blue' in prompt
        key = 'BROWN' if prompt.index('brown') < prompt.index('blue') else 'BLUE'
        expected = {lib[key]: 1}
    record(ep, store, expected, group='meaning', reply=answer)

assert pin == hashlib.sha256(path.read_bytes()).hexdigest()
print(json.dumps(dict(cases=len(results), passed=sum(results))))
if args.check and not all(results):
    raise SystemExit(1)
