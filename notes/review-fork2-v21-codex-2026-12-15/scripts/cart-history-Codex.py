"""Recount R6 on local race 49–54 JSON with the builder's learned tool roles.

Run in private/oro with python3 -I -B. Each historical body is data only.
The diagnostic compares the agent's predicate on raw observations, before
any runtime spelling transformations. It does not execute historical agents.
"""
from collections import Counter
import gzip
from hashlib import sha256
import importlib
import json
from pathlib import Path
import runpy
import sys

F = Path('forks/fork_2')
fs = runpy.run_path(str(F / 'analysis/v21-instruments/fixture_store.py'))
agent = F / 'agent_v21.py'
assert sha256(agent.read_bytes()).hexdigest() == '68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08'
m, _ = fs['load'](agent)
sys.path.insert(0, str(F / 'analysis/e2-judge/replay'))
sys.path.insert(0, str(F / 'analysis/v21-instruments/replay'))
import engine51 as E
import roles_v21 as R

roots = ['harvest/race49-2026-12-10/raw', 'harvest/race50-2026-12-11/raw',
         'harvest/race51-2026-12-12/raw', 'harvest/race52-2026-12-13/raw2',
         'local-runs/wesley-2026-12-14/race53/raw', 'local-runs/wesley-2026-12-15/race54/raw']
# Only include an error-shaped observation when the whole inner object is one
# field. Keep opaque codes separate from literal messages in the printed table.
signals = {'call_failure', 'error', 'issue_text', 'complaint', 'fault_text',
           'problem_text', 'failure_message', 'failure', 'call_issue'}
totals, patterns = Counter(), Counter()
for race, folder in enumerate(roots, 49):
    importlib.reload(E)
    R.load(E, Path(f'../../local-runs/anthony-2026-12-15/v21-replay{race}/roles{race}.json'))
    stats = Counter()
    for path in sorted((Path('../..') / folder / 'feedback').glob('*/*.json.gz')):
        with gzip.open(path) as stream:
            body = json.load(stream)['body']
        stats['runs'] += 1
        calls = E.calls_of(body)
        omit = set()
        for k, c in enumerate(calls):
            if c['role'] != 'cart':
                continue
            stats['writes'] += 1
            o = R.inner_of(E, c['obs'])
            replay = not R.edit_ok(E, c['obs'])
            runtime = m._cart_refused(c['obs'])
            stats['R6'] += int(replay)
            stats['raw predicate'] += int(runtime)
            if not (isinstance(o, dict) and len(o) == 1 and signals.intersection(o)):
                assert not replay and not runtime
                continue
            patterns[race, c['tool'], json.dumps(o, sort_keys=True), replay, runtime] += 1
            stats['signals'] += 1
            omit.add(k)
            if E.cart_at(calls, k) != E.cart_at(calls, k + 1):
                stats['immediate changed'] += 1
                print('Applied despite signal', race, path.name[:8], k, c['args'], o)
        if not omit:
            continue
        stats['affected runs'] += 1
        # Same cutoff as analysis/v17-build/finish_replay.py lines 84–88.
        stop = E.final_buy(calls)
        if stop is None:
            stop = next((i for i, c in enumerate(calls) if c['role'] == 'refuse'), len(calls) - 1)
        clean = [c for i, c in enumerate(calls[:stop]) if i not in omit]
        changed = E.cart_at(calls, stop) != E.cart_at(clean, len(clean))
        stats['finish input changed'] += int(changed)
        if changed:
            print('Changed finish input', race, path.name[:8], body.get('termination_code'), body.get('passed'))
    print(race, dict(sorted(stats.items())), flush=True)
    totals.update(stats)
print('All', dict(sorted(totals.items())))
print('Race, tool, complete inner reply, R6 refused, raw v21 predicate refused, calls')
for case, n in sorted(patterns.items()):
    print(*case, n)
assert totals['runs'] == 21060 and totals['writes'] == 54259 and totals['R6'] == 11
