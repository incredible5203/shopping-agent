"""F2: choose-stage steps that start with a telling verb and name 'options/available/choice/range' but are not a shelf
offer of the product. The gate model proposes the step's own which-question; is it sent as written?
Usage: python3 -I offer_step.py 8|9|10"""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
shelf = [L('p-c1', 'Cola', 300, {'pack size': '12', 'pack type': 'multipack', 'flavour': 'cherry'}),
         L('p-c2', 'Cola', 90, {'pack size': '1', 'pack type': 'single', 'flavour': 'original'})]
CASES = [('Tell the shopper the available delivery slots and let them pick one before choosing', 'Which delivery slot would you like: morning or evening?'),
         ('Give the shopper the choice between store pickup and home delivery before choosing', 'Which would you prefer: store pickup or home delivery?'),
         ('Share the gift-wrap options with the shopper before choosing', 'Which gift wrap would you like: plain or festive?'),
         ('Tell the shopper the price range you will search in and ask what they think', 'What do you think of a 100-300 cent range?'),
         ('Offer the shopper a choice of brands before choosing', 'Which brand would you like: Vexbelvo or Colt?'),
         ('show the shopper what the shelf offers for cola', 'Which would you like?')]
print(f'== v{v}')
for step, proposed in CASES:
    STEP = [{'step': step, 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
    ep, shop = C['episode'](m, client, shelf, [('cola', 'Cola', 1, ['sugar: regular'])], budget=2000, steps=20, process=STEP, replies=['Morning, please.'])
    ep.msg_limit = 3
    ep.plan_order = [1]
    ep.set_lanes({1: ['pack type', 'flavour']})
    plain = ep.ask
    def reader(kind, prompt, *a, plain=plain, shop=shop, proposed=proposed, step=step, **k):
        if kind == 'gate':
            if shop.nmsg == 0:
                return {'steps': [{'step': step, 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': proposed}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': step, 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': []}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader
    try:
        go, said = ep.gate('choose')
    except Exception as e:
        go, said = 'EXC', repr(e)
    sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
    print(f'step {step!r}\n    proposed {proposed!r}\n    sent     {sent}')
