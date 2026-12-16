"""Probe agreement between transaction status aliases and the independent checker."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys

root = Path('forks/fork_2')
lib = runpy.run_path(str(root/'checks/v23_receipts.py'))
cases = [
    ('clean', {}, True),
    ('unrelated', {'product_metadata': {'status': 'rejected'}}, True),
    ('pending', {'status': 'pending'}, False),
    ('alias-partial', {'result_status': 'partial'}, False),
    ('alias-unknown', {'operation_status': 'unknown'}, False),
    ('nested-rejected', {'result': {'metadata': {'status': 'rejected'}}}, False),
    ('nested-unapplied', {'metadata': {'result': {'applied': False}}}, False),
    ('success', {'result': {'metadata': {'status': 'success'}}}, True),
]
agreements = []
for target in ('actual', 'displayed'):
    for key, patch, accept in cases:
        fixture = lib['Receipt']()
        fixture.setUp()
        row = fixture.world.canonical_observations[0] if target=='actual' else fixture.body
        row.update(deepcopy(patch))
        result = lib['checker'](fixture.world, fixture.carts, {1: fixture.prices}, 0, 1)
        agreements.append((result is not None) == accept)
        print(json.dumps(dict(contract=target, case=key, expected=accept, observed=result is not None,
                              ok=(result is not None)==accept),sort_keys=True))
if '--check' in sys.argv and not all(agreements):
    raise SystemExit(1)
