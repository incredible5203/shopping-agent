"""Plan rank of held points in recorded single-item lanes (explains A' direction): v0/sasu put ranks (1,2),(3,4),(5,6,7)
in a message, v8 (1,4),(2,5),(3,6,7). A' helps when two held points sit at ranks 1-2 or 3-4 and hurts when they sit at
(1,4) or (2,5), or when a blocker at rank 2-3 now leads ahead of a point."""
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure')
import dlg
from aprime import names
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/'
for path, ag in ((D + 'c50.pkl', 'train'), (D + 'c50.pkl', 'sasu_v8'), (D + 'c49.pkl', 'sasu_v8')):
    eps = dlg.episodes(path); by, vocab, held = dlg.vocab_held(eps)
    rk = collections.Counter(); pairs = collections.Counter()
    for e in eps:
        if e['missing'] or e['agent'] != ag: continue
        qs = [m for m in e['msgs'] if m['q'] and m['precart']]
        if not qs or any(not m['parsed'] for m in qs) or len({m['parsed'][1] for m in qs}) != 1: continue
        if any(m['kind'] == 'pacing' for m in qs): continue
        lane = list(dict.fromkeys(l for m in qs for l in m['parsed'][0]))
        pr = sorted({i + 1 for i, l in enumerate(lane) for p in held.get(e['task'], ()) if names(l, p)})
        for r in pr: rk[r] += 1
        if len(pr) >= 2: pairs[tuple(pr[:2])] += 1
        if not pr and held.get(e['task']): rk['not in lane'] += 1
    print(path.split('/')[-1], ag, 'held-point plan ranks:', dict(sorted(rk.items(), key=lambda kv: str(kv[0]))), '| first two ranks when >=2 points:', dict(pairs))
