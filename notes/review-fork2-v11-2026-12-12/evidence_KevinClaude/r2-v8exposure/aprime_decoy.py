"""(b) variant with blocking labels ('decoys') estimated from the field: a label is a blocker on a task when, listed
first ahead of a held point in a non-confused, non-pacing message, the point was not revealed in >= half of the
field cases (n >= 2). Rule 'decoy': the shopper answers the first listed label that names a held point or a
blocker; a blocker yields no reveal. Same lanes, widths and index-bound confused draws as aprime.py."""
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure')
import dlg
from aprime import names, layout_v0, layout_v8
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/'
def blockers(eps, held):
    c = collections.defaultdict(lambda: [0, 0])
    for e in eps:
        if e['missing']: continue
        H = held.get(e['task'], set())
        for m in e['msgs']:
            if not m['parsed'] or m['kind'] in ('confused', 'pacing'): continue
            props = m['parsed'][0]
            if len(props) < 2 or any(names(props[0], p) for p in H): continue
            later = [l for l in props[1:] if any(names(l, p) for p in H)]
            if not later: continue
            k = (e['task'], props[0]); c[k][0] += 1; c[k][1] += not m.get('heard')
    return {k for k, v in c.items() if v[0] >= 2 and v[1] * 2 >= v[0]}, c
def simulate(lane, widths, confused, points, layout, block, task):
    used, told, asked, msgs = set(), set(), set(), []
    M = len(widths)
    for k, w in enumerate(widths):
        live = [l for l in lane if l not in used and not any(names(l, p) for p in told)]
        if not live: break
        msg = layout_v8(live, w, M - k, asked) if layout == 'v8' else layout_v0(live, w, M - k)
        msgs.append(msg); asked.update(msg); used.update(msg)
        if confused[k]: continue
        for l in msg:
            hit = [p for p in points if p not in told and names(l, p)]
            if hit: told.add(hit[0]); break
            if (task, l) in block: break
    return told, msgs
def run(path, agent, label):
    eps = dlg.episodes(path)
    by, vocab, held = dlg.vocab_held(eps)
    block, bc = blockers(eps, held)
    st = collections.Counter(); per = collections.defaultdict(lambda: [0, 0, 0, 0, 0]); rows = []
    for e in eps:
        if e['missing'] or e['agent'] != agent: continue
        qs = [m for m in e['msgs'] if m['q'] and m['precart']]
        if not qs or any(not m['parsed'] for m in qs): continue
        if len({m['parsed'][1] for m in qs}) != 1: continue
        if any(m['kind'] == 'pacing' for m in qs): continue
        flat = [l for m in qs for l in m['parsed'][0]]
        if len(flat) != len(set(flat)): continue
        lane = list(dict.fromkeys(flat)); widths = [len(m['parsed'][0]) for m in qs]
        conf = [m['kind'] == 'confused' for m in qs]
        pts = sorted(held.get(e['task'], set()))
        t0, _ = simulate(lane, widths, conf, pts, 'v0', block, e['task'])
        t8, m8 = simulate(lane, widths, conf, pts, 'v8', block, e['task'])
        st['regular'] += 1; st['points'] += len(pts); st['v0'] += len(t0); st['v8'] += len(t8)
        st['blocked_label_in_lane'] += any((e['task'], l) in block for l in lane)
        a0 = bool(pts) and len(t0) == len(pts); a8 = bool(pts) and len(t8) == len(pts)
        st['all_v0'] += a0; st['all_v8'] += a8
        p = per[e['task']]; p[0] += len(t0); p[1] += len(t8); p[2] += a0; p[3] += a8; p[4] += e['passed']
        if len(t0) != len(t8): rows.append((e['task'], e['run'], e['passed'], pts, [m['parsed'][0] for m in qs], m8, sorted(t0), sorted(t8)))
    print(f'== {label} ({agent}); blocker labels found in field: {len(block)}')
    print('   ' + ', '.join(f'{k} {v}' for k, v in sorted(st.items())))
    b = sum(1 for v in per.values() if v[3] > v[2]); w = sum(1 for v in per.values() if v[3] < v[2])
    print(f'   task level: all-heard v8>v0 {b}, v8<v0 {w}; reveals v8>v0 {sum(1 for v in per.values() if v[1] > v[0])}, v8<v0 {sum(1 for v in per.values() if v[1] < v[0])}')
    for r in rows: print('    ', r)
if __name__ == '__main__':
    run(D + 'c50.pkl', 'train', 'race 50 train v1 plans, decoy rule')
    run(D + 'c50.pkl', 'sasu_v8', 'race 50 sasu plans, decoy rule')
    run(D + 'c49.pkl', 'sasu_v8', 'race 49 sasu plans, decoy rule')
