"""(1) sasu-derivative cohort. Read-only on harvest-derived eps.pkl + round-1 item counts.
First-message identity with sasu_v8 on the same task (exact string after strip).
  any  : task counts if any of the agent's run first-messages equals any of sasu's run first-messages
  pairs: share of the 4 (agent run x sasu run) pairs with identical first message
  self : sasu run0 vs run1 identity (clone ceiling)
Item count per task: round-1 rc4-alt/r{49,50}.pkl 'items' (max cart lines in passed placed orders, else median lines)."""
import pickle, os, collections, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
R1 = os.path.dirname(HERE)
E = pickle.load(open(os.path.join(HERE, 'eps.pkl'), 'rb'))
CUT = json.load(open(os.path.join(HERE, 'cut.json')))
items = {rn: pickle.load(open(f'{R1}/rc4-alt/r{rn}.pkl', 'rb'))['items'] for rn in (49, 50)}
by = collections.defaultdict(dict)  # (race, agent) -> task -> [ep run0, ep run1]
for e in E:
    by[(e['race'], e['agent'])].setdefault(e['task'], [None, None])[e['run']] = e

def band(rn, t):
    n = items[rn].get(t)
    return 'unknown' if n is None else ('single' if n == 1 else 'multi')

def ident(rn, ag, tasks):
    S = by[(rn, 'sasu_v8')]; A = by[(rn, ag)]
    anyc = pairs = both_msg = none_both = 0; npairs = 0
    for t in tasks:
        ms = [S[t][i]['m1'] for i in (0, 1)]; ma = [A[t][i]['m1'] for i in (0, 1)]
        if all(m is None for m in ms) and all(m is None for m in ma):
            none_both += 1; continue
        both_msg += 1
        if set(m for m in ma if m) & set(m for m in ms if m): anyc += 1
        for x in ma:
            for y in ms:
                npairs += 1; pairs += (x is not None and x == y)
    return anyc, both_msg, pairs / max(1, npairs), none_both

out = {}
for rn in (49, 50):
    agents = sorted({a for (r, a) in by if r == rn})
    tasks = sorted(by[(rn, 'sasu_v8')])
    bands = {b: [t for t in tasks if band(rn, t) == b] for b in ('single', 'multi', 'unknown')}
    S = by[(rn, 'sasu_v8')]
    self_same = sum(1 for t in tasks if S[t][0]['m1'] and S[t][0]['m1'] == S[t][1]['m1'])
    self_den = sum(1 for t in tasks if S[t][0]['m1'] or S[t][1]['m1'])
    print(f"\n=== race {rn}: tasks {len(tasks)}  single {len(bands['single'])}  multi {len(bands['multi'])}  unknown {len(bands['unknown'])} {bands['unknown']}")
    print(f"sasu self (run0 vs run1) first-message identical: {self_same}/{self_den}")
    cut = CUT[str(rn)]
    print(f"cut: survivor-min {cut['smin']} eliminated-max {cut['emax']} boundary survival {cut['tie']}")
    print(f"{'agent':12s} {'any/both-msg':>12s} {'%':>5s} {'pairs':>6s} {'single any':>10s} {'multi any':>10s} | {'score':>5s} {'single':>9s} {'multi':>9s} elim")
    out[rn] = {}
    for ag in agents:
        A = by[(rn, ag)]
        sc = sum(A[t][i]['passed'] for t in tasks for i in (0, 1))
        sp = {b: sum(A[t][i]['passed'] for t in bands[b] for i in (0, 1)) for b in bands}
        a, d, pr, nb = ident(rn, ag, tasks)
        a1, d1, _, _ = ident(rn, ag, bands['single']); a2, d2, _, _ = ident(rn, ag, bands['multi'])
        h = cut['harvested'].get(ag, {})
        assert h.get('eps') == sc, (rn, ag, h, sc)
        out[rn][ag] = dict(score=sc, single=sp['single'], multi=sp['multi'], unknown=sp['unknown'], any=a, den=d, pairs=pr,
                           any_single=a1, den_single=d1, any_multi=a2, den_multi=d2, elim=h.get('elim'), qtype=h.get('qtype'))
        print(f"{ag:12s} {a:4d}/{d:<3d}      {a/d:5.0%} {pr:6.2f} {a1:4d}/{d1:<3d}   {a2:4d}/{d2:<3d}   | {sc:5d} {sp['single']:4d}/{2*len(bands['single']):<3d} {sp['multi']:4d}/{2*len(bands['multi']):<3d} {h.get('elim')} {h.get('qtype')}"
              + (f" unk {sp['unknown']}/{2*len(bands['unknown'])}" if bands['unknown'] else ''))
json.dump(out, open(os.path.join(HERE, 'cohort.json'), 'w'), indent=1)
