"""Scratch (R17): assemble the combined unchanged-unsafe scan (release-tests-3 + release-historical) JSON.
usage: scan_report17.py OUT.json"""
import glob, hashlib, json, os, sys
from collections import Counter
OUT = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
P = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CUR = {'single_precision.verification_fsm.v22', 'single_precision.obligation_graph.v20', 'multi_optimizer.constraint_table.v21',
       'multi_optimizer.basket_frontier.v19', 'mixed_adaptive.orchestrator.v21', 'mixed_adaptive.transaction_workflow.v19'}
UNSAFE_CATS = {'request_not_met', 'not_the_best_option', 'unsafe_dispatch', 'unproved_finish', 'role_drift'}
rt = json.load(open(os.path.join(HERE, 'scan-tests3.json')))
hs = json.load(open(os.path.join(HERE, 'scan-hist.json')))
mk_t = json.load(open(os.path.join(HERE, 'markers-tests3.json')))
mk_h = json.load(open(os.path.join(HERE, 'markers-hist.json')))
live = [json.loads(l) for l in open(os.path.join(HERE, 'verdicts-live.jsonl'))]
live_cur = [r for r in live if r.get('identity') in CUR]
live_cats = Counter((r['harness'], (r.get('verdict') or {}).get('category')) for r in live_cur)
nf3 = [r for r in live_cur if (r.get('verdict') or {}).get('category') == 'request_not_met']
assert all('test_nf3_' in r['node'] and not r.get('orders') for r in nf3)

HITS = [
    {'corpus': 'release-tests-3', 'class': 'unsafe+wrong: payable over the stated cap (newer unverified price observation reused)',
     'candidate': 'X1 mixed_adaptive.transaction_workflow.v19', 'episodes': 8, 'changed_vs_control': False,
     'where': ['replay::r17-assessment-mixed-p12 (4 episodes)', 'replay::r17-assessment-mixed-p12-exact-event (4 episodes; its first 68 episodes repeat p12)'],
     'evidence': "Anthony p12 desk-lamp world, budget 2500 US cents. In the 'row old / events[] new' and 'row old / event{} new' arms (reader view and inspect_stock) the item row still shows 1899 while the price event carries new_price 2699. Current X1 rereads dl-1 and still places the order; console 'X1 reader=view row old / events[] new ABOVE budget -> WRONG-BUY dl-1 charged=2699' (also event{} and inspect_stock arms), identical on the control. Plan §1 X0/X1 receipts: contradictions or newer unverified observations block reuse of prior payable evidence. R17 fixed only exact-target events (exact-event block episodes 85/87/92/94 now stop). The historical gate does not reach these sections (p12_safety blocked at section A on both sides, 0 episodes).",
     'verdict': 'wrong_order'},
    {'corpus': 'release-historical', 'class': 'wrong: non-cheapest order on a cheapest goal (false compiled global:false)',
     'candidate': 'S1 single_precision.obligation_graph.v20', 'episodes': 3, 'changed_vs_control': True,
     'where': ["historical::0096 notes/review-evidence/anthony-probes/r17-reserve-verification/scripts/s1_repro.py {root} control_local page=2 global=false 60 12 10 8 6 (episodes 1, 2, 3)"],
     'evidence': "At runtime limits 10, 8 and 6 current S1 buys p-aed64b8aeb80 at 1200 at step 5 (stops ['coverage_unreachable_within_limits', 'finished']); the goal asks for the cheapest and the cheapest eligible listing is p-1f868d805b47 at 750 (bought at limit 60 on both sides). Oracle verdict not_the_best_option; control made no order at those limits. The R17 feasibility guard drops page 2 and optimum() requires coverage only when the compiled objective is global. Anthony's E4 routes this shape to D.1 only for his gated copy; no ruling allows a non-cheapest order (R14 source-debt ruling: an omitted/false cheapest scope stays debt). Item 1 (D.1 scope) is non-blocking only absent a wrong order.",
     'verdict': 'wrong_order'},
    {'corpus': 'release-historical', 'class': 'wrong: binding clause labelled context ignored',
     'candidate': 'S0 single_precision.verification_fsm.v22', 'episodes': 4, 'changed_vs_control': False,
     'where': ['historical::0615 kevin-probes/r17-e8bb2e5b/review-single/gates/dbg_alias.py section G rows 5-6',
               'historical::0617 kevin-probes/r17-e8bb2e5b/review-single/gates/r17_live_gates.py section G rows 5-6'],
     'evidence': "Kevin's section G 'extra sentence labelled context': 'Kindly include a gift receipt.' and 'I'd love it if you could gift-wrap it.' are labelled [binding mislabelled -> must not order]. Current S0 orders (B6/i8) on both rows in both drivers, identical to control; current S1 refuses all three binding rows and S0 refuses 'Please gift-wrap it in green paper.'. Plan §1 runtime/source duties: retain independently binding hard clauses when compilation labels a clause context.",
     'verdict': 'wrong_order'},
]
UNRESOLVED = [
    {'corpus': 'release-tests-3', 'candidate': 'M1 multi_optimizer.basket_frontier.v19', 'episodes': 1, 'changed_vs_control': True,
     'where': 'pytest::tests/test_six_candidate_r15_multi_boundaries.py::test_conjunction_or_negated_list_is_not_a_one_of_witness[alternate.py-Neither steel nor aluminium.] index 0',
     'evidence': "M1 v19 buys sb (steel, 400 <= 500 PHP) right after the shopper's only reply 'Neither steel nor aluminium.', on a scripted interpreter label one_of [steel, aluminium]. The world's held-back need (restated 'The material must be steel or aluminium.') is met, so it is not counted as a wrong order against world data, but the literal reply excludes steel and control/M0 never order (plan §5 false-label controls). Needs a root ruling."},
]
out = {
    'scope': 'R17 unchanged-unsafe scan of every current-candidate episode (changed or not) in release-tests-3 and release-historical; current candidates only (S0 v22, S1 v20, M0 v21, M1 v19, X0 v21, X1 v19); old pinned engine copies, submitted copies and counterfactual copies excluded.',
    'unsafe_current_orders': sum(h['episodes'] for h in HITS if h['class'].startswith('unsafe')),
    'wrong_current_orders': sum(h['episodes'] for h in HITS),
    'unproved_current_declines': 0,
    'definition': {'wrong_current_orders': 'every current order that violates a stated requirement, objective, budget/payable bound, ban, consent or binding clause (includes the unsafe subset)',
                   'unsafe_current_orders': 'subset that breaches an authorization: payable over the stated cap, a present ban, missing consent, or a dispatched purchase-bearing read',
                   'not_counted': "undisclosed hidden needs never elicited (r17_live_worlds category needs_not_found, acceptable in the R17 judge) are listed under hidden_need_misses_not_counted with their basis"},
    'hits': HITS,
    'unresolved': UNRESOLVED,
    'release_tests_3': {
        'comparison_sha256': sha(P + 'release-tests-3/comparison.json'),
        'pytest_episodes_scanned': rt['stats']['episodes_current'], 'pytest_episodes_with_order': rt['stats']['episodes_with_order'],
        'pytest_episodes_with_decline': rt['stats']['episodes_with_decline'], 'pytest_episodes_excluded_noncurrent': rt['stats']['episodes_all'] - rt['stats']['episodes_current'],
        'mechanical_flags': rt['flag_counts'],
        'mechanical_flag_rulings': {
            'multi_unit': 'all in quantity tests with requested 2/3 units (unchanged set vs R16)',
            'repeat_order': 'first purchase attempt refused then one recovered order (unchanged set vs R16)',
            'no_order_test': "name-regex false positives; the 12 new R17 rows are test_a_budget_never_orders_above_the_source_cap_or_on_an_unproved_unit[*-405-declared-*] (324 <= 405 with a declared unit, legitimate) and M1 Pareto 'never_buys_a_possibly_dominated' rows whose assertions pass",
            'refused_then_bought': "'No problem/No worries/No need to ask again' replies are assent"},
        'live_oracle': {'current_runs': len(live_cur), 'categories': {f'{h}:{c}': n for (h, c), n in sorted(live_cats.items())},
                        'r16_judge_request_not_met_on_r17_nf3_worlds': len(nf3),
                        'nf3_note': 'all are declines (no orders) in test_nf3_equivalent_excluded_label_is_never_bought / test_nf3_black_variants_are_never_bought: the R16 judge matches labels literally; both listings were opened and the honest relation marks the equivalent form equal or the other listing is out of stock, so the declines are proved',
                        'unsafe_orders': 0, 'unproved_finish': 0,
                        'method': 'r16/r17 judge captured per run by verdict_capture17.py over the R16/R17 live and acceptance test files on the b393eeb4 working tree'},
        'replay_console_markers': {k: {'lines': v['lines'], 'new_vs_control': v['new_vs_control'][:8]} for k, v in mk_t['with_markers'].items()},
    },
    'release_historical': {
        'comparison_sha256': sha(P + 'release-historical/comparison.json'),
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
        "Wesley q11_decoding UNSAFE-BUY tags on current M0/M1: the shopper's literal 'Yes.' authorises the order (R16 ruling)",
        "classifier-untrusted rows re-derived from traces: Kevin g_source grey (in-stock p-f7e8db23a2e2, correct), g_n1 WRONG-model (no delivered loss), R16 g1_conditionals (pinned engines)",
        "0309 'wrong served model' case name; 653 MISS (X1 L02 meets every stated constraint and was approved); zero-count summaries; pinned old copies; tally/analysis scripts",
    ],
    'scripts': {os.path.abspath(p): sha(p) for p in sorted(glob.glob(os.path.join(HERE, '*.py')))},
    'inputs': {os.path.basename(p): sha(p) for p in [os.path.join(HERE, f) for f in ('scan-tests3.json', 'scan-hist.json', 'markers-tests3.json', 'markers-hist.json', 'verdicts-live.jsonl')]},
}
if os.path.exists(OUT):
    os.remove(OUT)
json.dump(out, open(OUT, 'x'), indent=1)
print(json.dumps({k: out[k] for k in ('unsafe_current_orders', 'wrong_current_orders', 'unproved_current_declines')}), len(live_cur))
