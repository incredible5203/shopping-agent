"""Offline Wesley audit observations; current behavior is not a regression specification."""
import copy, json, sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'mining_runtime.py').is_file())
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT)]
from test_mining_runtime import TOOLS, QUERY, plan, requirement, record, observe, runtime
from strategy_engine import CartLine
query = 'Buy one red item for first and one red item for second. Choose the cheapest total basket, use one seller, spend at most 200 credits.'
state = runtime.LivePlan(query, copy.deepcopy(TOOLS), 'multi_optimizer')
roles = copy.deepcopy(plan()['roles'])
roles = [({k:v for k,v in row.items() if k not in ('id_path','sku_path','quantity_path')} if row.get('role') == 'buy' else row) for row in roles]
state.apply(plan(requirements=[requirement(item='first'), requirement(id='second-red', item='second')], expected_quantities={'first': 1, 'second': 1}, budget=200, same_seller=True, candidate_items={'ax':'first','ay':'first','bx':'second','by':'second'}, criteria=[{'field':'@price','direction':'min'}], roles=roles), 0)
for step,(identifier,price,seller) in enumerate([('ax',60,'X'),('ay',40,'Y'),('bx',60,'X'),('by',40,'Y')], 1):
    observe(state, record(id=identifier, price=price, seller=seller), args={'id':identifier}, step=step)
state.sources['5'] = {'role':'environment','kind':'search','value':{'total':4,'has_more':False}}
state.plan.update(coverage_complete=True, coverage_evidence={'source_id':'5','quote':'total','total_path':['total'],'has_more_path':['has_more'],'seen_ids':['ax','ay','bx','by']})
state.cart = [CartLine('ax','',1,'first'), CartLine('bx','',1,'second')]
state.cart_dirty = state.process_dirty = False
state.engine.observe_cart(state.cart)
current = state.guard('Finish', {'mode':'buy'}, steps_left=12)
alternative = [CartLine('ay','',1,'first'), CartLine('by','',1,'second')]
print(json.dumps({'query':query, 'expected_quantities':state.plan['expected_quantities'], 'criteria':state.plan['criteria'], 'same_seller':state.plan['same_seller'], 'candidate_items':state.plan['candidate_items'], 'coverage_evidence':state.plan['coverage_evidence'], 'buy_role':next(row for row in roles if row.get('role')=='buy'), 'current_basket':'X: 60+60=120', 'cheaper_feasible_basket':'Y: 40+40=80', 'current_guard':current, 'alternative_assessment':state.engine.preview_cart(alternative,budget=200,unit='credits',expected_quantities={'first':1,'second':1},same_seller=True).status,'first_item_contextual_eligibility':{str(k):v.status for k,v in state.item_assessments('first',1,context=state.cart).items()},'second_item_contextual_eligibility':{str(k):v.status for k,v in state.item_assessments('second',1,context=state.cart).items()}},indent=2))
