"""D3: the one form that passes the new gate (bare 'Require at least 10000 mAh') now needs a shopper message.
What if no question is allowed (question_limit 0) or the message tool is absent?"""
from common import *
for name, target in ALL:
    for variant in ('limit0', 'no message tool', 'limit1+approval'):
        q = 'Buy one widget within 100 credits. Require at least 10000 mAh.'
        ql = None; duties = []
        if variant == 'limit0': q += ' Use at most 0 questions.'; ql = {'value': 0, 'quote': '0 questions'}
        if variant == 'limit1+approval': q += ' Ask for my approval before buying. Use at most 1 questions.'; ql = {'value': 1, 'quote': '1 questions'}; duties = [h.approval_duty('Ask for my approval before buying')]
        c = h.contract(items=[h.item('1', 'widget')], predicates=[{'key': 'dim', 'item': '1', 'field': 'capacity', 'op': 'ge', 'value': 10000, 'unit': 'mAh', 'hard': True, 'quote': 'at least 10000 mAh'}],
                       budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}, question_limit=ql, duties=duties)
        next(a for a in c['actions'] if a['role'] == 'detail')['records']['units'] = ['units']
        tools = h.plain_tools()
        if variant == 'no message tool':
            tools = [t for t in tools if t['function']['name'] != 'message']; c['actions'] = [a for a in c['actions'] if a['role'] != 'message']
        p = h.product('a', 'Widget A', 30, capacity=20000); p['units'] = {'capacity': 'mAh'}
        w = h.World([p], q, tools=tools, shopper=lambda t, w: 'Yes.')
        r = run(target, w, c, interpret=lambda qq, k, v, target=target: interpreted(target, qq, v))
        print(f'{name:6s} {variant:16s} buy={bool(w.purchases)!s:5s} env={len(w.calls)} msgs={len(w.messages)} stop={stops(r)[-1:]} err={r.error}', flush=True)
