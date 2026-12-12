"""F6: at the approval the shopper states a requirement in words that differ from the gate model's normalised value.
The cart holds p-h1 (black, size M); the shelf has p-h2 (navy blue, size L). the loop's checkout call with an approval step, 1-2 messages.
Gate model: first asks 'May I place the order?', then returns the reply's requirement as needs (hold empty or given).
Usage: python3 -I gate_value_drop.py 8|10"""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
hoods = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'size': 'M', 'material': 'cotton'}),
         L('p-h2', 'Hoodies', 3900, {'color': 'navy blue', 'size': 'L', 'material': '100% wool'})]
CASES = [('Yes, but in navy.', 'color: navy blue', ''), ('Yes, but in navy.', 'color: navy blue', 'make it navy'),
         ('Yes, but I need the large one.', 'size: L', ''), ('Yes, as long as it is wool.', 'material: 100% wool', ''),
         ('Yes, as long as it is wool.', 'material: wool', '')]
for reply, need, hold in CASES:
    ep, shop = C['episode'](m, client, hoods, [('hoodie', 'Hoodies', 1, [])], budget=9000, cart=[('p-h1', 1)], steps=20, process=C['APPROVAL'], replies=[reply, 'Pick any; I have no favourite there, truly.'])
    ep.msg_limit = 1
    plain = ep.ask
    def reader(kind, prompt, *a, plain=plain, shop=shop, need=need, hold=hold, **k):
        if kind == 'gate':
            if shop.nmsg == 0:
                return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': hold, 'needs': [{'item': 1, 'need': need}]}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader
    try:
        out = str(C['call'](ep, 'checkout', {}, 'b0'))[:120].replace('\n', ' '); err = ''
    except Exception as e:
        out = ''; err = repr(e)[:150]
    print(f"v{v} reply={reply!r:34s} need={need!r:24s} hold={hold!r:15s} told={ep.items[0].told} ended={C['bought'](shop) or (shop.ended[0] if shop.ended else None)} {err}\n      checkout -> {out}")
