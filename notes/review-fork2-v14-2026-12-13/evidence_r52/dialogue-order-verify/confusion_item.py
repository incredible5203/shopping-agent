"""Is a 'confused' reply driven by the item phrase? Field-wide, per world: single-label property questions,
grouped by (task, item phrase); share of groups that are all-confused / never-confused / mixed."""
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
import vcls
runs = [r for r in pickle.load(open(sys.argv[1], 'rb')) if not r.get('missing')]
sp, by, vocab, cnt = vcls.annotate(runs)
for w in sorted({r['world'] for r in runs}):
    g = collections.defaultdict(list)
    for r in runs:
        if r['world'] != w: continue
        for m in r['msgs']:
            if m['q'] and len(m['q'][0]) == 1:
                g[(r['task'], m['q'][1])].append(m['cls'] == 'confused')
    big = {k: v for k, v in g.items() if len(v) >= 4}
    allc = sum(1 for v in big.values() if all(v)); nonec = sum(1 for v in big.values() if not any(v))
    n = sum(len(v) for v in big.values()); c = sum(sum(v) for v in big.values())
    print(f'{w[:6]}: groups(>=4 qs) {len(big)}; all-confused {allc}, never-confused {nonec}, mixed {len(big)-allc-nonec}; confused {c}/{n}')
    ex = sorted(big.items(), key=lambda kv: -len(kv[1]))[:25]
    for (t, ph), v in ex:
        print(f'    {t} {ph[:40]:40s} {sum(v)}/{len(v)}')
