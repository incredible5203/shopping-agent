"""Race 51 (train v2 = agent_v8) from REPORTED public aggregates only (no local item rows):
notes/review-fork2-v11-2026-12-12/race51-and-v11-review_KevinClaude.md lines 9-16:
  sasu_v8 Crucible 27/90, ORO official 23/90 -> 50/180; train v2 Crucible 22/90 (99.80% calls ok),
  tao.bot 17/90 (40.80% calls ok) -> 39/180; survival boundary 25.56% = 46/180 with survivors AND eliminated at 46;
  Crucible pairing 19 both / 60 neither / 8 sasu-only / 3 train-only.
Assumptions (stated, INFERRED):
  - luck-redraw SD for 180 episodes at race-51 pass level: race-49 cohort sigma 2.66 (pass level ~0.23-0.25, like
    race 51's 0.25-0.28); race-50 cohort sigma 3.72 as the wide alternative (pass level 0.36).
  - tie share at 46 unknown -> 0.5 (bounds 0 and 1 shown).
  - outage: any version on our account would have lost L on its tao.bot run. L = 22 - 17 = 5 (additive), with
    SD 2.8 = mean RMS of within-agent run0-run1 score differences in races 49/50 (2.27, 3.22): the no-outage tao.bot
    run is not observed. Proportional alternative: keep 17/22 of a ~25-pass run -> L = 5.7.
  - cohort offset: sasu minus its close-derivative cohort mean (incl. sasu): race 49 45-41.83=3.17, race 50 68-63.5=4.5;
    mean 3.83 (range 2.5-4.5 with the 4-agent race-50 cohort 65.5).
  - H1 'deficit of observed size': Crucible paired -5 per run. Per 180 this is -10 if the per-run expected deficit
    holds on both runs (expectations add), or -6 using 2x22=44 vs sasu's 50 (sasu's 27 was its better run)."""
import math, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
Phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))
C = json.load(open(os.path.join(HERE, 'chance.json')))
SIG = {'r49 sigma': C['49']['sd'], 'r50 sigma': C['50']['sd']}
CUT = 46
def pel(mu, sd, tie_surv=0.5):
    lo = Phi((CUT - 0.5 - mu) / sd); mid = Phi((CUT + 0.5 - mu) / sd) - lo
    return lo + (1 - tie_surv) * mid
L, sdL, Lprop = 5.0, 2.8, 25 * (1 - 17 / 22)
delta = (3.17 + 4.5) / 2
out = {}
for sname, s in SIG.items():
    print(f'--- {sname} = {s:.2f} (outage cases add sdL {sdL} in quadrature)')
    so = math.sqrt(s * s + sdL * sdL)
    rows = [('H0s equal to sasu, no outage', 50, s), ('H0s equal to sasu, outage L=5', 50 - L, so), ('H0s equal to sasu, outage proportional', 50 - Lprop, so),
            ('H0c cohort mean, no outage', 50 - delta, s), ('H0c cohort mean, outage L=5', 50 - delta - L, so),
            ('H1 deficit 10/180, no outage', 40, s), ('H1 deficit 10/180, outage', 35, so),
            ('H1 deficit 6/180, no outage', 44, s), ('H1 deficit 6/180, outage', 39, so)]
    for lab, mu, sd in rows:
        p = pel(mu, sd); p0 = pel(mu, sd, 0.0); p1 = pel(mu, sd, 1.0)
        out[(sname, lab)] = p
        print(f'  {lab:40s} mu {mu:5.2f} sd {sd:.2f}: P(elim) {p:.3f}  [tie all eliminated {p0:.3f}; tie all survive {p1:.3f}]')
    for d in ('10', '6'):
        for oc in ('outage', 'no outage'):
            h1 = out[(sname, f'H1 deficit {d}/180, {oc}')]
            h0 = out[(sname, 'H0s equal to sasu, ' + ('outage L=5' if oc == 'outage' else 'no outage'))]
            h0c = out[(sname, 'H0c cohort mean, ' + ('outage L=5' if oc == 'outage' else 'no outage'))]
            print(f'  elimination-event LR, deficit {d}, {oc}: vs sasu {h1:.3f}/{h0:.3f} = {h1/h0:.2f}; vs cohort {h1/h0c:.2f}')
# score-based LR from the Crucible pairing (task level, one run each, independent reply draws per agent)
b, c = 8, 3; n = b + c
lr_exact = (b / n) ** b * (c / n) ** c / 0.5 ** n
z = (b - c) / math.sqrt(n)
p1 = sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n
print(f'Crucible paired: discordant {b} vs {c}; exact binomial LR at MLE {lr_exact:.2f}; normal z {z:.2f} LR {math.exp(z*z/2):.2f}; one-sided sign p {p1:.3f}')
zc = (5 - delta / 2) / math.sqrt(n)
print(f'vs cohort-adjusted reference (sasu - {delta/2:.2f} per run): z {zc:.2f} LR {math.exp(zc*zc/2):.2f}')
# pooled score LR with races 50 and 51, per-run units
d50, se50 = 7 / 2, math.sqrt(37) / 2
d51, se51 = 5, math.sqrt(11)
w = [1 / se50 ** 2, 1 / se51 ** 2]
dh = (d50 * w[0] + d51 * w[1]) / sum(w); zp = dh * math.sqrt(sum(w))
print(f'pooled vs sasu (per-run deficit): race50 {d50} (SE {se50:.2f}), race51 {d51} (SE {se51:.2f}); common deficit {dh:.2f}/90, z {zp:.2f}, LR {math.exp(zp*zp/2):.2f}, one-sided p {1-Phi(zp):.3f}; '
      f'product of separate max-LRs {math.exp((d50/se50)**2/2)*math.exp((d51/se51)**2/2):.2f}')
c50 = C['LR50']['z_c4']; se50c = 4.16 / 2; d50c = 4.5 / 2; d51c = 5 - delta / 2
w = [1 / se50c ** 2, 1 / se51 ** 2]
dhc = (d50c * w[0] + d51c * w[1]) / sum(w); zpc = dhc * math.sqrt(sum(w))
print(f'pooled vs cohort mean: race50 {d50c:.2f} (SE {se50c:.2f}, cohort4), race51 {d51c:.2f} (SE {se51:.2f}); common {dhc:.2f}/90, z {zpc:.2f}, LR {math.exp(zpc*zpc/2):.2f}, one-sided p {1-Phi(zpc):.3f}')
d50c6, se50c6 = 2.5 / 2, C['50']['sd'] * math.sqrt(1 + 1 / 6) / 2
w = [1 / se50c6 ** 2, 1 / se51 ** 2]
dhc6 = (d50c6 * w[0] + d51c * w[1]) / sum(w); zpc6 = dhc6 * math.sqrt(sum(w))
print(f'pooled vs cohort6 (score-level race 50): race50 {d50c6:.2f} (SE {se50c6:.2f}); common {dhc6:.2f}/90, z {zpc6:.2f}, LR {math.exp(zpc6*zpc6/2):.2f}, one-sided p {1-Phi(zpc6):.3f}')
