"""J10: shared-validator null, frozen vs like-for-like vs one-validator-per-field-agent subsample (frozen LS function)."""
import sys, collections, io, contextlib, statistics
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/scripts')
import g1load as L
G = L.G
def null_of(by, runs, x, y):
    ys = [r for r in runs if r['agent'] == y]
    qy = statistics.mean(r['nq'] for r in ys)
    out = []
    for a in sorted({r['agent'] for r in runs} - {x, y}):
        g = [r for r in runs if r['agent'] == a]
        qa = statistics.mean(r['nq'] for r in g)
        if abs(qa - qy) / qy <= 0.03 and not any(r['pre_np'] for r in g):
            out.append((a, G.lost_slots(by, a, y)[0]))
    return out
def byt(sub):
    b = collections.defaultdict(list)
    for r in sub: b[r['task']].append(r)
    return b
for race, v in ((51, '5CAQAg'), (52, '5FRa6j')):
    runs = L.load(race)
    with contextlib.redirect_stdout(io.StringIO()):
        G.annotate(runs)
    x, y = 'train', 'sasu_v8'
    # frozen
    sub = [r for r in runs if r['agent'] not in (x, y) or r['validator'] == v]
    by = byt(sub)
    ls = G.lost_slots(by, x, y)[0]
    nf = null_of(by, sub, x, y)
    vals = sorted(n for _, n in nf)
    print(f'== race {race} shared {v}: train LS {ls}')
    print(f'   frozen null n={len(vals)} {vals} median {statistics.median(vals) if vals else None} bar {max(vals) if vals else None}')
    # like-for-like: field agents with validator v only, their v runs
    sub2 = [r for r in runs if r['validator'] == v]
    by2 = byt(sub2)
    n2 = null_of(by2, sub2, x, y)
    v2 = sorted(n for _, n in n2)
    print(f'   like-for-like (field agents on {v}) n={len(v2)} {v2} median {statistics.median(v2) if v2 else None} bar {max(v2) if v2 else None}  members {n2}')
    # subsample: every field agent restricted to each of its two validators in turn (two null members per agent)
    agents = sorted({r['agent'] for r in runs} - {x, y})
    vals3 = []; vals3b = []
    for a in agents:
        vs = sorted({r['validator'] for r in runs if r['agent'] == a})
        per = []
        for va in vs:
            sub3 = [r for r in runs if (r['agent'] in (x, y) and r['validator'] == v) or (r['agent'] == a and r['validator'] == va)]
            by3 = byt(sub3)
            nn = null_of(by3, sub3, x, y)
            if nn: per.append(nn[0][1])
        vals3 += per
        if per: vals3b.append(max(per))
    vals3 = sorted(vals3)
    print(f'   one-validator subsample (each field agent x each of its validators) n={len(vals3)} {vals3} median {statistics.median(vals3) if vals3 else None} bar {max(vals3) if vals3 else None}')
    # all-runs pairing for reference
    byA = byt(runs)
    nA = sorted(n for _, n in null_of(byA, runs, x, y))
    print(f'   all-runs pairing: train LS {G.lost_slots(byA, x, y)[0]}, null n={len(nA)} {nA} bar {max(nA)}')
