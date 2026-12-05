"""A later 'concise patch' that lists only the roles it currently uses silently un-roles every other tool."""
import copy
import common, exp_strict
m = exp_strict.m
state = m.LivePlan(exp_strict.Q, exp_strict.POLICY['tools'], 'mixed_adaptive')
state.apply(copy.deepcopy(exp_strict.base), 0)
print('after initial compile  : place_test_order role =', state.role('place_test_order', {'product_id': 'h1', 'sku': 'a'}).get('role'))
state.apply({'roles': [{'tool': 'view', 'role': 'detail', 'id_path': ['product_id']}], 'work': [{'tool_name': 'view', 'args': {'product_id': 'h1'}, 'required': True, 'benefit': 1}]}, 1)
print('after concise patch    : place_test_order role =', state.role('place_test_order', {'product_id': 'h1', 'sku': 'a'}).get('role'), '| guard:', state.guard('place_test_order', {'product_id': 'h1', 'sku': 'a'}, steps_left=20))
