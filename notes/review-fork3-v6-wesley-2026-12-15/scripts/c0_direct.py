"""fork_3 v6's final purchase check (C0) reads a requirement's number against a listing field with `_v16_limit_state`,
which reads only the first number of the field. Called directly here, through the fork's fixture loader (a stub client,
no network, no model), on fields that state several options or a range, and on single values as controls.

usage (from private/oro): python3 -I -B notes/review-fork3-v6-wesley-2026-12-15/scripts/c0_direct.py AGENT
"""
import sys, importlib.util
from pathlib import Path
ROOT = Path('/work/_tensor/oro/private/oro')
sys.dont_write_bytecode = True
agent = sys.argv[1]
sys.argv = [sys.argv[0], agent]
spec = importlib.util.spec_from_file_location('g3', ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py')
g3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(g3); g3.AGENT = Path(agent)
m, _ = g3.load()
cases = [
    ({'lens power': '150, 250, 200, 350, 400, 300'}, 'lens power: 250'),
    ({'size': '36, 37, 38, 39, 40'}, 'size: 38'),
    ({'size': '38'}, 'size: 38'),
    ({'shoe size': 'EU 36-41'}, 'shoe size: 38'),
    ({'capacity': '1TB / 2TB / 4TB'}, 'capacity: 2TB'),
    ({'screen size': '15.6 inch'}, 'screen size: 15.6 inch'),
    ({'pack size': '2, 4, 6 pieces'}, 'pack size: 4'),
]
for block, need in cases:
    print(f'{need!r:28s} vs {block}: _v16_limit_state = {m._v16_limit_state(block, need)!r}')
