"""Message-level calibration of the reply rules on recorded messages (all single-item regular dialogues of the
named agents): predicted reveal vs observed reveal of a held point."""
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure')
import dlg
from aprime import names
from aprime_decoy import blockers
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/'
for path, agents in ((D + 'c50.pkl', ('train', 'sasu_v8')), (D + 'c49.pkl', ('sasu_v8',))):
    eps = dlg.episodes(path); by, vocab, held = dlg.vocab_held(eps); block, _ = blockers(eps, held)
    for ag in agents:
        c = collections.Counter()
        for e in eps:
            if e['missing'] or e['agent'] != ag: continue
            qs = [m for m in e['msgs'] if m['q'] and m['precart']]
            if not qs or any(not m['parsed'] for m in qs) or len({m['parsed'][1] for m in qs}) != 1: continue
            if any(m['kind'] == 'pacing' for m in qs): continue
            H = sorted(held.get(e['task'], set())); told = set()
            for m in qs:
                if m['kind'] == 'confused': continue
                props = m['parsed'][0]
                live_pts = [p for p in H if p not in told]
                first = next(((i, p) for i, l in enumerate(props) for p in live_pts if names(l, p)), None)
                obs = [p for p in live_pts if any(names(h, p) or names(p, h) for h in m.get('heard', []))]
                dec = None
                for l in props:
                    hit = [p for p in live_pts if names(l, p)]
                    if hit: dec = hit[0]; break
                    if (e['task'], l) in block: break
                c[('first', bool(first), bool(obs))] += 1
                c[('decoy', bool(dec), bool(obs))] += 1
                if first and len(props) > 1: c[('slot', first[0] + 1, bool(obs))] += 1
                told.update(obs)
        print(path.split('/')[-1], ag)
        for rule in ('first', 'decoy'):
            tp, fp, fn, tn = c[(rule, True, True)], c[(rule, True, False)], c[(rule, False, True)], c[(rule, False, False)]
            print(f'   {rule:6s} predicted&observed {tp}  predicted-not-observed {fp}  observed-not-predicted {fn}  neither {tn}  accuracy {(tp+tn)/max(1,tp+fp+fn+tn):.3f}')
        print('   stacked msgs, first held slot -> observed: ' + ', '.join(f'slot {s}: {c[("slot", s, True)]}/{c[("slot", s, True)] + c[("slot", s, False)]}' for s in (1, 2, 3)))
