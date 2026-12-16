"""Regression cases for a standalone v24 checker, run from private/oro."""
from copy import deepcopy
from pathlib import Path
import runpy

root = Path('forks/fork_2')
v23 = runpy.run_path(str(root/'checks/v23_receipts.py'))
check = runpy.run_path(str(Path(__file__).with_name('receipts.py')))['current_quote']
v23['examples'].__globals__['checker'] = check
assert len(list(v23['examples']())) == 26
signals = [
    ({}, True), ({'product_metadata': {'status': 'rejected'}}, True),
    ({'status': 'pending'}, False), ({'result_status': 'partial'}, False),
    ({'operation_status': 'unknown'}, False),
    ({'result': {'metadata': {'status': 'rejected'}}}, False),
    ({'metadata': {'result': {'applied': False}}}, False),
    ({'result': {'metadata': {'status': 'success'}}}, True),
    ({'status': 'success', 'metadata': {'operation_status': 'pending'}}, False),
    ({'operation': {'pending': True}, 'applied': True}, False),
    ({'status': None}, False), ({'applied': 1}, False),
    ({'transaction': {'result': {'status': 'not applied'}}}, False),
    ({'result_status': 'accepted'}, True),
    ({'operation': None}, False), ({'transaction': {}}, False), ({'metadata': {}}, True),
    ({'status': 'unrecognized'}, False), ({'pending': False, 'success': True}, True)
]
count = 0
for scope in ('canonical', 'displayed', 'line'):
    for patch, accept in signals:
        trial = v23['Receipt']()
        trial.setUp()
        row = dict(canonical=trial.world.canonical_observations[0], displayed=trial.body,
                   line=trial.body['trolley_items'][0])[scope]
        row.update(deepcopy(patch))
        quote = check(trial.world, trial.carts, {1:trial.prices}, 0, 1)
        assert bool(quote) == accept, (scope, patch, quote)
        count += 1
print('26 v23 controls and', count, 'transaction cases passed')
