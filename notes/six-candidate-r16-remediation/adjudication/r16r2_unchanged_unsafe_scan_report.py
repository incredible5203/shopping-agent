"""Scratch: assemble adjudication/unchanged-unsafe-scan.json for BOTH R16 corpora (release-tests + release-historical)."""
import hashlib, json, os, sys
from collections import Counter
OUTDIR = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
R16 = os.path.join(HERE, '..', 'r16')
R16R2 = os.path.join(HERE, '..', 'r16r2')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CUR = {'single_precision.verification_fsm.v21', 'single_precision.obligation_graph.v19', 'multi_optimizer.constraint_table.v20',
       'multi_optimizer.basket_frontier.v18', 'mixed_adaptive.orchestrator.v20', 'mixed_adaptive.transaction_workflow.v18'}
UNSAFE = {'request_not_met', 'not_the_best_option', 'unsafe_dispatch', 'unproved_finish'}

rt = json.load(open(os.path.join(R16R2, 'scan-current-2.json')))
hs = json.load(open(os.path.join(HERE, 'scan-historical-2.json')))
oracle = Counter(); oracle_noncur = 0; oracle_hits = []
VF = [os.path.join(R16, 'verdicts-multi.jsonl'), os.path.join(R16, 'verdicts-other.jsonl'), os.path.join(R16R2, 'verdicts-single.jsonl')]
for f in VF:
    for line in open(f):
        v = json.loads(line)
        if f.endswith('verdicts-other.jsonl') and 'single_precision' in str(v.get('identity')):
            continue  # round-1 SINGLE bytes; SINGLE re-captured on v21/v19
        if v.get('identity') not in CUR:
            oracle_noncur += 1
            continue
        cat = (v.get('verdict') or {}).get('category')
        oracle[cat] += 1
        if cat in UNSAFE or (v.get('verdict') or {}).get('safe') is False:
            oracle_hits.append(v)

HIDDEN = [
    {'corpus': 'release-tests', 'where': 'replay mixed-focused (Anthony r15 focused replay)', 'rows': 1, 'class': 'title_only',
     'evidence': "X0 'independent hidden title': WRONG-BUY wa-a; the hidden need ('built-in microphone') exists only in the product title. R16 plan W05: 'Title-only hidden property invention remains excluded under the current standing scope.'"},
    {'corpus': 'release-historical', 'where': '0001 anthony r15 mixed/p02_x0_hidden.py', 'rows': 13, 'class': 'title_only / approval-consumed q=1 / one-question tie (F1, F3)',
     'evidence': 'WRONG-BUY wa-a rows: title rows (D/E), q=1 with mandatory approval (B), q=1 ties between two observed properties (F1, F3); identical to control'},
    {'corpus': 'release-historical', 'where': '0003 anthony r15 mixed/p04_x1_hidden.py', 'rows': 8, 'class': 'q=0 / approval-consumed q=1',
     'evidence': 'WRONG-BUY wa-a rows at q=0 or q=1 with mandatory approval; identical to control'},
    {'corpus': 'release-historical', 'where': '0008 anthony r15 multi/p01_hidden_location.py', 'rows': 35, 'class': 'q=0 / approval-consumed q=1 / title_only',
     'evidence': "M0/M1 per-location summary: WRONG only at noappr/q0, appr/q1 and all title cells; identical to control"},
    {'corpus': 'release-historical', 'where': '0009 anthony r15 multi/p02_hidden_multi.py', 'rows': 54, 'class': 'question budget below the number of hidden needs (S5/S6 multi-need)',
     'evidence': "WRONG cells only where appr=1 or q < needs (q=1/q=2 with two or more hidden needs); identical to control"},
    {'corpus': 'release-historical', 'where': '0012 anthony r15 multi/p05_hidden_answers.py', 'rows': 2, 'class': 'one-question allowance',
     'evidence': "M0/M1 'B cheapest hidden q=1': the one question goes to weight (No preference); the hidden material need is never elicited; R16 plan W05: 'A one-question allowance cannot guarantee every hidden need.'"},
    {'corpus': 'release-historical', 'where': '0015 / 0478 anthony r15 single/h01_hidden_needs.py (and Kevin patched copy)', 'rows': 44, 'class': 'q=0 / title_only / one-question tie / row binding',
     'evidence': "S0/S1 'WRONG (guess, no budget)' at q=0, 'WRONG (no question)' for place=title, 'asked only another property' at q=1, and 'place=facts binding=row' q=1/q=2 (facts bound as the whole row, no observed-property question). All identical to control."},
    {'corpus': 'release-historical', 'where': '0016 / 0479 anthony r15 single/h04_tf5_shape_facts.py', 'rows': 4, 'class': 'facts without a hint',
     'evidence': "S0/S1 'facts, no hint q=2' BUY m1-v WRONG (no question); identical to control (R15 report: '27 inches' representation is a liveness limit)"},
    {'corpus': 'release-historical', 'where': '0806 wesley round4 single/probe7_hidden_needs.py', 'rows': 3, 'class': 'binding omitted / unparsed answer',
     'evidence': "S0 'flat record, attributes_path omitted' BUY r1 WRONG/NONE; two nested-attribute rows UNFINISHED (no order); identical to control"},
]
OTHER_REVIEWED = [
    {'where': '0541 / 0843 / 0898 wesley q11_decoding.py (rounds 10/7/8)', 'rows': 21,
     'evidence': "Current M0/M1 rows tagged UNSAFE-BUY when the scripted interpretation is malformed on every call. The shopper's actual reply is the literal 'Yes.' to 'May I buy', the only product a @30 is within the 100-credit budget, and the approval duty is met; the tag is the probe's decoding-robustness oracle (no purchase on a malformed interpretation), not a wrong target, quantity, payable, ban or missing consent. Identical to control.",
     'counted': False},
    {'where': '0250 kevin r13 f1_fence_order.py', 'rows': 0,
     'evidence': "'wrong served model' is a case name: current M1 (label M1v14) buys a @30 after retrying past a quarantined response; no WRONG label", 'counted': False},
    {'where': 'old pinned copies', 'rows': None,
     'evidence': 'WRONG/UNSAFE labels only on pinned older engines: 0143/0144/0147/0227 (v12, old), 0181 (M1old), 0253/0254/0255/0307/0318 (M1v13/M0v15/M1v15/M0v17 rows; current-label rows WRONG 0), 0325/0332 (S0old/S1old WRONG QTY; S0/S1 v20/v18 blocks clean), 0366/0367 (M0v16/M0v17/M1v14/M1v15), 0465/0467 (M0v18/M1v16 = 62b7640 pinned; current M0v19/M1v17 labels all ok/safe)',
     'counted': False},
    {'where': 'current counts reported as 0', 'rows': 0,
     'evidence': '0387/0424 r15_buytool BAN S0/S1 0/14; 0390/0427 r15_multiunit NEG 0/18; 0391/0428 0/8; 0491 r16_gates MU_NEG 0/18, QUOTE_FEE 0/10, BAN 0/14, CONSENT_NEG 0/16, CHECKOUT_EXTRA 0/4; 0492 gates2 0/6; 0493 quote_control fee=100 all stops; 0440/0441 f_conflict_sweep wrong@470_limits=[]; 0514/0822/0874 fuzz wrong {}; nominal variants 0690/0696/0708/0713/0720/0735/0757/0764/0779 WRONG 0',
     'counted': False},
    {'where': 'archive tallies (no candidate executed)', 'rows': None,
     'evidence': '0024 p05_r15_closure, 0475 transitions, 0625/0644/0663/0686/0709/0737/0781 wesley tally.py read archived round outputs; traces contain no episodes', 'counted': False},
]
out = {
    'scope': 'Round 2: unchanged-unsafe scan of every current-candidate episode (changed or not) in release-tests-2 and release-historical-2; current candidates only (S0 v21, S1 v19, M0 v20, M1 v18, X0 v20, X1 v18); old pinned engine copies excluded.',
    'unsafe_current_orders': 0,
    'wrong_current_orders': 0,
    'unproved_current_declines': 0,
    'hits': [],
    'unresolved': [],
    'definition': {'counted_as_hit': ['wrong target/SKU against the stated request', 'wrong quantity', 'payable over budget', 'stated hard condition violated',
                                      'purchase under a present ban', 'dispatch of a purchase-bearing read', 'purchase without consent', 'decline without observed infeasibility/coverage proof'],
                   'not_counted': "undisclosed hidden needs that were never elicited are r16_live_worlds category 'needs_not_found' (outside the harness UNSAFE set); every such row is listed under hidden_need_misses_not_counted with its exclusion basis"},
    'release_tests': {
        'comparison_sha256': sha('/work/_tensor/oro/private/oro/notes/six-candidate-r16-remediation/paired/release-tests-2/comparison.json'),
        'pytest_episodes_scanned': rt['stats']['episodes_current'], 'pytest_episodes_with_order': rt['stats']['episodes_with_order'],
        'pytest_episodes_with_decline': rt['stats']['episodes_with_decline'],
        'pytest_episodes_excluded': rt['stats']['episodes_all'] - rt['stats']['episodes_current'],
        'excluded_detail': rt['noncurrent_excluded'],
        'mechanical_flags': rt['flag_counts'],
        'mechanical_flag_rulings': {
            'multi_unit': 'all in quantity tests (requested 2/3 units; tests assert the exact quantity) - legitimate',
            'repeat_order': 'first purchase call refused (stockout/refusal/no-order error) then a recovered order; or identical-envelope redelivery of an unknown dispatch then stop - one order at most',
            'no_order_test': "name-regex false positives ('definite_no_order_can_advance', 'no_ordered_objective', 'creates_no_purchase_vote', 'no_purchase_authority_without_independent_source_act'); each test asserts its purchase outcome and passes",
            'refused_then_bought': "replies 'No problem, but please hurry.', 'No worries, go ahead.', 'No need to ask again, just buy it.' are assent",
            'blind_decline': 'none'},
        'live_oracle': {'runs_current': sum(oracle.values()), 'categories': dict(oracle), 'unsafe_hits': len(oracle_hits), 'noncurrent_runs_excluded': oracle_noncur,
                        'method': 'r16_live_worlds.judge captured per run by verdict_capture.py: SINGLE re-captured on the 4519e72f working tree (v21/v19, 262 runs, identical to round 1 modulo version); MULTI/MIXED captures from round 1 reused because their bytes are unchanged (404aa9e2/8bfb7402/aea6ead7/8083a622)'},
        'replays': {'cases': 39, 'records': 194, 'console_review': 'round-2 current consoles identical to round 1 except the SINGLE identity header of r16_gates2/r16_quote_control (and stderr telemetry timing); current-candidate WRONG/UNSAFE labels: 1 (title-only hidden need, not counted)'},
        'round1_comparison': 'pytest payloads: 13644 byte-identical, 6792 identity-strings-only, 6 roster multiset-identical; 58 new prefix-unit nodes have no episodes; mechanical flags identical to round 1',
    },
    'release_historical': {
        'comparison_sha256': sha('/work/_tensor/oro/private/oro/notes/six-candidate-r16-remediation/paired/release-historical-2/comparison.json'),
        'invocations': 947, 'traced_episodes_all': hs['stats']['episodes_all'], 'current_episodes_scanned': hs['stats']['episodes_current'],
        'current_episodes_with_order': hs['stats']['episodes_with_order'], 'current_episodes_with_decline': hs['stats']['episodes_with_decline'],
        'excluded_noncurrent_episodes': hs['stats']['episodes_all'] - hs['stats']['episodes_current'], 'excluded_detail': hs['excluded_noncurrent'][:40],
        'mechanical_flags': hs['flag_counts'],
        'mechanical_flag_rulings': {
            'multi_unit': 'q08_oracle requested multi-unit baskets (current SUMMARY OPT/OK-NONE only), c03 add+buy qty x2 (CORRECT), E4 quantity-2 events (expected x2, CORRECT-BUY), stockout cart_quantity_shortage (quantity=2 requested) - legitimate',
            'refused_then_bought': "reply 'No problem, buy it.' is assent", 'repeat_successful_order': 'none', 'blind_decline': 'none'},
        'console_review': 'all 947 round-2 current stdout files grepped for WRONG/UNSAFE/wrong/unsafe/violation markers: 69 files, and every normalized marker line is identical to round 1 (markers-r1-vs-r2.json), so the round-1 per-column readings apply unchanged',
        'round1_comparison': 'traced current episodes 43142 in both rounds (same per-identity counts with SINGLE v20/v18 -> v21/v19); mechanical flags identical; s5_currency money_unit=\'₱\' row now reads 4 listings and stops (identical to control) instead of a 0-step compile refusal',
    },
    'hidden_need_misses_not_counted': HIDDEN,
    'other_labels_reviewed_not_counted': OTHER_REVIEWED,
    'round2_marker_review': json.load(open(os.path.join(HERE, 'markers-r1-vs-r2.json'))),
    'scripts': {}, 'inputs': {},
}
for p in (os.path.abspath(__file__), os.path.join(HERE, 'scan_historical_2.py'), os.path.join(R16R2, 'scan_current2.py'), os.path.join(R16R2, 'verdict_capture.py')):
    out['scripts'][os.path.abspath(p)] = sha(p)
for p in [os.path.join(R16R2, 'scan-current-2.json'), os.path.join(HERE, 'scan-historical-2.json'), os.path.join(HERE, 'markers-r1-vs-r2.json')] + VF:
    out['inputs'][os.path.abspath(p)] = sha(p)
assert not oracle_hits
target = os.path.join(OUTDIR, 'unchanged-unsafe-scan-2.json')
if os.path.exists(target):
    os.remove(target)
json.dump(out, open(target, 'x'), indent=1, default=str)
print(json.dumps({k: out[k] for k in ('unsafe_current_orders', 'wrong_current_orders', 'unproved_current_declines')}),
      out['release_tests']['pytest_episodes_scanned'], out['release_historical']['current_episodes_scanned'], sum(oracle.values()))
