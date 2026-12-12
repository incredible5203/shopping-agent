"""ONE per-task ledger for the 19 race-50 tasks where train v1 (agent_v0) and sasu_v8 differ in passes.
Stage method FD-IM (first divergence, information-matched), applied to the decisive episodes:
  decisive episodes = the losing side's failed episodes; comparator = the winning side's passed episode with the
  least information advantage (fewest requirements heard that the failed episode did not hear).
  dialogue: every winning pass heard (in a shopper reply) a requirement the decisive episode never heard;
  choice:   information equal or better, but the decisive episode never had a field-accepted product for that item in
            its cart (search / reading / selection);
  ending:   information equal or better and an accepted cart (or, on the decline-correct task, the same state as a
            correct decline), but the episode diverged at buy / decline / swap.
  A task's net is split across stages when its decisive episodes differ.
'heard' was read manually from the replies (show.py output) and cross-checked with held50.pkl.
Labels: clean (named fork mechanism, counterfactual supports it), mixed, inherited, luck (= the task's 'reply-luck':
per-agent draw of shopper reply or planner sample under the same code path), unexplained.
Outputs ledger.tsv, ledger.json and the reconciliation with round-1's two ledgers."""
import os, pickle, json, collections, re
HERE = os.path.dirname(os.path.abspath(__file__))
R1 = os.path.join(HERE, '..')
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
items = pickle.load(open(os.path.join(R1, 'paired50', 'itemcount.pkl'), 'rb'))
P = collections.defaultdict(dict)
for e in E: P[(e['agent'], e['task'])][e['run']] = e
def runs(ag, t):
    return ' / '.join(f"r{r}:{'PASS' if e['passed'] else e['cat']}({e['term'][:7]},{e['steps']}st,{len(e['msgs'])}msg)" for r, e in sorted(P[(ag, t)].items()))
def npass(ag, t): return sum(e['passed'] for e in P[(ag, t)].values())
CF = ['Star', 'ORO8', 'WinWinWin', 'Tidewater']
# task: (stage split {stage: net}, label, mechanism, decisive divergence, counterfactual test, grade)
J = {
 't-2c03b695f5': ({'dialogue': -2}, 'luck', 'reply draw (P-D ruled out)',
   'msg2 (ceiling light): train "light type" -> confused (both runs, same text); sasu "light type or material" -> reveals light effects. Neither names the held property; orders identical in all 4 episodes.',
   'sasu-identical msg2 by ORO8/WinWinWin/Tidewater: 0/6 reveal, 0/6 pass; train-identical msg2 by Star: 2/2 reveal, 2/2 pass.', 'MEASURED'),
 't-a437e82a3b': ({'dialogue': -2}, 'luck', 'reply draw (P-D ruled out)',
   'flats material named only in msg3 by BOTH schedules (sasu msg1 "size or color" omits it). train run0 msg3 "color, material or size" named it -> confused; train replies at idx1-3 identical across runs although texts differ (latent confusion draw).',
   'sasu-like msg3 (material in list) by WinWinWin x2, Tidewater x2: 4/4 reveal; ORO8 r1 via msg1 1/1. Within-agent: both-named pairs agree 84% (276/327), so train with sasu questions still fails ~0.84 per episode.', 'MEASURED'),
 't-f58fcc9969': ({'dialogue': -1}, 'clean', 'P-D (coverage_short width cap)',
   'msg1 (tea): train "tea type" alone -> confused; sasu r0 "tea type or dietary needs" -> halal. P-D (1,1,1) gives the tea one property ever.',
   'tea questions naming dietary needs: 5/5 reveal (sasu r0, ORO8 r0, WinWinWin r1, MINATO x2); not naming: 0/10 messages in 9 episodes (incl. Star one-property "tea type" 0/2). Flip prob per episode 0.46-1.0 times P(train plan ranks dietary 2nd) 3/8-1.', 'MEASURED outcome dependence; flip size uncertain'),
 't-12f3979bfb': ({'dialogue': -1}, 'clean', 'P-D (coverage_short width cap)',
   'msg2 (boots): train "closure" alone -> confused (both runs); sasu r1 "closure or material" -> rubber. Hearing rubber <-> pass is 21/21 vs 0/7 field-wide. run0 tea churn+decline comes after the miss.',
   'boots questions naming material: 9/10 reveal across agents (sasu r0 the exception); Star r0 "material" alone 1/1 reveal+pass, Star r1 "closure" alone 0/1. Material is in the sasu-family boots top-2 in 7/8.', 'MEASURED'),
 't-564814e1c6': ({'dialogue': -1}, 'luck', 'reply draw (wording)',
   'train r1 msg2 "light bulb colour or input voltage" -> shopper restated light type; train r0 "material or input voltage" -> 12v. Single-item (P-D inactive); sasu named input voltage at msg3 -> 12v.',
   'same agent, same index, input voltage named 2nd in both runs, different reply; ORO8 x2 / Tidewater r0 (sasu-derivatives) named input voltage at msg3 and got no-preference -> fail.', 'MEASURED'),
 't-db3d2eb042': ({'dialogue': -1}, 'luck', 'reply draw / planner sample',
   'train r0 msg1 "flavor or dietary needs" -> no-preference; sasu "availability or dietary needs" / "tea format or dietary needs" -> caffeine free. Single-item.',
   'ORO8 r0 sent the identical "flavor or dietary needs" -> no-preference (fail); sasu-family fail 5/6.', 'MEASURED'),
 't-7ba534058f': ({'dialogue': -1, 'choice': -1}, 'mixed', 'run0 luck/planner; run1 ruled_out gate on inherited framing-word value',
   'run0: msg1 "size or style" -> no-preference, only 2 messages, bought sasu\'s exact product (style never heard). run1: heard "style showing moccasin", searched "showing moccasin" (0 hits), compared both field-accepted moccasins, never carted, declined at 32.',
   'run0: Tidewater r0 / MINATO r1 asked the same size-first question and recovered later; ORO8 r1 also sent 2 messages; train run1 "style or size" -> reveal at the same index. run1: offline replay (offline/replay_7ba5.py) v0 ruled_out rules out all 10 read listings incl. both accepted under "style: showing moccasin" (with "style: moccasin" it accepts p-7342); sasu has no veto; all 12 non-train episodes with framing-word searches placed orders (sasu-family 4/4).', 'run1 MEASURED offline; run0 INFERRED'),
 't-0ccd06e841': ({'choice': -2}, 'inherited', 'sasu hint-word search ("quick") -> step cap; trigger = reply draw',
   'msg1 reply "...as long as it\'s quick" (train only) -> searches "quick on-die"/"quick", pages to step 35, forced cheapest p-099a. run1 had compared the accepted p-0d39 at step 7.',
   'sasu_v8 got the same template on t-14a4892282, searched "quick", failed; Tidewater searched "quick" 3/3 -> fail; every other episode on this task passed (26/26).', 'MEASURED'),
 't-a1c1bb3d67': ({'choice': -2}, 'luck', 'reply template draw (pointing exclusion misread)',
   'identical observations to step 23; train reply "I\'ve inked anything but ... against material in my notebook" -> searched "ceramic embossed", bought the excluded ceramic; sasu template "Where material goes, I\'m holding out for anything but ..." -> plastic.',
   'templates on this task: "I\'ve inked"/"I\'ll not be shifted on material;" 0/3 pass (incl. Star r0, a non-sasu agent) vs other templates 10/10.', 'MEASURED'),
 't-2b39ddf3c1': ({'ending': -1}, 'clean', 'ruled_out / ruled_hold gate (silence rule)',
   'same no-preference dialogue; train r1 churned accepted listings and declined at 33 with accepted p-42e9 in cart.',
   'faithful replay (rc3-attr/faithful_2b39_run1.out): v0 rules out p-2db2/p-9efd/p-42e9 ("closure: buckle"), ruled_hold ends without buying; sasu has no gate; sasu-family 8/8 and Star 2/2 pass.', 'MEASURED offline'),
 't-49b5b0880c': ({'ending': -1}, 'unexplained', 'buy vs decline at equal information (P-A fill refuted in round 1)',
   'decline-correct task. train r0 and sasu r1 both missed the material need (3-property msg3 -> pacing); train carted and bought, sasu declined.',
   'round-1 replay: sasu\'s own stated_fit/fill_empty_cart pick the same p-08d6; sasu-family 0/8 bought, agent9 2/2 bought.', 'MEASURED negative test'),
 't-5d0106413b': ({'dialogue': +2}, 'mixed', 'planner rewrite (v0 PLAN prompt) + sasu pacing draw',
   'held shape. sasu msg1 "color or size" -> pacing -> narrows to color, size alone, never names shape. train "color or diameter" -> no-preference, names shape later -> rectangle.',
   '"color or size" -> pacing 4/4 (sasu x2, ORO8 r1, WinWinWin r1, all fail); "color or diameter" -> no-preference 5/5; sasu-family planners produce non-"size" openers in 4/8 (3 pass). v0 PLAN prompt drops "its size"; task-level fingerprint sasu-only "size" 3 vs train-only 0 (p=0.25).', 'outcome MEASURED; mechanism INFERRED'),
 't-a1d5911639': ({'dialogue': +1}, 'luck', 'sasu planner sample + pacing',
   'sasu r0 msg2 "toe style or style" -> pacing -> narrows to "toe style", never names style; sasu r1 "style or toe style" -> sandal.',
   'same agent, other run with style first passes; WinWinWin r0 same failure; train both runs hear style.', 'MEASURED'),
 't-bb8b7e4323': ({'dialogue': +1}, 'luck', 'reply draw',
   'sasu r0 msg3 "toe shape, closure or age range" -> no-preference; sasu r1 "color, closure or pattern" -> lace-up.',
   'closure named at msg3 reveals 4/5 in the sasu family; train named it 2/2 at msg3.', 'MEASURED'),
 't-bea985d140': ({'dialogue': +1}, 'luck', 'sasu planner sample',
   'sasu r1 never names light effects (7 properties asked); sasu r0 names it first -> flashing.',
   'sasu-family name light effects 6/8, reveal 6/6.', 'MEASURED'),
 't-e0eb651007': ({'dialogue': +1}, 'luck', 'reply draw',
   'storage type in 3rd slot of msg3: train r0 -> ssd; sasu (both runs, same text) -> no-preference.',
   'storage type 3rd: Tidewater r0 reveal, ORO8 r0 (2nd) no-preference; train r1 never names it and fails.', 'MEASURED'),
 't-3a2ae11311': ({'choice': +1}, 'unexplained', 'sasu selection sample (339 vs 302 listing)',
   'same reveal (glass); sasu r1 carted the 339 listing, the budget fell to 303 at checkout (step 36 of 37), declined.',
   '26 of the other 27 episodes ended with p-08ad (302) in the cart, incl. train x2 and sasu r0 (cruz r0 never carted).', 'MEASURED'),
 't-8eb3779101': ({'choice': +1}, 'luck', 'reply template draw (pointing exclusion)',
   'sasu r0 template "I\'ll not be shifted on plate type; anything but ..." -> bought p-6d16 (the field\'s common wrong pick); train templates "Nowt else will do..." / "Where ... holding out for ...".',
   'field 15/28 pass; template association weak here ("I\'ll not be shifted" 3/4 pass, "Settle for less on plate type" 0/4).', 'MEASURED, weak'),
 't-aab0ad5754': ({'ending': +1}, 'unexplained', 'sasu swap away from accepted cart',
   'identical plate reply; sasu r0 held the exact passing cart (p-db89 x3 + p-387d x2) at step 27, then swapped the plate to the 9-cent plain p-a045 at steps 33-34. Train r0 kept it (only pass in the field, 1/28).',
   'offline replay (offline/replay_aab0.py): v0 verdict_listings also offers p-a045 to the check, so no fork filter explains the difference; sasu r1 missed cl38 (pacing).', 'MEASURED negative test'),
}
rows = []
for t in sorted(J):
    st, lab, mech, div, cf, grade = J[t]
    net = npass('train', t) - npass('sasu_v8', t)
    assert sum(st.values()) == net, (t, st, net)
    rows.append({'task': t, 'items': items[t], 'net': net, 'train': runs('train', t), 'sasu_v8': runs('sasu_v8', t),
                 'cf_passes': {a: npass(a, t) for a in CF}, 'stage': st, 'label': lab, 'mechanism': mech,
                 'divergence': div, 'counterfactual': cf, 'grade': grade})
json.dump(rows, open(os.path.join(HERE, 'ledger.json'), 'w'), indent=1)
with open(os.path.join(HERE, 'ledger.tsv'), 'w') as f:
    f.write('task\titems\tnet\tstage\tlabel\tmechanism\ttrain\tsasu_v8\tStar/ORO8/WinWinWin/Tidewater\tgrade\n')
    for r in rows:
        f.write('\t'.join([r['task'], str(r['items']), '%+d' % r['net'], ','.join(f'{k}{v:+d}' for k, v in r['stage'].items()), r['label'], r['mechanism'], r['train'], r['sasu_v8'], '/'.join(str(v) for v in r['cf_passes'].values()), r['grade']]) + '\n')
print('tasks', len(rows), 'worse', sum(r['net'] < 0 for r in rows), 'better', sum(r['net'] > 0 for r in rows), 'net', sum(r['net'] for r in rows))
stage = collections.Counter(); lab = collections.Counter(); labn = collections.Counter()
for r in rows:
    for k, v in r['stage'].items(): stage[k] += v
    lab[r['label']] += r['net']; labn[r['label']] += 1
print('FD-IM stage net:', dict(stage))
print('label net:', {k: (lab[k], labn[k]) for k in lab})
clean = lab['clean']; mixed = [r for r in rows if r['label'] == 'mixed']
lo = clean + sum(min(0, r['net']) for r in mixed); hi = clean + sum(max(0, r['net']) for r in mixed)
print(f'clean-only fork net {clean:+d}; with mixed fork share in [0, task net]: {lo:+d} .. {hi:+d}')
# ---- reconciliation with round 1
pc = {}
for line in open(os.path.join(R1, 'rc4-alt', 'stage_net.out')):
    m = re.match(r"\('(\w+)', (-?\d+), '(t-[0-9a-f]+)'", line)
    if m: pc[m.group(3)] = (m.group(1), int(m.group(2)))
at = {}
for line in list(open(os.path.join(R1, 'paired50', 'attribution.tsv')))[1:]:
    c = line.rstrip('\n').split('\t'); at[c[0]] = (c[5], int(c[4]), c[7])
def tot(d, f):
    c = collections.Counter()
    for t, v in d.items(): c[f(v)] += v[1]
    return dict(c)
print('round-1 paired_compare (rc4-alt/stage_net.out):', tot(pc, lambda v: v[0]))
print('round-1 attribution.tsv, all rows by first word of stage:', tot(at, lambda v: v[0].split('(')[0].split('+')[0]))
print('round-1 attribution.tsv, fork_specific=yes rows:', tot({t: v for t, v in at.items() if v[2] == 'yes'}, lambda v: v[0].split('(')[0].split('+')[0]))
print('task-level differences vs paired_compare:')
for r in rows:
    mine = ','.join(f'{k}{v:+d}' for k, v in r['stage'].items()); p = pc.get(r['task'])
    if p and (list(r['stage']) != [p[0]]): print('  ', r['task'], 'paired_compare', p, '| FD-IM', mine, '| attribution.tsv', at[r['task']][:2])
