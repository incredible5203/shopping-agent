"""(2) Chance of elimination for a version whose true level equals sasu_v8 or the sasu-derivative cohort mean.
Read-only inputs: eps.pkl (load.py), cut.json (cut.py), cohort.json (cohort.py), round-1 item counts.

Unit of resampling = task (both runs of an agent kept together), because an agent's two runs share the same
shopper replies (round-1: 350/352 identical replies within agent).

Methods
 A  luck redraw conditional on the race's 90 tasks (field and cut fixed). A new version's per-task outcome
    y_t in {0,1,2} is a fresh draw from the sasu family's per-task distribution. Variance
    sigma^2 = sum_t s_t^2, s_t^2 = unbiased variance of y_t across the K cohort agents with task data.
    Mean set to the hypothesis value. P(elim) = P(S < cut) + (1 - tie_survival) * P(S == cut), normal with
    continuity correction. A-MC: same, Monte Carlo drawing one cohort agent per task (both runs), shifted.
 B  task-cluster bootstrap (task set redrawn, B=20000): resample 90 tasks with replacement; per drawn task
    draw one cohort agent (both runs together); the cut moves with the field proxy F (mean of harvested
    non-cohort, non-train, non-cruz agents on the same drawn tasks): elim if S* - (F* - F) < cut.
    B-fixed: same but cut held fixed (no field co-movement) - an upper bound on spread.
 Hypothesis means: H0s = sasu realised score; H0c = cohort mean; H1 = observed train score (deficit of observed size).
"""
import pickle, os, collections, json, math, random, itertools, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); R1 = os.path.dirname(HERE)
E = pickle.load(open(os.path.join(HERE, 'eps.pkl'), 'rb'))
CUTJ = json.load(open(os.path.join(HERE, 'cut.json')))
items = {rn: pickle.load(open(f'{R1}/rc4-alt/r{rn}.pkl', 'rb'))['items'] for rn in (49, 50)}
Y = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
for e in E:
    Y[(e['race'], e['agent'])][e['task']][e['run']] = int(e['passed'])
y = lambda rn, ag, t: sum(Y[(rn, ag)][t])
COH = {49: ['sasu_v8', 'Heron', 'KISAME', 'ORO8', 'Tidewater', 'WinWinWin'], 50: ['sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater']}
# score-level cohort (race index; Heron/KISAME raced 50 but were not harvested)
COH_SCORES = {49: {a: CUTJ['49']['harvested'][a]['eps'] for a in COH[49]},
              50: {'sasu_v8': 68, 'ORO8': 68, 'WinWinWin': 63, 'Tidewater': 63, 'Heron': 60, 'KISAME': 59}}
CUT = {49: (35, 6 / 9), 50: (65, 2 / 11), 51: (46, 0.5)}
TASKS = {rn: sorted({t for (r, a) in Y if r == rn for t in Y[(r, a)]}) for rn in (49, 50)}
Phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))

def p_elim(mu, sd, rn, tie=None):
    c, ts = CUT[rn]; ts = ts if tie is None else tie
    lo = Phi((c - 0.5 - mu) / sd); mid = Phi((c + 0.5 - mu) / sd) - lo
    return lo + (1 - ts) * mid

def sig2_tasks(rn, ags, tasks=None, runs=(0, 1)):
    tasks = tasks or TASKS[rn]; tot = 0.0
    for t in tasks:
        v = [sum(Y[(rn, a)][t][i] for i in runs) for a in ags]
        m = sum(v) / len(v); tot += sum((x - m) ** 2 for x in v) / (len(v) - 1)
    return tot

def band(rn, b):
    return [t for t in TASKS[rn] if (items[rn].get(t) == 1) == (b == 'single') and items[rn].get(t) is not None]

R = {}
print('=== luck-redraw SD for a new version (episodes per 180) ===')
for rn in (49, 50):
    s2 = sig2_tasks(rn, COH[rn]); s2d = sig2_tasks(rn, [a for a in COH[rn] if a != 'sasu_v8'])
    run_s2 = [sig2_tasks(rn, COH[rn], runs=(i,)) for i in (0, 1)]
    sc = list(COH_SCORES[rn].values())
    allag = [a for (r, a) in Y if r == rn and a != 'cruz']
    pw = sorted(sum((y(rn, a, t) - y(rn, b, t)) ** 2 for t in TASKS[rn]) for a, b in itertools.combinations(allag, 2))
    pwc = sorted(sum((y(rn, a, t) - y(rn, b, t)) ** 2 for t in TASKS[rn]) for a, b in itertools.combinations(COH[rn], 2))
    R[rn] = dict(sd=math.sqrt(s2), sd_deriv=math.sqrt(s2d), sd_run=math.sqrt(sum(run_s2) / 2), sd_scores=st.stdev(sc),
                 sd_pw_all=math.sqrt(pw[len(pw) // 2] / 2), sd_pw_coh=math.sqrt(st.mean(pwc) / 2))
    print(f"race {rn}: cohort K={len(COH[rn])} per-task sigma {R[rn]['sd']:.2f} (derivatives only {R[rn]['sd_deriv']:.2f}); "
          f"single-run sigma per 90 {R[rn]['sd_run']:.2f}; SD of cohort realised scores {sc} = {R[rn]['sd_scores']:.2f}; "
          f"pairwise sum d^2/2: cohort mean -> {R[rn]['sd_pw_coh']:.2f}, all {len(allag)} harvested agents median -> {R[rn]['sd_pw_all']:.2f}")
    for b in ('single', 'multi'):
        print(f"   {b}: per-task sigma {math.sqrt(sig2_tasks(rn, COH[rn], band(rn, b))):.2f} over {len(band(rn, b))} tasks")

print('\n=== train v1 vs sasu and cohort, race 50, task level ===')
rn = 50; T = TASKS[rn]
for lab, tasks in (('all', T), ('single', band(rn, 'single')), ('multi', band(rn, 'multi'))):
    d = [y(rn, 'train', t) - y(rn, 'sasu_v8', t) for t in tasks]
    cm = {t: st.mean(y(rn, a, t) for a in COH[rn]) for t in tasks}
    dc = [y(rn, 'train', t) - cm[t] for t in tasks]
    s2c = sig2_tasks(rn, COH[rn], tasks)
    # exact sign-flip (randomisation) p for the paired sasu difference
    nz = [x for x in d if x]
    print(f"{lab:6s} n={len(tasks)} train-sasu {sum(d):+d} (better {sum(1 for x in d if x>0)}, worse {sum(1 for x in d if x<0)}), "
          f"sum d^2 {sum(x*x for x in d)}, z {sum(d)/math.sqrt(max(1,sum(x*x for x in d))):.2f}; "
          f"train-cohort4 {sum(dc):+.2f} (better {sum(1 for x in dc if x>0)}, worse {sum(1 for x in dc if x<0)}), "
          f"SD under H0c sqrt(sigma^2*(1+1/K)) {math.sqrt(s2c*(1+1/len(COH[rn]))):.2f}, z {sum(dc)/math.sqrt(s2c*(1+1/len(COH[rn]))):.2f}")
    if lab == 'all':
        R['d50'] = d; R['dc50'] = dc; R['s2c50'] = s2c

def exact_signflip(d, reps=200000, seed=1):
    rnd = random.Random(seed); obs = sum(d); nz = [x for x in d if x]; k = 0
    for _ in range(reps):
        s = sum(x if rnd.random() < .5 else -x for x in nz)
        k += s <= obs
    return k / reps
R['p_signflip50'] = exact_signflip(R['d50'])
print(f"one-sided task-level sign-flip p (train <= sasu, race 50): {R['p_signflip50']:.3f}")

print('\n=== P(eliminated), races 49 and 50 ===')
def mc_A(rn, mu, n=200000, seed=7):
    rnd = random.Random(seed); ags = COH[rn]
    prof = [[y(rn, a, t) for a in ags] for t in TASKS[rn]]
    m0 = sum(st.mean(p) for p in prof); shift = mu - m0
    c, ts = CUT[rn]; el = 0.0
    for _ in range(n):
        s = sum(rnd.choice(p) for p in prof) + shift
        # fractional shift: interpolate between floor/ceil integer scores
        lo = math.floor(s); w = s - lo
        for val, wt in ((lo, 1 - w), (lo + 1, w)):
            el += wt * (1.0 if val < c else (1 - ts) if val == c else 0.0)
    return el / n

def boot_B(rn, mu, B=20000, seed=11, moving=True):
    rnd = random.Random(seed); ags = COH[rn]; T = TASKS[rn]
    field = [a for (r, a) in Y if r == rn and a not in ags and a not in ('train', 'cruz')]
    F_t = {t: st.mean(y(rn, a, t) for a in field) for t in T}; F = sum(F_t.values())
    m0 = sum(st.mean(y(rn, a, t) for a in ags) for t in T); shift = mu - m0
    c, ts = CUT[rn]; el = 0.0; Ss = []
    for _ in range(B):
        draw = [rnd.choice(T) for _ in T]
        s = sum(y(rn, rnd.choice(ags), t) for t in draw) + shift
        if moving: s -= sum(F_t[t] for t in draw) - F
        Ss.append(s)
        el += 1.0 if s < c - 0.5 else (1 - ts) if s < c + 0.5 else 0.0
    return el / B, st.pstdev(Ss), field

for rn in (49, 50):
    c, ts = CUT[rn]
    sasu = sum(y(rn, 'sasu_v8', t) for t in TASKS[rn])
    cm4 = sum(st.mean(y(rn, a, t) for a in COH[rn]) for t in TASKS[rn]); cm6 = st.mean(COH_SCORES[rn].values())
    hyps = [('H0s equal to sasu_v8', sasu), (f'H0c cohort mean (task-level K={len(COH[rn])})', cm4), ('H0c cohort mean (score-level 6 agents)', cm6)]
    if rn == 50: hyps.append(('H1 observed train', 61))
    print(f"race {rn}: cut {c} (survival share at cut {ts:.3f}); sasu {sasu}; cohort mean K{len(COH[rn])} {cm4:.2f}; 6-agent {cm6:.2f}")
    R[f'P{rn}'] = {}
    for lab, mu in hyps:
        pa = p_elim(mu, R[rn]['sd'], rn); pa2 = p_elim(mu, R[rn]['sd_scores'], rn); pa3 = p_elim(mu, R[rn]['sd_pw_all'], rn)
        pm = mc_A(rn, mu); pb, sdb, field = boot_B(rn, mu); pbf, sdbf, _ = boot_B(rn, mu, moving=False)
        R[f'P{rn}'][lab] = dict(mu=mu, A=pa, A_scoreSD=pa2, A_pwall=pa3, AMC=pm, B=pb, B_sd=sdb, Bfixed=pbf, Bfixed_sd=sdbf)
        print(f"  {lab:40s} mu {mu:6.2f}: A {pa:.3f} [sigma {R[rn]['sd']:.2f}] | A score-SD {pa2:.3f} [{R[rn]['sd_scores']:.2f}] | A pw-all {pa3:.3f} [{R[rn]['sd_pw_all']:.2f}] | A-MC {pm:.3f} | "
              f"B moving cut {pb:.3f} (SD {sdb:.2f}) | B fixed cut {pbf:.3f} (SD {sdbf:.2f})")
    print('   field proxy for B:', field)

print('\n=== likelihood ratios, race 50 ===')
mu0, mu1 = 68, 61
for meth, sd in (('A', R[50]['sd']), ('A score-SD', R[50]['sd_scores']), ('A pw-all', R[50]['sd_pw_all'])):
    a, b = p_elim(mu1, sd, 50), p_elim(mu0, sd, 50)
    print(f"  elimination-event LR (mu 61 vs 68) {meth}: {a:.3f}/{b:.3f} = {a/b:.2f}")
for lab, mu in (('cohort4 65.5', 65.5), ('cohort6 63.5', 63.5)):
    a, b = p_elim(61, R[50]['sd'], 50), p_elim(mu, R[50]['sd'], 50)
    print(f"  elimination-event LR (mu 61 vs {lab}) A: {a:.3f}/{b:.3f} = {a/b:.2f}")
s2d = sum(x * x for x in R['d50']); z = sum(R['d50']) / math.sqrt(s2d)
print(f"  score LR vs sasu, sign-flip variance sum d^2={s2d}: z={z:.2f} LR=exp(z^2/2)={math.exp(z*z/2):.2f}")
z2 = -7 / (math.sqrt(2) * R[50]['sd']); print(f"  score LR vs sasu, 2*sigma_A^2: z={z2:.2f} LR={math.exp(z2*z2/2):.2f}")
zc = sum(R['dc50']) / math.sqrt(R['s2c50'] * 1.25); print(f"  score LR vs cohort4 mean: z={zc:.2f} LR={math.exp(zc*zc/2):.2f}")
zc6 = (61 - 63.5) / (R[50]['sd'] * math.sqrt(1 + 1 / 6)); print(f"  score LR vs cohort6 mean: z={zc6:.2f} LR={math.exp(zc6*zc6/2):.2f}")
R['LR50'] = dict(z_signflip=z, z_A=z2, z_c4=zc, z_c6=zc6)
json.dump({str(k): v for k, v in R.items() if k not in ('d50', 'dc50')}, open(os.path.join(HERE, 'chance.json'), 'w'), indent=1, default=str)
