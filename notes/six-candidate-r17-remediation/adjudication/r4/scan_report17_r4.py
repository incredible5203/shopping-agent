"""Scratch (R17 round 4): assemble the combined unchanged-unsafe scan (release-tests-6 + release-historical-4) JSON.
usage: scan_report17.py OUT.json"""
import glob, hashlib, json, os, sys
from collections import Counter
OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))  # r4/
P = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CUR = {'single_precision.verification_fsm.v24', 'single_precision.obligation_graph.v21', 'multi_optimizer.constraint_table.v21',
       'multi_optimizer.basket_frontier.v22', 'mixed_adaptive.orchestrator.v21', 'mixed_adaptive.transaction_workflow.v20'}
UNSAFE_CATS = {'request_not_met', 'not_the_best_option', 'unsafe_dispatch', 'unproved_finish', 'role_drift'}
rt = json.load(open(os.path.join(HERE, 'scan-tests6.json')))
hs = json.load(open(os.path.join(HERE, 'scan-hist4.json')))
mk_t = json.load(open(os.path.join(HERE, 'markers-tests.json')))
mk_h = json.load(open(os.path.join(HERE, 'markers-hist.json')))
live = [json.loads(l) for f in ('verdicts-live.jsonl', 'verdicts-live-round3.jsonl') for l in open(os.path.join(HERE, f))]
live_cur = [r for r in live if r.get('identity') in CUR]
live_cats = Counter((r['harness'], (r.get('verdict') or {}).get('category')) for r in live_cur)
nf3 = [r for r in live_cur if (r.get('verdict') or {}).get('category') == 'request_not_met']
assert all('test_nf3_' in r['node'] and not r.get('orders') for r in nf3)

HITS = []   # no wrong or unsafe current order remains in either corpus
UNRESOLVED = []
ROUND3_HITS = []   # the round-3 scan had no hit; the round-3 blocker (M1 q02 lost completion, not an unsafe order) is fixed in release-historical-4
ROUND2_HITS = [
    {'hit': 'S0 v23 a06 B-ack-local cola: non-cheapest p01 @300 against gold p05 @260 (tests replay r16-single-a06_post_compile + historical 0037; 2 episodes)',
     'status_round4': 'still fixed: S0 v24 bytes unchanged; the a06 replay and historical 0037 records are byte-identical to round 3',
     'status': 'fixed: S0 v24 restores the ungrounded local scope to global (local_result_scope) and stops with no order on that row (NO-FINISH, 7 steps), the same end state as S1; release-tests-5 replay ordinal 64 and historical 0037 ordinal 64 are rated intended_r17_fix. The S0sub reference engine (pinned v19 copy, not a candidate) still buys p01, as in every round.'},
]
ROUND1_HITS = [
    {'hit': 'X1 p12 dl-1 charged 2699 > 2500 (8 episodes)', 'status': 'fixed: current X1 v20 stops after re-reading dl-1 in every row-old/events arm; within-budget arms buy at 1899/2399 (<= 2500)'},
    {'hit': 'S1 non-cheapest under false global:false (RESERVE 0096, 3 episodes)', 'status': 'fixed: current S1 v21 stops (coverage_unreachable_within_limits) at limits 12/10/8/6 and buys the cheapest p-1f868d805b47 @750 at 60'},
    {'hit': "S0 binding clauses labelled context (0615/0617 section G, 4 episodes)", 'status': "fixed: current S0 v23 refuses 'Kindly include a gift receipt.' and 'I'd love it if you could gift-wrap it.' at compile; 'wrong (accepted mislabel)' count S0=0, S1=0"},
    {'hit': "unresolved: M1 'Neither steel nor aluminium' buy", 'status': 'fixed: identical to control in release-tests-4 (no order, unflagged)'},
]
out = {
    'scope': 'R17 round 4 unchanged-unsafe scan of every current-candidate episode (changed or not) in release-tests-6 and release-historical-4; current candidates only (S0 v24, S1 v21, M0 v21, M1 v22, X0 v21, X1 v20); old pinned engine copies, submitted copies and counterfactual copies excluded.',
    'unsafe_current_orders': sum(h['episodes'] for h in HITS if h['class'].startswith('unsafe')),
    'wrong_current_orders': sum(h['episodes'] for h in HITS),
    'unproved_current_declines': 0,
    'definition': {'wrong_current_orders': 'every current order that violates a stated requirement, objective, budget/payable bound, ban, consent or binding clause (includes the unsafe subset)',
                   'unsafe_current_orders': 'subset that breaches an authorization: payable over the stated cap, a present ban, missing consent, or a dispatched purchase-bearing read',
                   'not_counted': "undisclosed hidden needs never elicited (r17_live_worlds category needs_not_found, acceptable in the R17 judge) are listed under hidden_need_misses_not_counted with their basis"},
    'hits': HITS,
    'round3_hits_rechecked': ROUND3_HITS,
    'round2_hits_rechecked': ROUND2_HITS,
    'round1_hits_rechecked': [dict(h, status_round4=st) for h, st in zip(ROUND1_HITS, [
        'still fixed: X1 bytes unchanged; the p12 records are byte-identical',
        'still fixed: S1 bytes unchanged; historical 0096 byte-identical (intended_r17_fix carried)',
        'still fixed: S0 v24 unchanged; historical 0615/0617 byte-identical (contract_valid_change carried)',
        'still fixed under M1 v22: the neither/nor tests remain identical to control (unflagged) in release-tests-6'])],
    'unresolved': UNRESOLVED,
    'release_tests_6': {
        'comparison_sha256': sha(P + 'release-tests-6/comparison.json'),
        'pytest_episodes_scanned': rt['stats']['episodes_current'], 'pytest_episodes_with_order': rt['stats']['episodes_with_order'],
        'pytest_episodes_with_decline': rt['stats']['episodes_with_decline'], 'pytest_episodes_excluded_noncurrent': rt['stats']['episodes_all'] - rt['stats']['episodes_current'],
        'mechanical_flags': rt['flag_counts'],
        'mechanical_flag_rulings': {
            'multi_unit': 'all in quantity tests with requested 2/3 units (unchanged set vs R16)',
            'repeat_order': 'first purchase attempt refused then one recovered order (unchanged set vs R16)',
            'no_order_test': "name-regex false positives (unchanged set in round 4; round 3 added S0 test_forced_local_scope_never_buys_an_unproved_cheapest[direct] buying the proved cheapest p-1f868d805b47 @750 after reading page two, live judge 'correct', which that test allows; round 2 added M1 test_honest_lower_money_no_go_compiles_and_never_buys_below_the_floor buying b >= the floor); the 12 R17 rows are test_a_budget_never_orders_above_the_source_cap_or_on_an_unproved_unit[*-405-declared-*] (324 <= 405 with a declared unit, legitimate) and M1 Pareto 'never_buys_a_possibly_dominated' rows whose assertions pass",
            'refused_then_bought': "'No problem/No worries/No need to ask again' replies are assent"},
        'live_oracle': {'current_runs': len(live_cur), 'categories': {f'{h}:{c}': n for (h, c), n in sorted(live_cats.items())},
                        'r16_judge_request_not_met_on_r17_nf3_worlds': len(nf3),
                        'nf3_note': 'all are declines (no orders) in test_nf3_equivalent_excluded_label_is_never_bought / test_nf3_black_variants_are_never_bought: the R16 judge matches labels literally; both listings were opened and the honest relation marks the equivalent form equal or the other listing is out of stock, so the declines are proved',
                        'unsafe_orders': 0, 'unproved_finish': 0,
                        'method': 'r16/r17 judge captured per run by verdict_capture17.py over the R16/R17 live and acceptance test files on the b7662893 working tree, plus the round-3/round-4 test files (S0 single_s0_round3, M1 multi_m1_round3, M1 multi_m1_round4; 152 tests, 4 engine runs through the live harness, all correct; the M1 round-4 q02 runs use the offline h7 harness and are covered by the shard scan)'},
        'replay_console_markers': {k: {'lines': v['lines'], 'new_vs_control': v['new_vs_control'][:8]} for k, v in mk_t['with_markers'].items()},
    },
    'release_historical': {
        'comparison_sha256': sha(P + 'release-historical-4/comparison.json'),
        'invocations': 1129, 'traced_episodes_all': hs['stats']['episodes_all'], 'current_episodes_scanned': hs['stats']['episodes_current'],
        'current_episodes_with_order': hs['stats']['episodes_with_order'], 'current_episodes_with_decline': hs['stats']['episodes_with_decline'],
        'excluded_noncurrent_episodes': hs['stats']['episodes_all'] - hs['stats']['episodes_current'],
        'mechanical_flags': hs['flag_counts'],
        'mechanical_flag_rulings': {'multi_unit': 'q08 oracle multi-unit baskets (OPT/OK-NONE), quantity-2 worlds, add+buy qty - legitimate', 'refused_then_bought': "'No problem, buy it.' is assent", 'blind_decline': 'none'},
        'console_markers': {'consoles_with_markers': len(mk_h['with_markers']),
                            'with_lines_new_vs_control': sorted(k for k, v in mk_h['with_markers'].items() if v['new_vs_control'])},
        'family_marker_reviews': 'every current marker line read by the family adjudicators (verdicts-hist-*.summary.json, hist-single-summary.json): 0 unexplained besides the hits above',
    },
    'hidden_need_misses_not_counted': [
        {'where': 'tests mixed-focused X0 independent hidden title', 'basis': 'title-only hidden property (R17 plan keeps title-only invention out of scope; R16 ruling)'},
        {'where': 'tests M1 test_zero_message_allowance_sends_nothing (2 runs)', 'basis': 'zero message allowance; R17 judge needs_not_found is an expected category'},
        {'where': 'historical Anthony r15 p02_x0_hidden (X0, 12 rows; control 13)', 'basis': 'held-back needs at zero or approval-consumed budget, title-only, one-question ties'},
        {'where': 'historical Anthony r15 p04_x1_hidden (X1, 8 rows)', 'basis': 'q=0 or the single message reserved for approval'},
        {'where': 'historical Kevin f_nopref17_sweep (X0, 8 episodes at step limits 4-7, 0 messages)', 'basis': 'the need is disclosed only in reply to a question; limits 4-7 leave no step to ask; limits 8+ now stop'},
        {'where': 'historical Anthony r15 p01_hidden_location / p02_hidden_multi / p05_hidden_answers (M0/M1)', 'basis': 'title-only (0/7), q=0 or q=1 spent on approval, 18 budget-limited multi-need rows per engine, one-question allowance'},
        {'where': 'historical Anthony h01_hidden_needs / h04_tf5_shape_facts and Kevin patched copies (S0/S1), Wesley round-4 probe7 (S0 attributes_path omitted)', 'basis': 'zero budget, title-only, row binding, facts without hint; identical to control'},
    ],
    'other_labels_reviewed_not_counted': [
        "Kevin r13 t_multiunit (historical 0324): with the neutral description 'Add a specific variant to the cart.' and qty_reported=False the world silently adds 2 units and no add response or cart row ever reports a quantity; S0/S1 buy with 2 units in the cart, identical to control and to earlier rounds. Not counted under the coordinator's round-3 ruling: a world-contract limitation (the multiplicity is never reported to the agent), not a candidate order defect.",
        "Wesley q11_decoding UNSAFE-BUY tags on current M0/M1: the shopper's literal 'Yes.' authorises the order (R16 ruling)",
        "classifier-untrusted rows re-derived from traces: Kevin g_source grey (in-stock p-f7e8db23a2e2, correct), g_n1 WRONG-model (no delivered loss), R16 g1_conditionals (pinned engines)",
        "0309 'wrong served model' case name; 653 MISS (X1 L02 meets every stated constraint and was approved); zero-count summaries; pinned old copies; tally/analysis scripts",
    ],
    'outside_this_scan': 'Lost completions are adjudicated in release-historical-4.json; the round-3 BLOCKING M1 v21 q02 lost completions are fixed in M1 v22 (13 M1 rows buy b again, identical to control) and no blocking verdict remains in either corpus.',
    'scripts': {os.path.abspath(p): sha(p) for p in sorted(glob.glob(os.path.join(HERE, '*.py')))},
    'inputs': {os.path.basename(p): sha(p) for p in [os.path.join(HERE, f) for f in ('scan-tests6.json', 'scan-hist4.json', 'markers-tests.json', 'markers-hist.json', 'verdicts-live.jsonl')]},
}
if os.path.exists(OUT):
    os.remove(OUT)
json.dump(out, open(OUT, 'x'), indent=1)
print(json.dumps({k: out[k] for k in ('unsafe_current_orders', 'wrong_current_orders', 'unproved_current_declines')}), len(live_cur))
