import lib13, json
from lib13 import A, MP
from test_single_r10_remediation import money_case
for slot in ("S0","S1"):
    for src in ("I can spend about 100 credits", "Want a gaming monitor around 100 credits, in stock"):
        for resp in ("At most 100 credits.", None):
            with MP() as mp:
                world, client, events = money_case(A[slot], mp, source=src, price=100, response=resp)
            msgs=[c['args']['message'] for c in world.calls if c['name']=='AskShopper']
            print(slot, repr(src), repr(resp), '->', 'BUY' if world.purchases else 'no', [e.get('reason') for e in events if e.get('event')=='blocked'])
            for m in msgs: print('    MSG(%d chars):'%len(m), m)
