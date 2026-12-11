"""Replay of train's race-50 hearing context on t-7ba534058f (agent_v2 plan, D).

In race 50, train's searches after the reply "... so I need style showing moccasin." asked for "showing moccasin". This
gives the agent's own `hear` call that exact context: both of the episode's answers heard together, and the first one
alone, by each of the agent's two models, three times each. Paid (RealProxy, as in hear_probe.py).

Usage: python3 -I hear_case_replay.py OUT_DIR --agent PATH --key-file KEY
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
args = ap.parse_args()
out = args.out; out.mkdir(parents=True, exist_ok=False)
key = open(args.key_file).read().strip()
budget = pe.Budget(0.15, 60)
m, _ = H.LIB['load'](args.agent)
Q1 = "What style or size would you like for the women's flats or heels?"
A1 = "Thirty years in the classroom taught me to hold firm, so I need style showing moccasin."
Q2 = "What heel type or embellishment would you like for the women's flats or heels?"
A2 = "On style, I'm standing firm on moccasin."
cases = {'together': ([(1, Q1, A1), (1, Q2, A2)], [2, 2]), 'first alone': ([(1, Q1, A1)], [2])}
for name, (sent, sizes) in cases.items():
    for models in (('HEAVY',), ('LIGHT',)):
        for run in range(3):
            proxy = pe.RealProxy(None, key=key, budget=budget, log=out / 'calls.jsonl', episode=f'{name}#{models[0]}#{run}', dry=False)
            m.ProxyClient = lambda **kwargs: proxy
            m._llm = proxy
            if isinstance(getattr(m, '_llm_short', None), dict):
                m._llm_short.clear()
            ep = m.Loom({'environment': {'policy_view': {'query': "I want green women's flats or heels.", 'tools': [], 'max_steps': 39}, 'binding': {}}})
            ep.no_credit = False
            ep.items = [m.Item("women's flats or heels", "Women's Flats and Heels", 1, [])]
            ep.budget = None
            heard = ep.hear(sent, tuple(getattr(m, x) for x in models), sizes)
            print(json.dumps({'case': name, 'model': models[0], 'run': run, 'needs': heard.get('needs'), 'free': heard.get('free'), 'cost': round(proxy.episode_cost, 5)}), flush=True)
print('spent', round(budget.spent, 5), 'calls', budget.calls, 'refused', budget.refused)
