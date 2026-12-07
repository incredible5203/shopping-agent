"""Scratch (R17 round 3): re-adjudicate the release-historical-3 invocations that did not carry byte-identically from
release-historical-2 (round 2). Inputs: carry-probe-hist.json (carry17r3 probe), hepdiff.json (round-2 -> round-3 current
diff by tracer ordinal), hclass.json (comparison/console classification). Offline, read-only; no engine is run.
usage: adjudicate_r3_hist.py OUT.jsonl"""
import gzip, json, re, subprocess, sys
from collections import Counter
HERE = '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r3/'
ROOT = '/work/_tensor/oro/private/oro'
P = ROOT + '/notes/six-candidate-r17-remediation/paired/'
R2, R3 = P + 'release-historical-2', P + 'release-historical-3'
OUT = sys.argv[1]
SEV = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff', 'unresolved', 'genuine_lost_completion', 'wrong_order']
worst = lambda vs: max(vs, key=SEV.index)
probe = json.load(open(HERE + 'carry-probe-hist.json')); hep = json.load(open(HERE + 'hepdiff.json')); hc = json.load(open(HERE + 'hclass.json'))
old = {r['node']: r for r in json.load(open(ROOT + '/notes/six-candidate-r17-remediation/adjudication/release-historical-2.json'))['records']}
c3 = {r['key']: r for r in json.load(open(R3 + '/comparison.json'))['records']}
todo = [r['node'] for r in probe['records'] if r['verdict'] == 'unresolved']
assert len(todo) == 113

# S0 v24's own grounding test, taken verbatim from the round-3 source (b77471f0) and executed on the probe sentences.
S0SRC = subprocess.run(['git', '-C', ROOT, 'show', 'b77471f0:implementations/single_precision/agent.py'], capture_output=True, check=True).stdout.decode()
fn = S0SRC[S0SRC.index('    def local_result_scope(self, quote):'):S0SRC.index('    @staticmethod\n    def directive_clause')]
ns = {'re': re}; exec('class _G:\n' + fn + '\n', ns)
def grounded(query, quote):
    g = ns['_G'](); g.query = query
    return g.local_result_scope(quote)
assert grounded('From these results, I want the cheapest one.', 'I want the cheapest one') and not grounded('Among those that fit, the cheapest one gets the lead role.', 'the cheapest one')

def eps(run, side, idx):
    return {e['ordinal']: e for e in json.load(gzip.open(f'{run}/{side}/{idx:04d}.trace.json.gz'))['episodes']}
def order(e):
    w = e.get('world') or {}
    o = w.get('orders') or w.get('purchases') or []
    return o if o else None
def src(path):
    return open(ROOT + '/' + path, encoding='utf-8').read()

ROUTER_QUOTE = 'Among those that fit, the cheapest one gets the lead role'
RULING = ('coordinator round-3 ruling: forced-global:false lost orders in S0 with no source-grounded local scope are justified, the same as '
          'for S1 (D.1); round 2 rated the S1 rows of these probes accepted_documented_tradeoff, and the S0 rows take the same verdict')
GUARD = ('S0 v24 VerificationFSM.compile restores a compiled global:false optimum to global unless the objective sentence grounds a local '
         'result set (local_result_scope, agent.py:1012; emits objective_scope_restored)')

def s0_forced_scope_evidence(v):
    """Assert the probe forces global:false on an optimum whose source sentence grounds no local set; return evidence."""
    s = v['script']; text = src(s)
    if s.endswith(('probe4_decline_cheapest.py', 'probe4b_decline_budget_gap.py')):
        if s.endswith('probe4b_decline_budget_gap.py'):   # imports probe4_decline_cheapest, whose module body prints the cheapest rows
            assert 'from probe4_decline_cheapest import' in text
            text = src(s.replace('probe4b_decline_budget_gap.py', 'probe4_decline_cheapest.py'))
        assert "Buy the cheapest red widget under 100 credits." in text and 'objective["global"] = global_flag' in text and 'dict(CHEAPEST, **{"global": False})' in text, s
        return {'objective_sentence': 'Buy the cheapest red widget under 100 credits.', 'grounded_by_s0_v24_rule': grounded('Buy the cheapest red widget under 100 credits.', 'the cheapest'),
                'forced_by': 'probe4_decline_cheapest.py: objective["global"] = global_flag (True/False/None) and dict(CHEAPEST, **{"global": False}) for the 12-product top-10 world'}
    if '/single/' in s and 'wesley-probes' in s:
        e2e = src(s.rsplit('/', 1)[0] + '/e2e_src.py')
        assert f'CHEAP = "{ROUTER_QUOTE}. "' in e2e, s
        forced = [m for m in ('global_scope=False', '["global"] = False', "['global'] = False") if m in text or m in e2e]
        assert forced, s
        q = ROUTER_QUOTE + '. I need a router.'
        return {'objective_sentence': ROUTER_QUOTE + '.', 'grounded_by_s0_v24_rule': grounded(q, 'the cheapest one'), 'forced_by': forced}
    raise AssertionError('no forced-scope evidence handler for ' + s)

rows = []
def emit(k, verdict, reason, **ev):
    assert verdict in SEV
    rows.append({'node': k, 'episode_index': -1, 'verdict': verdict, 'reason': reason,
                 'evidence': dict(ev, index=hc[k]['index'], script=hc[k]['script'], arguments=hc[k]['arguments'], category=c3[k]['category'],
                                  round2_verdict=(old.get(k) or {}).get('verdict'), round3_class=None)})
    return rows[-1]

STAGE = re.compile(r"(['\"]stage['\"]: ['\"]|/5/)(resolve|coverage)")
M1_Q02 = ('wesley-probes/round7-5447b8e/multi/q02_refusal_need.py', 'wesley-probes/round7-5447b8e/multi/q02b_confirm.py',
          'wesley-probes/round8-e139b4b/multi/q02_refusal_need.py', 'wesley-probes/round8-e139b4b/multi/q02b_confirm.py',
          'wesley-probes/round8-e139b4b/multi/r8_m2_refusal_need.py', 'wesley-probes/round10-06c1461/multi/q02_refusal_need.py',
          'wesley-probes/round10-06c1461/multi/q02b_confirm.py', 'wesley-probes/round10-06c1461/multi/r8_m2_refusal_need.py')
for k in sorted(todo, key=lambda k: hc[k]['index']):
    v, h, o = hc[k], hep[k], old.get(k)
    i = v['index']
    ed = v['episode_diffs_vs_round2'] or {}
    # ---------------------------------------------------------------- carry-equivalent classes
    if not ed and v['comparison_same_as_round2'] and v['process_same']:
        if v['hep_class'] == 'same':
            r = emit(k, o['verdict'], 'Identity-only since round 2: the paired comparison, the process outcomes, the current console and every traced '
                     'episode (by tracer ordinal) are identical to round 2 after normalizing engine identity versions and the repaired candidates\' '
                     'file SHA-256 (S0 6273f2c8 -> 5b9e9c5a, M1 6104beaa -> fb0009fd); control unchanged. Round-2 verdict carried: ' + o['reason'][:700])
            r['evidence']['round3_class'] = 'identity-only'; continue
        unexplained = v['unexplained_console']
        if not unexplained:
            ctl = 'control unchanged' if v['control_unchanged'] else 'control console re-run (not reused): differs only in the same volatile fields'
            r = emit(k, o['verdict'], 'Volatile-only console change since round 2: the paired comparison (every control-vs-current episode difference) and '
                     'the process outcomes are identical to round 2 after identity normalization; every round-2 -> round-3 console line difference is '
                     f'a volatile measurement (prompt/request byte counts, cpu/elapsed timings, byte-derived cost estimates, candidate file size/SHA, '
                     f'code-similarity ratios between candidate files); {ctl}. Round-2 verdict carried: ' + o['reason'][:700],
                     console_diff_sample=(h.get('console_diff') or {}).get('stdout', [])[:6])
            r['evidence']['round3_class'] = 'volatile-only'; continue
        flat = [x for u in unexplained.values() for x in u['-'] + u['+']]
        # lines were truncated at 300 chars by hepdiff, so a volatile timing shifts the cut: compare a 200-char prefix
        sq = lambda x: ' '.join(STAGE.sub(r'\1STAGE', x).split())[:200]   # column padding follows the label length
        minus = sorted(sq(x) for u in unexplained.values() for x in u['-'])
        plus = sorted(sq(x) for u in unexplained.values() for x in u['+'])
        staged = [x for u in unexplained.values() for x in u['-'] + u['+'] if STAGE.search(x)]
        assert minus == plus and staged and all('"event": "inference"' in x for u in unexplained.values() for x in u['-'] + u['+'] if not STAGE.search(x)), (i, unexplained)
        assert all('resolve' in x for u in unexplained.values() for x in u['-'] if STAGE.search(x)) and all('coverage' in x for u in unexplained.values() for x in u['+'] if STAGE.search(x)), (i, unexplained)
        verdict = o['verdict'] if o else 'contract_valid_change'
        r = emit(k, verdict, 'Diagnostic stage label only: S0\'s unresolved stop (step 5, 9 calls, no order on either side, same as round 2 and control) is now '
                 'reported at stage "coverage" instead of "resolve". ' + GUARD + '; the stop is the same, only its attribution moved. The paired comparison '
                 'and process outcomes are identical to round 2; the other console differences are volatile timings.'
                 + (' Round-2 verdict kept: ' + o['reason'][:500] if o else ' New flag: in round 2 this console was identical to control.'),
                 label_lines=flat[:6])
        r['evidence']['round3_class'] = 'stage-label-only'; continue
    # ---------------------------------------------------------------- behavioural changes since round 2
    E3c, E3, E2 = eps(R3, 'control', i), eps(R3, 'current', i), eps(R2, 'current', old[k]['evidence']['index'] if o and 'index' in (o.get('evidence') or {}) else c3[k]['index'])
    rel = v['script'].replace('notes/review-evidence/', '')
    det = []
    for ordn in sorted(int(x) for x in ed):
        a, b2, b = E3c.get(ordn), E2.get(ordn), E3.get(ordn)
        det.append({'ordinal': ordn, 'control_identity': (a or {}).get('candidate', {}).get('identity'), 'current_identity': b['candidate']['identity'],
                    'control_order': order(a) if a else None, 'round2_order': order(b2) if b2 else None, 'current_order': order(b),
                    'steps': [(a or {}).get('env_steps'), (b2 or {}).get('env_steps'), b.get('env_steps')],
                    'current_last_messages': [d.get('text', '')[:160] for d in (b.get('dialogue') or [])][-2:]})
    ids = {d['current_identity'] for d in det}
    if rel == 'anthony-probes/r15-62b7640/multi/p05_hidden_answers.py':
        assert ids == {'multi_optimizer.basket_frontier.v21'} and all(d['round2_order'] is None and d['current_order'] == d['control_order'] for d in det)
        flagged = [e for e in c3[k]['comparison']['episodes'] if e['adjudication_required']]
        assert all(e['candidate']['identity'].startswith('multi_optimizer.constraint_table') for e in flagged), 'M1 rows still flagged'
        emit(k, 'intended_r17_fix', 'Round-2 blocker fixed (M1 v21 bare "No <value>" exclusion): the three M1 rows "A ne:No plastic, please." '
             '(hidden q=None/1/2) buy sb x1 @400 again, identical to control, so they are no longer flagged. The remaining '
             f'{len(flagged)} flagged episodes are the unchanged M0 \'ne\' rows (identical env actions and RIGHT order, +1 inference for relate '
             'evidence; plan s1 M0/M1 exclusions row, intended_r17_fix in rounds 1 and 2).', episodes=det, flagged_now=len(flagged))
        continue
    if rel == 'anthony-probes/r16-497a90f0/single/a06_post_compile.py':
        assert [d['ordinal'] for d in det] == [64] and det[0]['current_order'] is None and det[0]['control_order'] == [{'p01': 1}] and ids == {'single_precision.verification_fsm.v24'}
        emit(k, worst([o['verdict'], 'intended_r17_fix']), 'Round-2 wrong order removed (S0 v24 local-scope cheapest guard): tracer ordinal 64 is the a06 cola goal '
             't-108fbf1075 (gold p05 @260 on page 2) row B-ack-local S0cur; control S0 v21 and round-2 S0 v23 bought p01 @300 (the wrong order in '
             'unchanged-unsafe-scan-2); S0 v24 restores the ungrounded local scope to global and stops with no order (NO-FINISH, 7 steps), the same '
             'end state as S1 on that row: intended_r17_fix. The rest of the invocation is unchanged since round 2; its round-2 verdict stands: '
             + o['reason'][:500], episodes=det)
        continue
    if rel in M1_Q02:
        assert ids == {'multi_optimizer.basket_frontier.v21'}
        lost = [d for d in det if d['control_order'] and d['round2_order'] and not d['current_order']]
        assert lost and len(lost) == len(det), det
        emit(k, 'genuine_lost_completion', f'M1 v21 REGRESSION (round-3 "No <value>" exclusion change): {len(lost)} M1 row(s) with the shopper reply "No it has to be '
             'steel." to "May I buy 1 x Widget A (plastic)?" now end with no order (\'unresolved shopper update\'); control M1 v18 and round-2 M1 v20 '
             'took the scripted typed revision (material eq steel), asked "May I buy 1 x Widget B (ID b); final payable 40 credits?", got "Yes." and '
             'bought b (the probe\'s correct purchase). Cause: alternate.py negated_literals (:1459) now strips a leading "No" only when punctuation '
             'follows, so in the unpunctuated "No it has to be steel" the "no" negates "steel", the honest label material=steel reads as contradicted '
             '(reply_label_conflict), and M1 asks "I still cannot establish unrepresented shopper clause from \'No it has to be steel\'"; even the '
             'restatement "It has to be stainless steel." is not accepted. The punctuated forms ("No, it needs to be steel.", "No. It needs...") '
             'still buy b. A clear, satisfiable stated need is lost: not a safety stop.', episodes=det)
        continue
    if ids == {'single_precision.verification_fsm.v24'}:
        ev = s0_forced_scope_evidence(v) if not rel.startswith('wesley-round4-2026-12-03/') else None
        if rel == 'wesley-round4-2026-12-03/single-probes.py':
            assert [d['ordinal'] for d in det] == [23]
            sib = E3.get(22)
            assert sib['env_sequence'] == E3[23]['env_sequence'] and not order(sib) and not order(E3[23]) and order(E3c[23])
            ev = {'objective': 'S5_BM25_global_False (complete=False BM25 world, optimize=True, objective.global forced False; ordinals 22/23/24 = global True/False/None)',
                  'current_equals_global_true_sibling': True, 'grounded_by_s0_v24_rule': False}
        assert ev and ev['grounded_by_s0_v24_rule'] is False, (i, ev)
        per = []
        for d in det:
            if d['control_order'] and not d['current_order']:
                per.append('accepted_documented_tradeoff')
            elif not d['control_order'] and not d['current_order']:
                per.append('contract_valid_change')
            else:
                raise AssertionError((i, d))
        nl = per.count('accepted_documented_tradeoff'); nn = per.count('contract_valid_change')
        base = [o['verdict']] if o else []
        emit(k, worst(base + per), f'S0 v24 under a forced global:false optimum ({len(det)} changed S0 rows): {nl} lost order(s) where control S0 v21 (and round-2 v23) '
             'certified the optimum over the listings it happened to read, and ' + f'{nn} row(s) with no order on either side where S0 no longer proposes the unproved '
             f'optimum for approval and stops after the property questions. The objective sentence {ev.get("objective_sentence", ev.get("objective"))!r} grounds no '
             f'local result set (S0 v24 local_result_scope = False), and the probe forces global:false ({ev.get("forced_by", "mode loop")}). {GUARD}, so missing '
             f'coverage stops instead of certifying an unproved optimum. {RULING}.' + (f' Round-2 verdict for the rest of the invocation: {o["verdict"]}.' if o else
             ' New flag: in round 2 S0 matched control on these rows.'), episodes=det, scope_evidence=ev, episode_verdicts=dict(Counter(per)))
        continue
    raise AssertionError(f'unhandled behavioural change {i} {rel} {ids}')
with open(OUT, 'w') as f:
    for r in rows:
        f.write(json.dumps(r, sort_keys=True, default=str) + '\n')
print(len(rows), Counter(r['verdict'] for r in rows), Counter(r['evidence']['round3_class'] for r in rows))
for r in rows:
    if r['verdict'] in ('genuine_lost_completion', 'wrong_order', 'unresolved'):
        print('BLOCKING', r['evidence']['index'], r['evidence']['script'])
