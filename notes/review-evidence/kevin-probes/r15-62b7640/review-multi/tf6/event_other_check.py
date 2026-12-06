from common_tf6 import *
for agent in AGENTS:
    w = T.World('event_other', 'recorded', REAL_Q); w.max_steps = 30
    out = T.run(agent, w, [T.contract(TR(FULL))])[0]
    ev = [o['market_event'] for o in w.observations if isinstance(o, dict) and 'market_event' in o]
    print(agent, out, 'delivered_events=', [(e['kind'], e['target']['sku']) for e in ev])
