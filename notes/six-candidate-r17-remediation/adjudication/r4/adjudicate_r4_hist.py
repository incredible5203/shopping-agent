"""Scratch (R17 round 4): re-adjudicate the release-historical-4 invocations that did not carry byte-identically from
release-historical-3 (round 3). Inputs: carry-probe-hist.json (carry17rN probe), hepdiff.json (round-3 -> round-4 current
diff by tracer ordinal), hclass.json (comparison/console classification). Offline, read-only; no engine is run.
usage: adjudicate_r3_hist.py OUT.jsonl"""
import gzip, json, re, subprocess, sys
from collections import Counter
HERE = '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r4/'
ROOT = '/work/_tensor/oro/private/oro'
P = ROOT + '/notes/six-candidate-r17-remediation/paired/'
R2, R3 = P + 'release-historical-3', P + 'release-historical-4'   # R2 = previous round, R3 = this round
OUT = sys.argv[1]
SEV = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff', 'unresolved', 'genuine_lost_completion', 'wrong_order']
worst = lambda vs: max(vs, key=SEV.index)
probe = json.load(open(HERE + 'carry-probe-hist.json')); hep = json.load(open(HERE + 'hepdiff.json')); hc = json.load(open(HERE + 'hclass.json'))
old = {r['node']: r for r in json.load(open(ROOT + '/notes/six-candidate-r17-remediation/adjudication/release-historical-3.json'))['records']}
c3 = {r['key']: r for r in json.load(open(R3 + '/comparison.json'))['records']}
todo = [r['node'] for r in probe['records'] if r['verdict'] == 'unresolved']
R2V = {r['node']: r for r in json.load(open(ROOT + '/notes/six-candidate-r17-remediation/adjudication/release-historical-2.json'))['records']}
sys.path.insert(0, HERE)
import candhash17  # noqa: E402
CHANGED = candhash17.changed(R2, R3)[2]
CHG = ', '.join(f'{k} {a[:8]} -> {b[:8]}' for k, (a, b) in CHANGED.items())
unhandled = []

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
                                  round3_verdict=(old.get(k) or {}).get('verdict'), round4_class=None)})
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
    if o is None and k in R2V and not ed and v['comparison_same_as_round2'] and v['process_same']:
        # not flagged in round 3 (its console happened to match control there), flagged again now: use the round-2 record
        o = dict(R2V[k], reason='[round-2 record; this key was not flagged in round 3] ' + R2V[k]['reason'])
    # ---------------------------------------------------------------- carry-equivalent classes
    if not ed and v['comparison_same_as_round2'] and v['process_same']:
        if v['hep_class'] == 'same':
            r = emit(k, o['verdict'], 'Identity-only since round 3: the paired comparison, the process outcomes, the current console and every traced '
                     'episode (by tracer ordinal) are identical to round 3 after normalizing engine identity versions and the repaired candidates\' '
                     f'file SHA-256 ({CHG}); control unchanged. Round-3 verdict carried: ' + o['reason'][:700])
            r['evidence']['round4_class'] = 'identity-only'; continue
        unexplained = v['unexplained_console']
        if not unexplained:
            ctl = 'control unchanged' if v['control_unchanged'] else 'control console re-run (not reused): differs only in the same volatile fields'
            r = emit(k, o['verdict'], 'Volatile-only console change since round 3: the paired comparison (every control-vs-current episode difference) and '
                     'the process outcomes are identical to round 3 after identity normalization; every round-3 -> round-4 console line difference is '
                     f'a volatile measurement (prompt/request byte counts, cpu/elapsed timings, byte-derived cost estimates, candidate file size/SHA, '
                     f'code-similarity ratios between candidate files); {ctl}. Round-3 verdict carried: ' + o['reason'][:700],
                     console_diff_sample=(h.get('console_diff') or {}).get('stdout', [])[:6])
            r['evidence']['round4_class'] = 'volatile-only'; continue
        unhandled.append({'index': i, 'script': v['script'], 'unexplained_console': unexplained})
        r = emit(k, 'unresolved', 'console change since round 3 beyond identity/volatile fields; not yet adjudicated', unexplained=unexplained)
        r['evidence']['round4_class'] = 'console-unexplained'; continue
    # ---------------------------------------------------------------- behavioural changes since round 3
    E3c, E3, E2 = eps(R3, 'control', i), eps(R3, 'current', i), eps(R2, 'current', old[k]['evidence']['index'] if o and 'index' in (o.get('evidence') or {}) else c3[k]['index'])
    rel = v['script'].replace('notes/review-evidence/', '')
    det = []
    for ordn in sorted(int(x) for x in ed):
        a, b2, b = E3c.get(ordn), E2.get(ordn), E3.get(ordn)
        det.append({'ordinal': ordn, 'control_identity': (a or {}).get('candidate', {}).get('identity'), 'current_identity': b['candidate']['identity'],
                    'control_order': order(a) if a else None, 'previous_round_order': order(b2) if b2 else None, 'current_order': order(b),
                    'steps': [(a or {}).get('env_steps'), (b2 or {}).get('env_steps'), b.get('env_steps')],
                    'current_last_messages': [d.get('text', '')[:160] for d in (b.get('dialogue') or [])][-2:]})
    ids = {d['current_identity'] for d in det}
    if rel in M1_Q02:
        # round-3 regression: M1 v21 lost b after the unpunctuated 'No it has to be steel.'; round 4 (M1 v22) must restore it
        restored = [d for d in det if d['current_order'] and d['current_order'] == d['control_order'] and not d['previous_round_order']]
        if ids == {'multi_optimizer.basket_frontier.v22'} and len(restored) == len(det):
            flagged = [e for e in c3[k]['comparison']['episodes'] if e['adjudication_required']]
            fl_ids = Counter(e['candidate']['identity'] for e in flagged)
            r2v = R2V[k]
            assert all(x.startswith('multi_optimizer.constraint_table') for x in fl_ids), fl_ids
            emit(k, r2v['verdict'], f'Round-3 blocker fixed (M1 v22 unpunctuated "No <clause>"): the {len(restored)} M1 row(s) answered "No it has to be steel." '
                 'again take the typed revision material=steel, ask for and get approval for Widget B and buy b, identical to control, so they are no '
                 f'longer flagged. The remaining {len(flagged)} flagged episodes are the M0 rows unchanged since round 2; the round-2 verdict for them '
                 f'stands ({r2v["verdict"]}): ' + r2v['reason'][:500], episodes=det, flagged_now=len(flagged), flagged_identities=dict(fl_ids))
            continue
    unhandled.append({'index': i, 'script': rel, 'ids': sorted(ids), 'episodes': det})
    emit(k, 'unresolved', 'behavioural change since round 3 not yet adjudicated', episodes=det)
with open(OUT, 'w') as f:
    for r in rows:
        f.write(json.dumps(r, sort_keys=True, default=str) + '\n')
print(len(rows), Counter(r['verdict'] for r in rows), Counter(r['evidence']['round4_class'] for r in rows))
for r in rows:
    if r['verdict'] in ('genuine_lost_completion', 'wrong_order', 'unresolved'):
        print('BLOCKING', r['evidence']['index'], r['evidence']['script'])
json.dump(unhandled, open(HERE + 'unhandled-hist.json', 'w'), indent=1, default=str)
print('unhandled behavioural changes:', len(unhandled))
