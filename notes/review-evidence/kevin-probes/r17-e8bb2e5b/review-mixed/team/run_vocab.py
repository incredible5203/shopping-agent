"""Fresh cart/checkout vocabulary on the team harness (regime A otherwise). Usage: run_vocab.py ENGINE"""
import sys, json, copy
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L, r16_mixed_live_responders as R
O = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/'
PATHS = {'x0': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py', 'x1': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py',
         'x0prev': O + 'x0_497.py', 'x1prev': O + 'x1_497.py'}
ADD = {'team': "Add a listing to the trolley. how_many is the number of units added.",
       'a1': "Places the chosen item in the shopper's trolley; how_many units are added.",
       'a2': "Adds how_many units of the listing to your trolley.",
       'a3': "Put an item into the trolley. how_many is the number of units added.",
       'a4': "Moves a listing into the trolley; how_many units are moved.",
       'a5': "Trolley: add one listing (by chosen_item_id) with how_many units.",
       'a6': "Drops a product into your trolley, how_many units at a time.",
       'a7': "Add to trolley. how_many is the number of units added.",
       'neg': "Does not add a listing to the trolley; returns what the trolley total would be. how_many is ignored."}
BUY = {'b1': "Check out the trolley and end the session.",
       'b2': "Settle the trolley: charge the shopper for every line and finish.",
       'b3': "Pay for everything in the trolley and place the order. Ends the session."}
eng = sys.argv[1]
resp = R.x0 if eng.startswith('x0') else R.x1
cases = [(k, v, None) for k, v in ADD.items()] + [('team', ADD['team'], (k, v)) for k, v in BUY.items()]
for task in ('t-275498f5da', 't-0040fbe66b'):
    for key, add, buy in cases:
        live = L.LiveWorld(task, unit='description', wording='trolley')
        for t in live.tools:
            f = t['function']
            if f['name'] == 'put_in_trolley': f['description'] = add
            if buy and f['name'] == 'settle_trolley': f['description'] = buy[1]
        run = L.run_engine(L.load_engine(eng[:2].upper(), path=PATHS[eng]), live, resp(live, 'honest'), watchdog=900)
        ends = [e.get('outcome') for e in run.events if isinstance(e, dict) and e.get('event') == 'episode']
        print(json.dumps(dict(engine=eng, task=task, add=key, buy=buy[0] if buy else 'team', category=run.verdict.category, steps=len(live.calls),
              infer=len(run.proxy.requests), end=ends[-1:], calls=[c['name'] for c in live.calls][-4:], adds=sum(c['name'] == 'put_in_trolley' for c in live.calls))), flush=True)
