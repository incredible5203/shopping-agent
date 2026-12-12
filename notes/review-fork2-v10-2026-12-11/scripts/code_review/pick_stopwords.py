"""F8: a no-preference reply to the shelf offer 'names' a listing through the stop words 'the' and 'for' in its title.
Choose step due, cart empty, code path (no gate model) and model path; the code's pick is the cheapest p-c2.
Usage: python3 -I pick_stopwords.py 8|10"""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
def lst(i, title, price, facts):
    d = L(i, 'Cola', price, facts); d['title'] = title; return d
shelf = [lst('p-c1', 'Vexbelvo Original Taste Pet Bottle - The Classic Refreshing Soft Drink Perfect for Every Occasion', 140, {'flavour': 'sugar free', 'pack type': 'single'}),
         lst('p-c2', 'Colt Zero Sugar Cola 330ml can', 90, {'flavour': 'sugar free', 'pack type': 'single'})]
SHOW = [{'step': 'show the shopper what the shelf offers for cola', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
for reply in ("Any of them will do for me, since I'm just here to tick the box.", "I've no real opinion there, so choose for the both of us.", 'I haven\'t a favourite there, so go ahead and choose.'):
    for model in (False, True):
        ep, shop = C['episode'](m, client, shelf, [('cola', 'Cola', 1, ['flavour: sugar free'])], budget=400, steps=20, process=SHOW, replies=[reply])
        ep.msg_limit = 3
        if model:
            plain = ep.ask
            def reader(kind, prompt, *a, plain=plain, shop=shop, **k):
                if kind == 'gate':
                    if shop.nmsg == 0:
                        return {'steps': [{'step': SHOW[0]['step'], 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'The shelf has two sugar free colas: Vexbelvo Original Taste Pet Bottle (140) and Colt Zero Sugar Cola 330ml can (90). Which would you like?'}}, 'hold': '', 'needs': []}
                    return {'steps': [{'step': SHOW[0]['step'], 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': []}
                return plain(kind, prompt, *a, **k)
            ep.ask = reader
        ok = ep.set_cart({'p-c2': 1}, 0)
        carted = {a[1]['item_id']: a[1]['quantity'] for a in shop.log if a[0] == 'cart_set'}
        print(f"v{v} {'model  ' if model else 'no-model'} reply={reply[:45]!r:48s} set_cart={ok} carted={carted} picks={[t for t in ep.trace if isinstance(t, dict) and t.get('kind','').startswith('shopper_pick')]}")
