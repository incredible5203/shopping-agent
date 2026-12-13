"""Replay of the checkout check on t-2b39ddf3c1's listings (race 50; agent_v2 plan, D).

In one race-50 episode, train carted two listings the field's passing orders accept (the buckle is named only in the
title and a style value, or in the seller notes), moved on to one whose record has "Closure: buckle", lost that one to
a stock-out and ended without a purchase. This asks whether the agent's own checkout check refuses the first kind.
The requirement "closure: buckle" is inferred from train's searches ("buckle closure"); the request text is not public.
Each listing's record and the search rows are the ones the race returned. Paid (RealProxy, as in hear_probe.py).

Usage: python3 -I check_case_replay.py OUT_DIR --agent PATH --raw RACE50_RAW --key-file KEY [--runs 2]
"""
import argparse
import glob
import gzip
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hear_probe as H
pe = H.pe
ap = argparse.ArgumentParser()
ap.add_argument('out', type=Path)
ap.add_argument('--agent', required=True)
ap.add_argument('--raw', required=True)
ap.add_argument('--key-file', required=True)
ap.add_argument('--runs', type=int, default=2)
args = ap.parse_args()
out, runs = args.out, args.runs
out.mkdir(parents=True, exist_ok=False)
key = open(args.key_file).read().strip()
budget = pe.Budget(0.2, 60)
m, client = H.LIB['load'](args.agent)
raw = args.raw
sel = json.load(open(raw + '/race-selection.json'))['agents']
a = [x for x in sel if x['agent_name'] == 'train'][0]
doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
records, rows = {}, {}
for g in doc['body']['generated_results']:
    for it in g['items']['items']:
        eid = it['episode_result_id']; p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
        b = json.load(gzip.open(p[0]))['body']
        if b['task_id'] != 't-2b39ddf3c1': continue
        for s in b['interaction']:
            for c in s['calls']:
                o = c['observation']
                if c['tool_name'] == 'inspectOffer' and isinstance(o, dict) and o.get('id'):
                    records[o['id']] = o
                if c['tool_name'] == 'hunt' and isinstance(o, dict):
                    for r in o.get('records') or []:
                        rows.setdefault(r['id'], r)
client.handler = lambda body: {'observation': {'basket_lines': []}, 'finished': False, 'step': 0}
LINES = {'p-9efd67343fbf': 'buckle in title and Style only', 'p-2db2f439d7b2': 'buckle in title and Style only',
         'p-42e9025428f4': 'buckle closure in seller notes and title', 'p-9e0f7a92b278': 'Closure: buckle attribute'}
for line, how in LINES.items():
    for run in range(runs):
        proxy = pe.RealProxy(None, key=key, budget=budget, log=out / 'calls.jsonl', episode=f'{line}#{run}', dry=False)
        m.ProxyClient = lambda **kwargs: proxy
        m._llm = proxy
        if isinstance(getattr(m, '_llm_short', None), dict):
            m._llm_short.clear()
        tl = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in H.LIB['TOOLS']]
        ep = m.Loom({'environment': {'policy_view': {'query': "I want women's flats or heels with a buckle closure.", 'tools': tl, 'max_steps': 36}, 'binding': {}}})
        ep.no_credit = False
        ep.roles = dict(H.LIB['ROLES'])
        ep.brief = {'roles': dict(H.LIB['ROLES']), 'buy_args': {}, 'refuse_args': {}, 'pick': 'any', 'budget_scope': None, 'process': []}
        ep.budget = None
        ep.items = [m.Item("women's flats and heels", "Women's Flats and Heels", 1, ['closure: buckle'])]
        ep.price_key, ep.stock_key = 'fee', 'orderable'
        ep.absorb({'records': list(rows.values())})
        for r in records.values():
            ep.absorb(dict(r))
        ep.set_cart({line: 1}, 0)
        error, text = None, None
        try:
            text = ep.check_cart()
        except Exception as exc:
            error = f'{type(exc).__name__}: {exc}'[:200]
        print(json.dumps({'line': line, 'how': how, 'run': run, 'passed': text == '', 'text': (text or '')[:300], 'error': error,
                          'trace': [str(e)[:300] for e in ep.trace if 'check' in str(e.get('kind'))][-3:], 'cost': round(proxy.episode_cost, 5)}), flush=True)
print('spent', round(budget.spent, 5), 'calls', budget.calls, 'refused', budget.refused)
