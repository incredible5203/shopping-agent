"""(b) A' lead allocation (agent_v8.py next_ask 7938-7944, lead_first 7946-7953) rebuilt on recorded race plans.
For each regular single-item dialogue (no pacing reply): lane = labels in the order the agent asked them (v0 and sasu
pack consecutive plan ranks; settle() marks every label of a <=3-wide uncrowded list as used, so no re-asks), widths =
the agent's own widths. v0 layout = live[:w]; v8 layout = [live[0]] + fill(live[share:])[:w-1], share = msgs_free
(one live item). Replies: a confused reply at message k is an index-bound draw (kept at k in both layouts); otherwise
the shopper answers the first listed label that names an unrevealed held point (race rule) - variant 'first'; or each
message reveals its first held label with the measured slot rate - variant 'slot'.
Held points per task = properties revealed to >=2 field episodes."""
import sys, re, collections, math, random
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure')
import dlg
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/'
GENERIC = {'type', 'size', 'style', 'color', 'colour', 'material'}
def stem(w): return re.sub(r'(?<=[a-z]{3})(?:es|s)$', '', w)
def names(label, point):
    a = [stem(w) for w in re.findall(r'[a-z]+', label.lower())]
    b = [stem(w) for w in re.findall(r'[a-z]+', point.lower())]
    if not a or not b: return False
    if a == b: return True
    la, lb = ' '.join(a), ' '.join(b)
    if re.search(r'\b' + re.escape(lb) + r'\b', la) or re.search(r'\b' + re.escape(la) + r'\b', lb): return True
    return False
def layout_v0(live, w, share): return live[:w]
def layout_v8(live, w, share, asked=()):
    if w <= 1: return live[:1]
    rest = live[max(1, share):]
    fill = [l for l in rest if l not in asked] + [l for l in rest if l in asked]
    return [live[0]] + fill[:w - 1]
def simulate(lane, widths, confused, points, layout, rule, rates=None, rng=None):
    used, told, asked, out, msgs = set(), set(), set(), [], []
    M = len(widths)
    for k, w in enumerate(widths):
        live = [l for l in lane if l not in used and not any(names(l, p) for p in told)]
        if not live: break
        msg = layout(live, w, M - k, asked) if layout is layout_v8 else layout(live, w, M - k)
        msgs.append(msg)
        asked.update(msg); used.update(msg)
        if confused[k]: continue
        hits = [(i, p) for i, l in enumerate(msg) for p in points if p not in told and names(l, p)]
        if not hits: continue
        i, p = min(hits)
        if rule == 'first':
            told.add(p)
        else:
            r = rates.get((min(len(msg), 3), i + 1), 0.5)
            if rng.random() < r: told.add(p)
    return told, msgs
def slot_rates(eps, held):
    """MEASURED in this race: P(reveal of the first held label | width, its slot), non-confused replies, single-item"""
    c = collections.defaultdict(lambda: [0, 0])
    for e in eps:
        if e['missing']: continue
        H = held.get(e['task'], set())
        for m in e['msgs']:
            if not m['parsed'] or m['kind'] in ('confused', 'pacing'): continue
            props = m['parsed'][0]
            hp = [i for i, l in enumerate(props) if any(names(l, p) for p in H)]
            if not hp: continue
            key = (min(len(props), 3), hp[0] + 1)
            c[key][0] += 1
            c[key][1] += bool(m.get('heard'))
    return {k: v[1] / v[0] for k, v in c.items() if v[0] >= 10}, c
def run(path, agent, label):
    eps = dlg.episodes(path)
    by, vocab, held = dlg.vocab_held(eps)
    rates, rc = slot_rates(eps, held)
    stats = collections.Counter(); rows = []; per_task = collections.defaultdict(lambda: [0, 0, 0, 0])
    for e in eps:
        if e['missing'] or e['agent'] != agent: continue
        qs = [m for m in e['msgs'] if m['q'] and m['precart']]
        if not qs or any(not m['parsed'] for m in qs): stats['unparsed'] += 1; continue
        items = {m['parsed'][1] for m in qs}
        if len(items) != 1: stats['multi_item'] += 1; continue
        stats['single'] += 1
        if any(m['kind'] == 'pacing' for m in qs): stats['single_pacing_excluded'] += 1; continue
        lane = []
        for m in qs:
            for l in m['parsed'][0]:
                if l not in lane: lane.append(l)
        flat = [l for m in qs for l in m['parsed'][0]]
        if len(flat) != len(set(flat)): stats['single_reask_excluded'] += 1; continue
        widths = [len(m['parsed'][0]) for m in qs]
        confused = [m['kind'] == 'confused' for m in qs]
        H = held.get(e['task'], set())
        pts = sorted(H)
        t0, m0 = simulate(lane, widths, confused, pts, layout_v0, 'first')
        # validation: v0 simulated layout equals the recorded messages?
        stats['v0_layout_reproduced'] += (m0 == [m['parsed'][0] for m in qs])
        t8, m8 = simulate(lane, widths, confused, pts, layout_v8, 'first')
        stats['regular'] += 1
        stats['layout_changed'] += (m0 != m8)
        stats['held_points'] += len(pts)
        stats['v0_first'] += len(t0); stats['v8_first'] += len(t8)
        stats['observed_v0_heard'] += len({p for p in pts if any(names(h, p) or names(p, h) for h in e['heard'])})
        rng = random.Random(7)
        s0 = s8 = 0.0
        for _ in range(400):
            s0 += len(simulate(lane, widths, confused, pts, layout_v0, 'slot', rates, rng)[0])
            s8 += len(simulate(lane, widths, confused, pts, layout_v8, 'slot', rates, rng)[0])
        stats['v0_slot_x400'] += s0; stats['v8_slot_x400'] += s8
        allv0 = len(t0) == len(pts); allv8 = len(t8) == len(pts)
        stats['all_heard_v0'] += allv0 and bool(pts); stats['all_heard_v8'] += allv8 and bool(pts)
        stats['with_points'] += bool(pts)
        pt = per_task[e['task']]
        pt[0] += len(t0); pt[1] += len(t8); pt[2] += allv0 and bool(pts); pt[3] += allv8 and bool(pts)
        if len(t0) != len(t8):
            rows.append((e['task'], e['run'], e['passed'], pts, [m['parsed'][0] for m in qs], m8, sorted(t0), sorted(t8), confused))
    print(f'== {label} ({agent})')
    print('   measured slot rates (width, slot): ' + ', '.join(f'{k}:{v:.2f}(n={rc[k][0]})' for k, v in sorted(rates.items())))
    for k in sorted(stats): print(f'   {k:28s} {stats[k]:.1f}' if isinstance(stats[k], float) else f'   {k:28s} {stats[k]}')
    if stats['regular']:
        print(f"   slot-model expected reveals: v0 {stats['v0_slot_x400']/400:.1f}  v8 {stats['v8_slot_x400']/400:.1f}")
    better = sum(1 for v in per_task.values() if v[3] > v[2]); worse = sum(1 for v in per_task.values() if v[3] < v[2])
    rb = sum(1 for v in per_task.values() if v[1] > v[0]); rw = sum(1 for v in per_task.values() if v[1] < v[0])
    print(f'   task level (first-held rule): tasks {len(per_task)}; all-heard v8>v0 {better}, v8<v0 {worse}; reveals v8>v0 {rb}, v8<v0 {rw}')
    for r in rows[:30]:
        print('    ', r[0], 'run', r[1], 'passed' if r[2] else 'failed', 'points', r[3], '| v0', r[4], '| v8', r[5], '| told v0', r[6], 'v8', r[7], '| confused', r[8])
if __name__ == '__main__':
    run(D + 'c50.pkl', 'train', 'race 50, train v1 plans (v0 planner = v8 planner)')
    run(D + 'c50.pkl', 'sasu_v8', 'race 50, sasu plans (sensitivity)')
    run(D + 'c49.pkl', 'sasu_v8', 'race 49, sasu plans (sensitivity)')
