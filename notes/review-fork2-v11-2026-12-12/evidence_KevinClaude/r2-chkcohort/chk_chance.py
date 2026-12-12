"""Independent recomputation of P(eliminated), likelihood ratios and pooled tests (r2-chkcohort).
Pure python; reads ep.pkl and cut2.json. Race-51 inputs are the reported figures in
notes/review-fork2-v11-2026-12-12/race51-and-v11-review_KevinClaude.md (lines 9-16)."""
import pickle, os, json, collections, math, random, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
E = pickle.load(open(os.path.join(HERE, 'ep.pkl'), 'rb'))
IDX = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'cut2.json'))).items()}
D = collections.defaultdict(dict)
for e in E:
    D[(e['race'], e['agent'])].setdefault(e['task'], [0, 0])[e['run']] = int(e['passed'])
Phi = lambda x: 0.5 * math.erfc(-x / math.sqrt(2))


def pA(mu, sd, cut, share):
    lo = Phi((cut - 0.5 - mu) / sd); at = Phi((cut + 0.5 - mu) / sd) - lo
    return lo + (1 - share) * at


def p_disc(s, cut, share):
    """elimination prob for a realised (possibly shifted, non-integer) score s, ties at cut get (1-share);
    non-integers are linearly interpolated between the neighbouring integers."""
    f = math.floor(s); w = s - f
    g = lambda v: 1.0 if v < cut else ((1 - share) if v == cut else 0.0)
    return (1 - w) * g(f) + w * g(f + 1)


CUT = {49: (35, 6 / 9), 50: (65, 2 / 11)}
COH = {49: ['sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater', 'Heron', 'KISAME'], 50: ['sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater']}
res = {}
random.seed(20261212)
for rn in (49, 50):
    cut, share = CUT[rn]; coh = COH[rn]; tasks = sorted(D[(rn, 'sasu_v8')])
    y = {a: {t: sum(D[(rn, a)][t]) for t in tasks} for a in D if a[0] == rn for a in [a[1]]}
    sig = math.sqrt(sum(st.variance([y[a][t] for a in coh]) for t in tasks))
    cmean = st.mean(sum(y[a].values()) for a in coh)
    six = st.mean(IDX[rn][a]['eps'] for a in ['sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater', 'Heron', 'KISAME'])
    field = [a for a in y if a not in coh + ['train', 'cruz']]
    print(f"\n=== race {rn}: cut {cut} share {share:.3f} sigma {sig:.3f} cohort mean {cmean:.2f} 6-agent mean {six:.2f}; field proxy {field}")
    hyps = [('H0s sasu', IDX[rn]['sasu_v8']['eps']), ('H0c cohort-K', cmean), ('H0c 6-agent', six)] + ([('H1 train', 61)] if rn == 50 else [])
    # A-MC: per task draw one cohort agent (both runs together); shift to mu
    NMC = 200000
    ytab = [[y[a][t] for a in coh] for t in tasks]
    mc = []
    for _ in range(NMC):
        mc.append(sum(random.choice(r) for r in ytab))
    sd_mc = st.pstdev(mc)
    # B: task-cluster bootstrap, one cohort agent per task, cut moved by field proxy
    NB = 20000
    fobs = st.mean(sum(y[f].values()) for f in field)
    bs = []; bsf = []
    for _ in range(NB):
        ts = [random.randrange(len(tasks)) for _ in tasks]
        s = sum(random.choice(ytab[i]) for i in ts)
        cm = st.mean(sum(ytab[i][k] for i in ts) for k in range(len(coh)))
        fb = st.mean(sum(y[f][tasks[i]] for i in ts) for f in field)
        bs.append((s, cm, fb))
    # B moving cut: S_b - cohortmean_obs + mu compared with cut + (fb - fobs)
    dev_moving = [s - cmean - (fb - fobs) for s, cm, fb in bs]
    dev_fixed = [s - cmean for s, cm, fb in bs]
    print(f"   SDs: A sigma {sig:.2f}; A-MC {sd_mc:.2f} (= sqrt(3/4)? ratio {sd_mc/sig:.3f}); B moving {st.pstdev(dev_moving):.2f}; B fixed {st.pstdev(dev_fixed):.2f}")
    res[rn] = {}
    for name, mu in hyps:
        a = pA(mu, sig, cut, share)
        a_mc = st.mean(p_disc(s - cmean + mu, cut, share) for s in mc[:50000])
        a_mc_r = st.mean((1.0 if round(s - cmean + mu) < cut else (1 - share) if round(s - cmean + mu) == cut else 0.0) for s in mc[:50000])
        b_mov = st.mean(p_disc(d + mu - (cut - cut), cut, share) for d in dev_moving)
        b_fix = st.mean(p_disc(d + mu, cut, share) for d in dev_fixed)
        a_ssd = pA(mu, 3.83 if rn == 50 else 2.14, cut, share)
        a_pw = pA(mu, 4.64 if rn == 50 else 3.16, cut, share)
        res[rn][name] = dict(A=a, AMC=a_mc, Bm=b_mov, Bf=b_fix, Assd=a_ssd, Apw=a_pw)
        print(f"   {name:13s} mu {mu:6.2f}: A {a:.3f} | A scoreSD {a_ssd:.3f} | A pw {a_pw:.3f} | A-MC interp {a_mc:.3f} round {a_mc_r:.3f} | B moving {b_mov:.3f} | B fixed {b_fix:.3f}")
r = res[50]
print('\nrace-50 elimination-event LR (A): vs sasu %.2f, vs cohort4 %.2f, vs cohort6 %.2f; scoreSD vs sasu %.2f; pw vs sasu %.2f; B moving vs sasu %.2f' % (
    r['H1 train']['A'] / r['H0s sasu']['A'], r['H1 train']['A'] / r['H0c cohort-K']['A'], r['H1 train']['A'] / r['H0c 6-agent']['A'],
    r['H1 train']['Assd'] / r['H0s sasu']['Assd'], r['H1 train']['Apw'] / r['H0s sasu']['Apw'], r['H1 train']['Bm'] / r['H0s sasu']['Bm']))
sig50 = math.sqrt(sum(st.variance([sum(D[(50, a)][t]) for a in COH[50]]) for t in sorted(D[(50, 'sasu_v8')])))
for lab, z in [('sign-flip sum d^2=37', -7 / math.sqrt(37)), ('2 sigma^2', -7 / (math.sqrt(2) * sig50)),
               ('cohort4', -4.5 / (sig50 * math.sqrt(1.25))), ('cohort6', -2.5 / (sig50 * math.sqrt(7 / 6)))]:
    print(f"   score LR {lab}: z {z:.2f} LR {math.exp(z*z/2):.2f}")

# ---------------- race 51 (reported inputs) ----------------
print('\n=== race 51 (reported: sasu 27+23=50; train 22+17=39; cut 46; share unknown -> 0.5 and bounds)')
L, sdL = 5.0, 2.8
offset = st.mean([45 - st.mean([45, 43, 42, 42, 40, 39]), 68 - 63.5])
print(f"   cohort offset {offset:.3f} -> cohort mu {50-offset:.2f}; proportional loss {25*5/22:.2f}")
for sg in (2.66, 3.72):
    so = math.sqrt(sg * sg + sdL * sdL)
    rows = [('sasu no outage', 50, sg), ('sasu outage', 45, so), ('sasu outage prop', 50 - 25 * 5 / 22, so),
            ('cohort no outage', 50 - offset, sg), ('cohort outage', 45 - offset, so),
            ('H1 d10 no outage', 40, sg), ('H1 d10 outage', 35, so), ('H1 d6 no outage', 44, sg), ('H1 d6 outage', 39, so)]
    P = {}
    for nm, mu, sd in rows:
        P[nm] = pA(mu, sd, 46, 0.5)
        print(f"   sigma {sg}: {nm:18s} mu {mu:6.2f} sd {sd:.2f} P {P[nm]:.3f} [ties elim {pA(mu, sd, 46, 0.0):.3f}, ties survive {pA(mu, sd, 46, 1.0):.3f}]")
    print(f"   LR d10 outage vs sasu {P['H1 d10 outage']/P['sasu outage']:.2f} vs cohort {P['H1 d10 outage']/P['cohort outage']:.2f}; d6 outage vs sasu {P['H1 d6 outage']/P['sasu outage']:.2f} vs cohort {P['H1 d6 outage']/P['cohort outage']:.2f}")
    print(f"   LR no outage d10 vs sasu {P['H1 d10 no outage']/P['sasu no outage']:.2f} vs cohort {P['H1 d10 no outage']/P['cohort no outage']:.2f}; d6 vs sasu {P['H1 d6 no outage']/P['sasu no outage']:.2f} vs cohort {P['H1 d6 no outage']/P['cohort no outage']:.2f}")
    lr50 = r['H1 train']['A'] / r['H0s sasu']['A']
    print(f"   pooled elim LR vs sasu d10 {lr50*P['H1 d10 outage']/P['sasu outage']:.2f} d6 {lr50*P['H1 d6 outage']/P['sasu outage']:.2f}; vs cohort4 {r['H1 train']['A']/r['H0c cohort-K']['A']*P['H1 d10 outage']/P['cohort outage']:.2f} cohort6 {r['H1 train']['A']/r['H0c 6-agent']['A']*P['H1 d10 outage']/P['cohort outage']:.2f}")
    print(f"   P(both elim | sasu) {r['H0s sasu']['A']*P['sasu outage']:.3f}; | cohort4 {r['H0c cohort-K']['A']*P['cohort outage']:.3f}; | cohort6 {r['H0c 6-agent']['A']*P['cohort outage']:.3f}")

# Crucible pairing 19/60/8/3
n, k = 11, 8
lr_bin = ((k / n) ** k * ((n - k) / n) ** (n - k)) / 0.5 ** n
z = (8 - 3) / math.sqrt(11)
p_sign = sum(math.comb(11, i) for i in range(8, 12)) / 2 ** 11
zc = (5 - offset / 2) / math.sqrt(11)
print(f"\nCrucible pairing: exact binomial LR {lr_bin:.2f}; normal z {z:.2f} LR {math.exp(z*z/2):.2f}; one-sided sign p {p_sign:.3f}; cohort-adjusted (sasu - {offset/2:.2f}/run) z {zc:.2f} LR {math.exp(zc*zc/2):.2f}")


def pool(est):
    w = [1 / s ** 2 for _, s in est]; d = sum(wi * e for wi, (e, _) in zip(w, est)) / sum(w); se = 1 / math.sqrt(sum(w))
    zz = d / se
    return d, zz, math.exp(zz * zz / 2), 0.5 * math.erfc(zz / math.sqrt(2))


for lab, est in [('vs sasu', [(3.5, math.sqrt(37) / 2), (5, math.sqrt(11))]),
                 ('vs cohort4', [(4.5 / 2, sig50 * math.sqrt(1.25) / 2), (5 - offset / 2, math.sqrt(11))]),
                 ('vs cohort6', [(2.5 / 2, sig50 * math.sqrt(7 / 6) / 2), (5 - offset / 2, math.sqrt(11))])]:
    d, zz, lr, p = pool(est)
    print(f"pooled {lab}: inputs {[(round(e,2), round(s,2)) for e, s in est]} -> common deficit {d:.2f}/90 z {zz:.2f} LR {lr:.2f} one-sided p {p:.3f}")
