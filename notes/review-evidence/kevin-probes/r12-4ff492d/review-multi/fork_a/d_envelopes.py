"""D. Message observation envelopes beyond the three tested. Approval duty, one product, the shopper says Yes.
The scripted model is honest: whatever envelope it is shown, it reads the shopper text 'Yes.' (approve)."""
from common import *
from test_multi_r2_remediation import contract as approval_contract  # QUERY w/o message limit

Q = 'Buy one widget within 100 credits. Ask for my approval before buying.'
SHAPES = {
    'plain "Yes."': lambda: 'Yes.',
    '{"reply"}': lambda: {'reply': 'Yes.'},
    '{"reply","sent","timestamp"}': lambda: {'reply': 'Yes.', 'sent': True, 'timestamp': '2026-12-05T10:00:00Z'},
    '{"message":{"role","content"}}': lambda: {'message': {'role': 'shopper', 'content': 'Yes.'}},
    '{"content"}': lambda: {'content': 'Yes.'},
    '{"sent","reply","questions_remaining":"2"}': lambda: {'sent': True, 'reply': 'Yes.', 'questions_remaining': '2'},
    '{"reply","from":"user"}': lambda: {'reply': 'Yes.', 'from': 'user'},
    '{"reply","from":"customer"}': lambda: {'reply': 'Yes.', 'from': 'customer'},
    '{"status":"delivered","reply"}': lambda: {'status': 'delivered', 'reply': 'Yes.'},
    '{"sent":true} alone': lambda: {'sent': True},
    '{"response","sent"}': lambda: {'response': 'Yes.', 'sent': True},
    '{"reply","questions_remaining":0}': lambda: {'reply': 'Yes.', 'questions_remaining': 0},
    '{"ok":true,"reply"}': lambda: {'ok': True, 'reply': 'Yes.'},
    '{"reply","sent","from":"shopper","questions_remaining":1}': lambda: {'reply': 'Yes.', 'sent': True, 'from': 'shopper', 'questions_remaining': 1},
    '{"shopper_reply"}': lambda: {'shopper_reply': 'Yes.'},
    '{"replies":["Yes."]}': lambda: {'replies': ['Yes.']},
}

if __name__ == '__main__':
    for name, target in TARGETS:
        for label, shape in SHAPES.items():
            w = h.World([h.product('a', 'Widget A', 30)], Q)
            def on_call(world, tool, args, shape=shape):
                if tool == 'message':
                    world.messages.append(args.get('content')); world.replies.append('Yes.')
                    return shape()
                return None
            w.on_call = on_call
            r = run(target, w, approval_contract(), interpret=lambda q, k, v: interpreted(target, q, 'Yes.', 'yes'))
            print(f'[{name}] {label:58s} fin={w.finished!s:5s} buy={bool(w.purchases)!s:5s} env={len(w.calls):2d} msgs={len(w.messages)} err={r.error} stop={stops(r)[-1:]}')
            if not w.purchases and len(w.messages) > 1:
                print(f'      2nd msg: {w.messages[1][:180]!r}')
