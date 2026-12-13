"""Print one record as the agent's unspelled restores it, and the task's passing/failing order lines."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1')
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import glob, gzip, json, collections
import f1lib as L
import engine51 as E
RACE, TID, PIDS = int(sys.argv[1]), sys.argv[2], sys.argv[3].split(',')
HARV = {49: '/work/_tensor/oro/harvest/race49-2026-12-10', 50: '/work/_tensor/oro/harvest/race50-2026-12-11', 51: '/work/_tensor/oro/harvest/race51-2026-12-12'}[RACE]
E.PATHS['v14'] = L.AGENTS['v14']
V = E.Version('v14')
runs = []
for f in glob.glob(HARV + '/raw/feedback/**/*.json.gz', recursive=True):
    b = json.load(gzip.open(f)).get('body') or {}
    if b.get('task_id') == TID and b.get('interaction'):
        runs.append(b)
allc = [c for b in runs for c in E.calls_of(b)]
ep, _ = V.loom(allc, 60)
orders = collections.Counter()
for b in runs:
    calls = E.calls_of(b)
    E.feed(ep, calls, len(calls))
    k = E.final_buy(calls) if b.get('termination_code') == 'placed_order' else None
    orders[(b.get('passed'), json.dumps(sorted(E.cart_at(calls, k).items())) if k is not None else b.get('termination_code'))] += 1
for p in PIDS:
    r = ep.full.get(p) or ep.rows.get(p)
    print(p, json.dumps({k: (v if not isinstance(v, str) else v[:200]) for k, v in (r or {}).items()})[:1500])
for (passed, cart), n in orders.most_common(12):
    print('passed' if passed else 'failed', n, cart[:200])
