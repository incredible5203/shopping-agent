import sys, os, pickle, collections, re
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mybuild import Builder, gate
from clause import clause_of
B = Builder('v12'); m = B.m
for race in (49, 50, 51):
    out = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/all{race}_v12.pkl', 'rb'))
    eps = {e['eid']: e for e in pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/my_eps{race}.pkl', 'rb'))}
    ratios = []; cl = collections.Counter()
    for r in out:
        held = [(l, v) for l, v in r['res'].items() if v[0] is True]
        if not held: continue
        e = eps[r['eid']]
        calls = [c for s in e['body']['interaction'] for c in (s.get('calls') or [])]
        ep = B.build(race, calls, r['k'], r['items'])
        for line, (h, reasons, owners) in held:
            n = owners[0]
            c, need = clause_of(ep, m, line, n)
            cl[c] += 1
            if 'KEY-ABSENT' in c:
                prop = need.split(':')[0].strip()
                read = [i for i in ep.named_ids(n) if i in ep.full]
                stating = [i for i in read if any(m._names(m._spelled(prop), m._spelled(k)) for k in set(ep.full[i]) | set(m._fact_block(ep.full[i]) or {}))]
                ratios.append(len(stating) / len(read))
    print(race, 'clauses of held accepted line-episodes', dict(cl), '| key-absent shelf stating share: min', round(min(ratios), 2) if ratios else None, 'median', round(sorted(ratios)[len(ratios)//2], 2) if ratios else None, 'n', len(ratios))
