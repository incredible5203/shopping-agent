"""Check Q08's OPT labels against its actual request, then repair only the fixture.

The published fixture always requests lowest total, even for compiled mode none.
Only this new harness's model output is corrected; reviewed files stay untouched.
"""
import copy
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'notes/review-evidence/wesley-probes/round10-06c1461/multi'))
import h7 as h
import q08_oracle as q08

OUT = Path(__file__).resolve().parent
ORIGINAL_RUN = h.run
ROWS = []


def checked_run(agent, world, contract, *, fix=False, **kwargs):
    contract = copy.deepcopy(contract)
    if fix:
        contract['objective'] = {'mode': 'lexicographic', 'scope': 'basket',
            'criteria': [{'field': '@payable_total', 'direction': 'min'}], 'quote': 'the lowest total'}
    return ORIGINAL_RUN(agent, world, contract, **kwargs)


for shape, engine, agent in [
    ('source', 'M0', ROOT / 'implementations/multi_optimizer/agent.py'),
    ('source', 'M1', ROOT / 'implementations/multi_optimizer/alternate.py'),
    ('artifact', 'M0', ROOT / 'miners/02_multi_optimizer/agent.py'),
    ('artifact', 'M1', ROOT / 'miners/02_multi_optimizer/agent_v1.py'),
]:
    tally = Counter()
    for seed in range(120):
        products, items, same_seller, voucher, budget, objective = q08.make_case(seed)
        best, feasible = q08.brute(products, items, same_seller, voucher, budget)
        for mode in ('published', 'corrected') if objective == 'none' else ('published',):
            q08.run = lambda a, w, c, mode=mode, **kw: checked_run(a, w, c, fix=mode == 'corrected', **kw)
            result, verdict, _, _, _, _ = q08.run_case(agent, seed)
            purchases = result.world.purchases
            cost = q08.basket_cost(purchases[0]['lines'], products, items, voucher) if purchases else None
            actual_verdict = 'optimal' if cost is not None and cost == best else 'correctly-infeasible' if cost is None and best is None else 'nonoptimal' if cost is not None else 'feasible-no-finish'
            row = {'shape': shape, 'engine': engine, 'seed': seed, 'mode': mode,
                'scripted_objective': objective, 'query': result.world.query,
                'published_verdict': verdict, 'actual_query_verdict': actual_verdict,
                'best': best, 'bought_cost': cost, 'error': result.error, 'hung': result.hung}
            ROWS.append(row)
            tally[(mode, actual_verdict)] += 1
    print(json.dumps({'shape': shape, 'engine': engine, 'counts': {':'.join(k): v for k, v in tally.items()}}), flush=True)

(OUT / 'oracle-contract-results.json').write_text(json.dumps(ROWS, indent=2) + '\n')
