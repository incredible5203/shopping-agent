"""Q1: feed one raw read-tool observation per world through the agent's own unspelled+absorb (engine51.feed path)
and show what the stored record looks like and what _fact_block returns.
Usage: python3 -I restore_probe.py RAW_DIR [N_EPISODES_PER_FAMILY]"""
import sys
sys.dont_write_bytecode = True
import collections, gzip, json, os, re
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
V = E.Version('v14')
m = V.m
raw = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 3
fam = collections.defaultdict(list)
for root, _, fs in sorted(os.walk(os.path.join(raw, 'feedback'))):
    for f in sorted(fs):
        if not f.endswith('.json.gz'):
            continue
        b = json.load(gzip.open(os.path.join(root, f)))['body']
        if b and b.get('termination_code') == 'placed_order' and len(fam[b['family']]) < N:
            fam[b['family']].append(b)
    if all(len(v) >= N for v in fam.values()) and len(fam) >= 3:
        break
for f, bodies in sorted(fam.items()):
    stats = collections.Counter()
    blocksrc = collections.Counter()
    example = None
    for b in bodies:
        calls = E.calls_of(b)
        k = E.final_buy(calls)
        if k is None:
            continue
        ep, _ = V.loom(calls, 60)
        E.feed(ep, calls, k)
        cart = E.cart_at(calls, k)
        for line in cart:
            inf, inr = line in ep.full, line in ep.rows
            rec = ep.full.get(line) or ep.rows.get(line) or {}
            blk = m._fact_block(rec)
            src = [kk for kk, vv in rec.items() if isinstance(vv, dict) and blk is not None and {a: c for a, c in vv.items() if isinstance(c, (str, int, float)) and not isinstance(c, bool)} == blk]
            stats[('in_full' if inf else 'rows_only' if inr else 'unknown', 'block' if blk else 'no_block')] += 1
            blocksrc[tuple(src)] += 1
            if example is None and blk:
                example = (line, {kk: (vv if not isinstance(vv, str) else vv[:60]) for kk, vv in rec.items()})
            if example is None and not blk and rec:
                example = (line, {kk: (vv if not isinstance(vv, str) else vv[:60]) for kk, vv in rec.items()})
    print('family', f, 'episodes', len(bodies), 'carted lines', dict(stats), 'block key', dict(blocksrc))
    if example:
        print('   example stored record', example[0], json.dumps(example[1])[:900])
