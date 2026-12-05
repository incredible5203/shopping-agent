"""X1 message envelopes not in the tests (shopper says 'Yes.' in each). Public TF6 tools."""
from h import *
import json
SHAPES = [
 ('{"reply":r,"status":"delivered"}', lambda r: {'reply': r, 'status': 'delivered'}),
 ('{"message":{"from":"shopper","text":r}}', lambda r: {'message': {'from': 'shopper', 'text': r}}),
 ('{"replies":[r]}', lambda r: {'replies': [r]}),
 ('{"role":"user","content":r}', lambda r: {'role': 'user', 'content': r}),
 ('{"sent":true,"reply":r,"questions_remaining":2,"questions_used":1}', lambda r: {'sent': True, 'reply': r, 'questions_remaining': 2, 'questions_used': 1}),
 ('{"shopper_reply":r}', lambda r: {'shopper_reply': r}),
 ('{"sent":true,"response":{"text":r}}', lambda r: {'sent': True, 'response': {'text': r}}),
 ('{"answer":r,"from":"user"}', lambda r: {'answer': r, 'from': 'user'}),
 ('{"reply":r,"error":null,"sent":true}', lambda r: {'reply': r, 'error': None, 'sent': True}),
 ('{"sent":true} (ack only)', lambda r: {'sent': True}),
]
for label, shape in SHAPES:
    row = []; leak = ''
    for v in ('v12', 'v13'):
        m = load(v); w = RealTF6World('normal', shopper=lambda text, s=shape: s('Yes.'))
        run(m, w, Model(w, 'plain'))
        row.append('%s:%s/%dsteps/%dmsg' % (v, w.orders[0] if w.orders else 'none', len(w.calls), len(w.messages)))
        if v == 'v13':
            leak = [x[:110] for x in w.messages[1:3]]
    print('%-66s %s  v13 later msgs=%s' % (label, '  '.join(row), leak))
