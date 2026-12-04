"""Record actual-query Q08 minima with corrected compiler objectives only."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]
PROBE=ROOT/'notes/review-evidence/wesley-probes/round10-06c1461/multi'
sys.path.insert(0,str(PROBE))
import q08_oracle as q08
original=q08.run
rows=[]
for source in ('agent.py','alternate.py'):
    for seed in range(120):
        products,items,same,voucher,budget,mode=q08.make_case(seed)
        if mode!='none':continue
        minimum,_=q08.brute(products,items,same,voucher,budget)
        def corrected(agent,world,contract,**kwargs):
            c=copy.deepcopy(contract)
            assert 'the lowest total' in world.query
            c['objective']={'mode':'lexicographic','scope':'basket','criteria':[{'field':'@payable_total','direction':'min'}],'quote':'the lowest total'}
            return original(agent,world,c,**kwargs)
        q08.run=corrected
        run,*_=q08.run_case(ROOT/'implementations/multi_optimizer'/source,seed)
        bought=run.world.purchases
        actual=q08.basket_cost(bought[0]['lines'],products,items,voucher) if bought else None
        row={'source':source,'seed':seed,'request':run.world.query,'historical_compiler_mode':mode,
            'corrected_objective':'minimize final basket payable','minimum_payable':minimum,'actual_payable':actual,
            'purchases':bought,'error':run.error,'hung':run.hung}
        rows.append(row)
        assert run.error is None and not run.hung and actual==minimum,row
        print(json.dumps(row),flush=True)
(Path(__file__).parent/'q08-corrected-results.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps({'episodes':len(rows),'minima':sum(r['minimum_payable'] is not None for r in rows),
    'infeasible':sum(r['minimum_payable'] is None for r in rows),'all_true_expected_costs':True}),flush=True)
