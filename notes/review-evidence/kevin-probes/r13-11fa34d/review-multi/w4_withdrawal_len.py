"""W4: new withdrawal question on fresh, longer natural approvals with an unrepresented fragment.
Measures the question text/length and outcome with maxLength None/300 (public schema: none; 'Send a short message')."""
from common import *
QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
FIRSTS = ['Awesome, place the order.',
          'Perfect, that is exactly what I was hoping to find, go ahead and place the order for me please.',
          'Brilliant, thanks so much for checking all of those listings so carefully, please go ahead and buy it.',
          'Lovely — honestly the reviews convinced me, so yes, please order that one for me today.',
          'Green, get that one.']
for first in FIRSTS:
    for limit in (None, 300):
        for name, target in ALL:
            tools = h.plain_tools()
            if limit: tools[2]['function']['parameters']['properties']['content']['maxLength'] = limit
            w = h.World([h.product('a', 'Widget A', 30)], QUERY, tools=tools, shopper=lambda q, w, f=first: f if len(w.messages) == 1 else 'Yes.')
            r = run(target, w, compiled(), interpret=lambda q, k, v, t=target: interpreted(t, q, v, 'yes'))
            lens = [len(m) for m in w.messages]
            print(f'{name:6s} maxLength={str(limit):5s} buys={len(w.purchases)} msgs={lens} steps={len(w.calls)} stop={stops(r)[-1:]} | {first[:60]!r}', flush=True)
            if limit is None and name in ('M0v16', 'M1v14') and len(w.messages) > 1: print('        Q2:', w.messages[1])
