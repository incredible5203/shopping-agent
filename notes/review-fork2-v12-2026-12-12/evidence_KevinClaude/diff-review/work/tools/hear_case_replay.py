"""Replays of train's race-50 hearing contexts (agent_v2 plan, D and the inspection of v2).

- `moccasin` (t-7ba534058f): after "... so I need style showing moccasin." train searched for "showing moccasin".
- `quick` (t-0ccd06e841): after the no-preference reply "I'm happy with whichever you land on, just as long as it's
  quick." train searched for "quick" and ordered a listing the field's passing orders do not hold.

Each case gives the agent's own `hear` call the episode's context: both of its first two answers heard together, and
the first one alone, by each of the agent's two models, three times each. Paid (RealProxy, as in hear_probe.py).

Usage: python3 -I hear_case_replay.py OUT_DIR --agent PATH --key-file KEY [--case moccasin|quick]
"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hear_probe as H
pe = H.pe
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('out', type=Path)
ap.add_argument('--agent', required=True)
ap.add_argument('--key-file', required=True)
ap.add_argument('--case', choices=('moccasin', 'quick'), default='moccasin')
args = ap.parse_args()
out = args.out; out.mkdir(parents=True, exist_ok=False)
key = open(args.key_file).read().strip()
budget = pe.Budget(0.15, 60)
m, _ = H.LIB['load'](args.agent)
CASES = {
    'moccasin': ("I want green women's flats or heels.", ("women's flats or heels", "Women's Flats and Heels"),
                 "What style or size would you like for the women's flats or heels?",
                 "Thirty years in the classroom taught me to hold firm, so I need style showing moccasin.",
                 "What heel type or embellishment would you like for the women's flats or heels?",
                 "On style, I'm standing firm on moccasin."),
    'quick': ("I want computer memory.", ("computer memory", "Computer Memory"),
              "What capacity or memory type would you like for the computer memory?",
              "I'm happy with whichever you land on, just as long as it's quick.",
              "What form factor or latency would you like for the computer memory?",
              "Neither here nor there for me, love."),
}
QUERY, (ITEM, SHELF), Q1, A1, Q2, A2 = CASES[args.case]
cases = {'together': ([(1, Q1, A1), (1, Q2, A2)], [2, 2]), 'first alone': ([(1, Q1, A1)], [2])}
for name, (sent, sizes) in cases.items():
    for models in (('HEAVY',), ('LIGHT',)):
        for run in range(3):
            proxy = pe.RealProxy(None, key=key, budget=budget, log=out / 'calls.jsonl', episode=f'{name}#{models[0]}#{run}', dry=False)
            m.ProxyClient = lambda **kwargs: proxy
            m._llm = proxy
            if isinstance(getattr(m, '_llm_short', None), dict):
                m._llm_short.clear()
            ep = m.Loom({'environment': {'policy_view': {'query': QUERY, 'tools': [], 'max_steps': 39}, 'binding': {}}})
            ep.no_credit = False
            ep.items = [m.Item(ITEM, SHELF, 1, [])]
            ep.budget = None
            heard = ep.hear(sent, tuple(getattr(m, x) for x in models), sizes)
            print(json.dumps({'case': name, 'model': models[0], 'run': run, 'needs': heard.get('needs'), 'free': heard.get('free'), 'cost': round(proxy.episode_cost, 5)}), flush=True)
print('spent', round(budget.spent, 5), 'calls', budget.calls, 'refused', budget.refused)
