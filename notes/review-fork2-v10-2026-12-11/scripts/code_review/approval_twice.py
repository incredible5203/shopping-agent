"""F10: the gate model asks for approval in words ORDER_ASK does not match; the reply grants it; the model then reports
the step done with no call. Does the code ask a second approval? Usage: python3 -I approval_twice.py 8|10"""
import runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
C = runpy.run_path(ROOT + '/notes/review-fork2-v5-2026-12-11/scripts/code/common.py', run_name='common')
L = C['L']
v = sys.argv[1]
m, client = C['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
hoods = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'fit': 'regular'})]
for text in ('Are you happy with the basket as it stands?', 'Do you approve these picks?', 'Is this cart OK with you?', 'May I finalise this for you?', 'May I place the order?'):
    for reply2 in ('Yes, that is fine.', 'No, I already said yes.'):
        ep, shop = C['episode'](m, client, hoods, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=9000, cart=[('p-h1', 1)], steps=16, process=C['APPROVAL'], replies=['Yes, go ahead.', reply2])
        ep.msg_limit = 3
        plain = ep.ask
        def reader(kind, prompt, *a, plain=plain, shop=shop, text=text, **k):
            if kind == 'gate':
                if shop.nmsg == 0:
                    return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': text}}, 'hold': '', 'needs': []}
                return {'steps': [{'step': C['APPROVAL'][0]['step'], 'done': True, 'lines': [len(ep.done_log)]}], 'call': None, 'hold': '', 'needs': []}
            return plain(kind, prompt, *a, **k)
        ep.ask = reader
        ep.finish()
        sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
        print(f"v{v} first={text!r:46s} 2nd reply={reply2!r:26s} msgs={len(sent)} ended={C['bought'](shop) or (shop.ended[0] if shop.ended else None)}")
        if len(sent) > 1: print('      second ask:', sent[1:])
