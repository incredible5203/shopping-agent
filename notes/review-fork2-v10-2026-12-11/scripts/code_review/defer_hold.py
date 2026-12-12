"""F11: approval replies that contain a DEFER_REPLY phrase but consent / leave the choice to the agent.
finish() with one approval step; the gate model asks 'May I place the order?' then reports done (no needs, no hold).
Usage: python3 -I defer_hold.py 8|10"""
import os, runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
def gate_reader(ep, shop):
    plain = ep.ask
    def reader(kind, prompt, *a, **k):
        if kind == 'gate':
            if shop.nmsg == 0:
                return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': 'approval', 'done': True, 'lines': [shop.nmsg]}], 'call': None, 'hold': '', 'needs': []}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader
hoods = [L('p-h1', 'Hoodies', 3500, {'color': 'black'})]
REPLIES = ["Let me think... yes, that is fine.", "I haven't decided, you pick.", "I need to check... no, go ahead.",
           "Yes. I'll get back to you if anything changes.", "Yes please, and thanks again!", "Pick any; I have no favourite there, truly."]
for model in (True, False):
    for limit in (1, 2):
        for r in REPLIES:
            ep, shop = C['episode'](m, client, hoods, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=9000, cart=[('p-h1', 1)], steps=16, process=C['APPROVAL'], replies=[r, 'Pick any; I have no favourite there, truly.'])
            ep.msg_limit = limit
            if model:
                gate_reader(ep, shop)
            try:
                ep.finish(); err = ''
            except Exception as e:
                err = repr(e)[:120]
            sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
            print(f"v{v} {'model' if model else 'no-model'} limit={limit} reply={r!r:52s} msgs={len(sent)} ended={C['bought'](shop) or (shop.ended[0] if shop.ended else None)} {err}")
