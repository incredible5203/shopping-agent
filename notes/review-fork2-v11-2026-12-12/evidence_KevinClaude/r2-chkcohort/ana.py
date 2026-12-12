"""Independent recomputation (r2-chkcohort): first-message identity, scores, bands, run structure, luck SD,
train vs sasu/cohort, field context, sasu vs derivatives. Pure python, reads ep.pkl, band.json, cut2.json."""
import pickle, os, json, collections, math, itertools, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
E = pickle.load(open(os.path.join(HERE, 'ep.pkl'), 'rb'))
BAND = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'band.json'))).items()}
IDX = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'cut2.json'))).items()}
D = collections.defaultdict(dict)  # (race, agent) -> task -> [ep0, ep1]
for e in E:
    D[(e['race'], e['agent'])].setdefault(e['task'], [None, None])[e['run']] = e
OUT = {}


def bandof(rn, t, ambiguous_single=True):
    n = BAND[rn][t]
    if n is None: return 'unknown'
    if n == 1 or (ambiguous_single and n == 1.5): return 'single'  # 1.5 = median of {1,2} on a no-pass task (round-1 convention: single)
    return 'multi'


def y(rn, a, t):
    return sum(ep['passed'] for ep in D[(rn, a)][t])


for rn in (49, 50):
    agents = sorted(a for (r, a) in D if r == rn)
    tasks = sorted(D[(rn, 'sasu_v8')])
    B = {b: [t for t in tasks if bandof(rn, t) == b] for b in ('single', 'multi', 'unknown')}
    print(f"\n######## race {rn}: tasks {len(tasks)} single {len(B['single'])} multi {len(B['multi'])} unknown {B['unknown']}")
    nomsg = collections.Counter((a, t) for a in agents for t in tasks for ep in D[(rn, a)][t] if ep['m1'] is None)
    notask = [(a, t) for a in agents for t in tasks if all(ep['m1'] is None for ep in D[(rn, a)][t])]
    print(f"episodes without any agent message: {sum(nomsg.values())}; agent-tasks with no message in either run: {len(notask)}")
    S = D[(rn, 'sasu_v8')]
    self_id = sum(1 for t in tasks if S[t][0]['m1'] is not None and S[t][0]['m1'] == S[t][1]['m1'])
    print(f"sasu run0 vs run1 identical first message: {self_id}/90 = {self_id/90:.3f}")

    def ident(a, b, ts):
        anyc = 0; pr = 0
        for t in ts:
            ma = [ep['m1'] for ep in D[(rn, a)][t]]; mb = [ep['m1'] for ep in D[(rn, b)][t]]
            if set(x for x in ma if x) & set(x for x in mb if x): anyc += 1
            pr += sum(1 for x in ma for z in mb if x is not None and x == z)
        return anyc, pr / (4 * len(ts)) if ts else float('nan')

    OUT[rn] = {}
    print(f"{'agent':12s} {'any':>4s} {'pair':>5s} {'s-any':>5s} {'m-any':>5s} | score single multi unk | idx-eps elim")
    for a in agents:
        an, pr = ident(a, 'sasu_v8', tasks)
        a1, _ = ident(a, 'sasu_v8', B['single']); a2, _ = ident(a, 'sasu_v8', B['multi'])
        sc = sum(y(rn, a, t) for t in tasks)
        sb = {b: sum(y(rn, a, t) for t in B[b]) for b in B}
        ix = IDX[rn].get(a, {})
        OUT[rn][a] = dict(any=an, pair=pr, any_s=a1, any_m=a2, score=sc, single=sb['single'], multi=sb['multi'], unk=sb['unknown'])
        print(f"{a:12s} {an:4d} {pr:5.3f} {a1:5d} {a2:5d} | {sc:5d} {sb['single']:3d}/{2*len(B['single'])} {sb['multi']:3d}/{2*len(B['multi'])} {sb['unknown']}/{2*len(B['unknown'])} | {ix.get('eps')} {ix.get('elim')}")
    # alt band convention
    B2 = {b: [t for t in tasks if bandof(rn, t, False) == b] for b in ('single', 'multi')}
    if B2['single'] != B['single']:
        print(f"  (alt band: ambiguous 1.5-line task as multi -> single {len(B2['single'])} multi {len(B2['multi'])})")
    # matrix of 'any' identity
    print('matrix any-identity (diag = run0 vs run1):')
    print(' ' * 12 + ''.join(f"{a[:5]:>6s}" for a in agents))
    for a in agents:
        row = []
        for b in agents:
            if a == b:
                row.append(sum(1 for t in tasks if D[(rn, a)][t][0]['m1'] is not None and D[(rn, a)][t][0]['m1'] == D[(rn, a)][t][1]['m1']))
            else:
                row.append(ident(a, b, tasks)[0])
        print(f"{a:12s}" + ''.join(f"{v:6d}" for v in row))
    if rn == 50:
        for b in ('single', 'multi'):
            print(f"train~Star any identity {b}: {ident('train', 'Star', B[b])[0]}/{len(B[b])}")
        print('train nearest neighbours:', sorted(((ident('train', b, tasks)[0], b) for b in agents if b != 'train'), reverse=True)[:4])
    # within-agent run structure
    diffs = []
    for a in agents:
        same = sum(1 for t in tasks if D[(rn, a)][t][0]['passed'] == D[(rn, a)][t][1]['passed'])
        r0 = sum(D[(rn, a)][t][0]['passed'] for t in tasks); r1 = sum(D[(rn, a)][t][1]['passed'] for t in tasks)
        if a != 'cruz': diffs.append(r0 - r1); OUT[rn][a]['same'] = same
        print(f"  runs {a:12s} same-outcome {same}/90 run0 {r0} run1 {r1}")
    print(f"  run0-run1 diffs excl cruz {diffs}: RMS {math.sqrt(sum(d*d for d in diffs)/len(diffs)):.2f}; same-outcome range {min(OUT[rn][a]['same'] for a in agents if a!='cruz')}-{max(OUT[rn][a]['same'] for a in agents if a!='cruz')}")

    # luck SD
    coh = ['sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater'] + (['Heron', 'KISAME'] if rn == 49 else [])
    def sig2(ag, ts):
        return sum(st.variance([y(rn, a, t) for a in ag]) for t in ts)
    s_all = math.sqrt(sig2(coh, tasks)); s_der = math.sqrt(sig2([a for a in coh if a != 'sasu_v8'], tasks))
    # single-run per 90: variance across the 2K agent-runs of 0/1 outcome per task
    s_run = math.sqrt(sum(st.variance([int(ep['passed']) for a in coh for ep in D[(rn, a)][t]]) for t in tasks))
    s_run_b = math.sqrt(sum(st.variance([int(D[(rn, a)][t][0]['passed']) for a in coh]) for t in tasks))
    idx_scores = [IDX[rn][a]['eps'] for a in ['sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater', 'Heron', 'KISAME']]
    print(f"luck SD: cohort K={len(coh)} per-task sigma {s_all:.2f}; derivatives only {s_der:.2f}; single-run (2K agent-runs pooled) {s_run:.2f}; run0-only {s_run_b:.2f}; SD of 6 realised index scores {idx_scores} = {st.stdev(idx_scores):.2f}")
    for b in ('single', 'multi'):
        print(f"   band {b}: sigma {math.sqrt(sig2(coh, B[b])):.2f} over {len(B[b])} tasks")
    pw = lambda a, b: math.sqrt(sum((y(rn, a, t) - y(rn, b, t)) ** 2 for t in tasks) / 2)
    cohpw = [pw(a, b) ** 2 for a, b in itertools.combinations(coh, 2)]
    allag = [a for a in agents if a != 'cruz']
    allpw = [pw(a, b) for a, b in itertools.combinations(allag, 2)]
    print(f"   pairwise sum d^2/2: cohort mean -> sqrt {math.sqrt(st.mean(cohpw)):.2f}; all {len(allag)} non-cruz agents median sqrt {st.median(allpw):.2f}")
    OUT[rn]['_sigma'] = s_all; OUT[rn]['_coh'] = coh; OUT[rn]['_band_sig'] = {b: math.sqrt(sig2(coh, B[b])) for b in ('single', 'multi')}

    # sasu vs derivatives (index scores)
    der = [IDX[rn][a]['eps'] for a in ['ORO8', 'WinWinWin', 'Tidewater', 'Heron', 'KISAME']]
    m = st.mean(der); sd = s_all * math.sqrt(1 + 1 / len(der)); z = (IDX[rn]['sasu_v8']['eps'] - m) / sd
    print(f"sasu {IDX[rn]['sasu_v8']['eps']} vs 5 derivatives {der} mean {m:.2f}: +{IDX[rn]['sasu_v8']['eps']-m:.2f}, SD sigma*sqrt(1+1/5) {sd:.2f} z {z:.2f} p {0.5*math.erfc(z/math.sqrt(2)):.3f}; derivative score SD {st.stdev(der):.2f}")
    if rn == 50:
        der3 = [OUT[50][a]['score'] for a in ['ORO8', 'WinWinWin', 'Tidewater']]
        m3 = st.mean(der3); sd3 = s_all * math.sqrt(1 + 1 / 3)
        print(f"   vs 3 harvested derivatives mean {m3:.2f}: +{68-m3:.2f} z {(68-m3)/sd3:.2f}")

# race-50 train vs sasu and cohort
rn = 50; tasks = sorted(D[(rn, 'sasu_v8')]); coh = OUT[50]['_coh']; sig = OUT[50]['_sigma']
B = {b: [t for t in tasks if bandof(rn, t) == b] for b in ('single', 'multi')}
B['all'] = tasks
print('\n######## train v1 vs sasu / cohort4 (race 50)')
for b in ('all', 'single', 'multi'):
    ts = B[b]
    d = [y(rn, 'train', t) - y(rn, 'sasu_v8', t) for t in ts]
    dc = [y(rn, 'train', t) - st.mean(y(rn, a, t) for a in coh) for t in ts]
    sg = sig if b == 'all' else OUT[50]['_band_sig'][b]
    sdc = sg * math.sqrt(1 + 1 / len(coh))
    print(f"{b:6s} n={len(ts)} train-sasu {sum(d):+d} (better {sum(x>0 for x in d)}, worse {sum(x<0 for x in d)}) sum d^2 {sum(x*x for x in d)} z {sum(d)/math.sqrt(sum(x*x for x in d)):.2f} | "
          f"train-cohort4 {sum(dc):+.2f} (better {sum(x>1e-9 for x in dc)}, worse {sum(x<-1e-9 for x in dc)}) SD {sdc:.2f} z {sum(dc)/sdc:.2f}")
    if b == 'all':
        # exact one-sided sign-flip p for sum <= observed
        dist = collections.Counter({0: 1})
        for x in d:
            if x == 0: continue
            nd = collections.Counter()
            for s, c in dist.items(): nd[s + x] += c; nd[s - x] += c
            dist = nd
        tot = sum(dist.values()); p = sum(c for s, c in dist.items() if s <= sum(d)) / tot
        print(f"   exact one-sided sign-flip p(sum <= {sum(d)}) = {p:.3f}")
# cohort means
s6 = [IDX[50][a]['eps'] for a in ['sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater', 'Heron', 'KISAME']]
s4 = [OUT[50][a]['score'] for a in coh]
print(f"cohort6 mean {st.mean(s6):.2f} train-61 {61-st.mean(s6):+.2f} z {(61-st.mean(s6))/(sig*math.sqrt(1+1/6)):.2f}; derivatives-only (5) mean {st.mean(s6[1:]):.2f} diff {61-st.mean(s6[1:]):+.2f}")
print(f"cohort4 mean {st.mean(s4):.2f}; single {st.mean(OUT[50][a]['single'] for a in coh):.2f} multi {st.mean(OUT[50][a]['multi'] for a in coh):.2f}")
fam8 = [IDX[50][a]['eps'] for a in ['ORO8', 'WinWinWin', 'Tidewater', 'Heron', 'KISAME', 'silver', 'MAGIC', 'Lenovo']]
print(f"wider family (8, excl sasu): {fam8} mean {st.mean(fam8):.2f}, survived {sum(not IDX[50][a]['elim'] for a in ['ORO8', 'WinWinWin', 'Tidewater', 'Heron', 'KISAME', 'silver', 'MAGIC', 'Lenovo'])}")
c49 = ['sasu_v8', 'Tidewater', 'ORO8', 'WinWinWin', 'Heron', 'KISAME']
print(f"race-49 cohort6 mean {st.mean(OUT[49][a]['score'] for a in c49):.2f} single {st.mean(OUT[49][a]['single'] for a in c49):.2f} multi {st.mean(OUT[49][a]['multi'] for a in c49):.2f}")
# field context multi
m4 = st.mean(OUT[50][a]['multi'] for a in coh)
others = [a for a in OUT[50] if not a.startswith('_') and a not in coh + ['train', 'cruz']]
md = {a: OUT[50][a]['multi'] - m4 for a in others}
print(f"field multi diffs vs cohort4 ({len(others)} others): {md}; mean {st.mean(md.values()):.2f} SD {st.stdev(md.values()):.2f}; train {OUT[50]['train']['multi']-m4:+.2f} -> {(OUT[50]['train']['multi']-m4)/st.stdev(md.values()):.2f} SD")
for a in ('MINATO', 'Star'):
    print(f"   {a}: multi {OUT[50][a]['multi']}/98 index eps {IDX[50][a]['eps']} elim {IDX[50][a]['elim']}")
json.dump({str(k): {a: v for a, v in d.items()} for k, d in OUT.items()}, open(os.path.join(HERE, 'ana.json'), 'w'), indent=1, default=str)
