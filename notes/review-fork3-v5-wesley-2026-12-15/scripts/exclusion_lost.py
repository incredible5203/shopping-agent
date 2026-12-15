"""The replica catalogue listings that fork_3 v4's exclusion test (`_shuns_ok`) accepts and v5's (B') no longer does,
for the exclusion wordings the request readings wrote (the v4 review's absence_musts.out, part 1), with the fields
named for the property, so each can be read: a false accept removed, a placeholder refused, or a right accept lost.

The fork's files are loaded the way its own fixtures load them (forks/fork_3/analysis/v3-build/guard_fixtures_v3.py,
`load`): a stub proxy client, no network and no model.

usage (from private/oro): python3 -I -B notes/review-fork3-v5-wesley-2026-12-15/scripts/exclusion_lost.py AGENT_V4 AGENT_V5
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path('/work/_tensor/oro/private/oro')
agent_v4, agent_v5 = sys.argv[1], sys.argv[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402


def load(path):
    sys.argv = [sys.argv[0], path]
    spec = importlib.util.spec_from_file_location('g3_' + Path(path).stem, ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py')
    g3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g3)
    g3.AGENT = Path(path)
    return g3.load()[0]


m4, m5 = load(agent_v4), load(agent_v5)
S = RW.Store.get()
NEEDS = ['material: not leather', 'color: not black', 'plug type: not 2 pin', 'sleeve length: not short', 'style: not casual',
         'occasion: not casual', 'pack type: not a multipack', 'plug type: not plug type 2 pin', 'closure: no buckles',
         'closure: no laces', 'closure: no straps']
for need in NEEDS:
    prop = need.partition(':')[0]
    for pid, rec in S.catalogue.items():
        block = m4._fact_block((rec or {}).get('detail') or {}) or {}
        if m4._shuns_ok(block, need) and not m5._shuns_ok(block, need):
            fields = {k: v for k, v in block.items() if m4._names(m4._spelled(prop), m4._spelled(k))}
            print(f'{need:32s} {pid}: v4 accepts, v5 does not: {json.dumps(fields)[:150]}')
