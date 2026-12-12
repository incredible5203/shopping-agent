"""Robustness of (b): blockers estimated leave-agent-out, and a task-cluster bootstrap of the v8-v0 difference in
all-held-heard episodes (first-held and decoy rules), single-item regular dialogues."""
import sys, collections, random
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure')
import dlg
from aprime import names, simulate as sim_first, layout_v0, layout_v8
from aprime_decoy import blockers, simulate as sim_decoy
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/'
def go(path, agent):
    eps = dlg.episodes(path); by, vocab, held = dlg.vocab_held(eps)
    block, _ = blockers([e for e in eps if e['agent'] != agent], held)
    per = collections.defaultdict(lambda: [0, 0, 0, 0])
    for e in eps:
        if e['missing'] or e['agent'] != agent: continue
        qs = [m for m in e['msgs'] if m['q'] and m['precart']]
        if not qs or any(not m['parsed'] for m in qs) or len({m['parsed'][1] for m in qs}) != 1: continue
        if any(m['kind'] == 'pacing' for m in qs): continue
        flat = [l for m in qs for l in m['parsed'][0]]
        if len(flat) != len(set(flat)): continue
        lane = list(dict.fromkeys(flat)); w = [len(m['parsed'][0]) for m in qs]; cf = [m['kind'] == 'confused' for m in qs]
        pts = sorted(held.get(e['task'], set()))
        if not pts: continue
        a0 = len(sim_first(lane, w, cf, pts, layout_v0, 'first')[0]) == len(pts)
        a8 = len(sim_first(lane, w, cf, pts, layout_v8, 'first')[0]) == len(pts)
        d0 = len(sim_decoy(lane, w, cf, pts, 'v0', block, e['task'])[0]) == len(pts)
        d8 = len(sim_decoy(lane, w, cf, pts, 'v8', block, e['task'])[0]) == len(pts)
        p = per[e['task']]; p[0] += a8 - a0; p[1] += d8 - d0
    T = list(per); rng = random.Random(11)
    for i, name in ((0, 'first-held'), (1, 'decoy (leave-agent-out blockers)')):
        tot = sum(per[t][i] for t in T); bs = []
        for _ in range(4000):
            s = [rng.choice(T) for _ in T]; bs.append(sum(per[t][i] for t in s))
        bs.sort()
        print(f'   {name}: v8-v0 all-held-heard episodes {tot:+d} over {len(T)} tasks; 95% task-bootstrap [{bs[100]:+d}, {bs[3899]:+d}]; tasks +{sum(1 for t in T if per[t][i] > 0)} / -{sum(1 for t in T if per[t][i] < 0)}')
for path, ag in ((D + 'c50.pkl', 'train'), (D + 'c50.pkl', 'sasu_v8'), (D + 'c49.pkl', 'sasu_v8')):
    print(path.split('/')[-1], ag); go(path, ag)
