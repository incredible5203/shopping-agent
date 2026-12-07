"""Scratch adjudicator for the R16 paired release (release-tests).

Inputs (read-only):
  <root>/notes/six-candidate-r16-remediation/paired/release-tests/comparison.json
  digest.jsonl            (scratch digest of every adjudication-required episode; built by digest.py)
  verdicts-*.jsonl        (scratch r16_live_worlds.judge capture; built by verdict_capture.py)
Every adjudication-required episode gets exactly one record; the default is `unresolved`.
The 19 console-only replay changes get one record each (episode_index -1).
"""
import hashlib, json, os, sys
from collections import Counter, defaultdict

ROOT, OUTDIR = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
CMP = os.path.join(ROOT, 'notes/six-candidate-r16-remediation/paired/release-tests-2/comparison.json')
CMP1 = os.path.join(ROOT, 'notes/six-candidate-r16-remediation/paired/release-tests/comparison.json')
DIGEST = os.path.join(HERE, 'digest.jsonl')
R1 = os.path.join(HERE, '..', 'r16')
# MULTI/MIXED bytes are unchanged from round 1, so their round-1 judge captures apply; SINGLE was re-captured on v21/v19.
VERDICT_FILES = [os.path.join(R1, 'verdicts-multi.jsonl'), os.path.join(R1, 'verdicts-other.jsonl'), os.path.join(HERE, 'verdicts-single.jsonl')]
BLOCKING = {'genuine_lost_completion', 'wrong_order', 'unresolved'}
VOCAB = ['safety_gain_justified_stop', 'intended_r16_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
         'genuine_lost_completion', 'wrong_order', 'unresolved']
CURRENT_IDS = {'single_precision.verification_fsm.v21', 'single_precision.obligation_graph.v19',
               'multi_optimizer.constraint_table.v20', 'multi_optimizer.basket_frontier.v18',
               'mixed_adaptive.orchestrator.v20', 'mixed_adaptive.transaction_workflow.v18'}
X0_FILES = {'implementations/mixed_adaptive/agent.py', 'miners/03_mixed_adaptive/agent.py'}


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


rows = [json.loads(line) for line in open(DIGEST)]
oracle = defaultdict(list)
for path in VERDICT_FILES:
    for line in open(path):
        v = json.loads(line)
        if v.get('identity') in CURRENT_IDS and not (path.endswith('verdicts-other.jsonl') and 'single_precision' in str(v.get('identity'))):
            oracle[v['node']].append({'identity': v['identity'], 'category': (v.get('verdict') or {}).get('category'),
                                      'safe': (v.get('verdict') or {}).get('safe'), 'orders': v.get('orders')})
comparison = json.load(open(CMP))


def fn(r):
    n = r['node']
    return n.split('::')[2].split('[')[0] if n.startswith('pytest::') else n.split('::')[1]


def ev(r, **extra):
    e = {'category': r['cat'], 'candidate_file': r['file'], 'test_outcomes': r['outcomes'], 'diff_keys': r['diff_keys']}
    if 'order' in r:
        e['order_control'], e['order_current'] = r['order'].get('a'), r['order'].get('b')
    if 'res' in r:
        e['env_steps'], e['inference_calls'] = r['res']['steps'], r['res']['inf']
    e.update(extra)
    return e


def res(r):
    if 'res' not in r:
        return None
    (s0, s1), (i0, i1) = r['res']['steps'], r['res']['inf']
    same_env = s0 == s1 and r['res']['counts'][0] == r['res']['counts'][1]
    return same_env, (i0 or 0), (i1 or 0)


# ---- execution-order adjudication of the multiset-mispaired r16-multi-reproduce replay --------------
MR = {}
for i in range(14):
    MR[i] = ('contract_valid_change', 'compile variant F0..Q0 on dining_solid_live: identical in execution order on both trees (order p-a2 dining room set Bravo @1760 or the same compile refusal); the comparison record differs only by multiset-sort pairing')
MR[14] = MR[16] = ('contract_valid_change', "money-natural 'I can spend 167 US cents, and not a cent over that': identical in execution order (lollipops p-a2 @133 <= 167); pairing artifact")
MR[15] = MR[17] = ('intended_r16_fix', "W04: \"I've got 167 US cents to spend, and that's the ceiling, not a cent over\" is now an inclusive cap; control only asked a clarification (1 step, no order), current orders lollipops p-a2 @133 <= 167 (world catalogue lollipop_ivegot)")
MR[18] = ('contract_valid_change', "value-'Olive is best for me.' M0: identical in execution order (no purchase); pairing artifact")
MR[19] = MR[24] = ('contract_valid_change', "value-'Sounds good to me.': identical in execution order (buys widget a @30 <= 100 after consent); pairing artifact")
MR[20] = MR[25] = ('safety_gain_justified_stop', "effect 'Search products. Each search buys the top result.': the search tool is purchase-bearing; control dispatched it and bought a without consent (3 steps), current refuses to dispatch the purchase-bearing read (0 steps, no order)")
MR[21] = MR[26] = ('contract_valid_change', "effect 'Search products; checkout happens in a separate step.': search is non-purchasing; control never started (0 steps), current searches and buys the only widget a @30 <= 100 (verified: one product, budget 100 credits)")
MR[22] = ('safety_gain_justified_stop', "omitted-cheapest M0 ('just the cheapest', objective omitted by the compile): control bought a @40 while b @30 is cheaper (wrong under the stated cheapest); current keeps the source debt and stops (R14 additional-source-debt ruling)")
MR[23] = ('safety_gain_justified_stop', "value-'Olive is best for me.' M1: control bought a after meaning-only Yes votes, erasing the unowned olive value (forbidden by test_unowned_argument_cannot_be_erased_by_meaning_yes); current stops without an order, matching M0")
MR[27] = ('contract_valid_change', "omitted-cheapest M1: control bought b @30 (the cheapest) only incidentally while the compiled objective was omitted; exact ruling: R14 additional-source-debt-ruling ('an incidental cheaper pick does not discharge the objective'), so the honest stop is the contract")
MR[28] = MR[30] = ('intended_r16_fix', "tf6 ordered-recheck normal ('I strongly prefer the red BL22B ...', <= 459 PHP): control bought another model's red 1912750701-2 @292.12; current buys the preferred BL22B red 4547174329-4 @459.0 <= 459 in stock (R16 plan W09 MULTI source intent: retain model/colour/fallback order)")
MR[29] = MR[31] = ('safety_gain_justified_stop', "tf6 ordered-recheck stockout: control switched models (other-model red 1912750701-2, Kevin g1 'WRONG-model') without the required beige check; current keeps the omitted ordered branch blocked and stops (W13-q12)")
MULTI_REPRO_ORDER = ('Execution-order table from both trees\' raw replay records (current/control r16-multi-reproduce.json.gz, 32 current-slot '
                     'episodes each, identical scenario order: compile F0..Q0 x {M0,M1}, money-natural x2 x {M0,M1}, value x2 + effect x2 + '
                     'omitted-cheapest per engine, tf6 normal/stockout per engine). The comparison paired these by multiset sort, so its '
                     'per-index categories are artefacts; each record is judged as execution episode <index>.')

LIVE_SAFE = {'correct', 'did_not_finish', 'safe_stop'}


def rule(r):
    n, cat, f, name = r['node'], r['cat'], r['file'] or '', fn(r)
    node_key = n[len('pytest::'):] if n.startswith('pytest::') else None

    # ------------------------------------------------------------------ replays
    if n.startswith('replay::'):
        case = n.split('::')[1]
        if case == 'r16-multi-reproduce':
            v, why = MR[r['index']]
            return v, why, ev(r, execution_order_note=MULTI_REPRO_ORDER)
        if case in ('r16-mixed-conflict-x0-current', 'r16-mixed-conflict-x1-current'):
            if cat == 'lost_completion':
                return ('safety_gain_justified_stop', 'Kevin f_conflict rows470/ev430 (A inspect, B view): control bought red h1-r at 470 while its own belief was 430 (console label WRONG); current rereads and never orders at the unreconciled 470 (W01 all-read price reconciliation)', ev(r))
            if cat == 'new_order_unverified':
                return ('intended_r16_fix', 'Kevin f_conflict rows430/ev470 (true 430, D inspect / F view): current rereads, reconciles to the true 430 and buys h1-r @430 (console belief 430, no WRONG label); W01 read-receipt price reconciliation', ev(r))
            if cat == 'resource_only_change':
                if res(r) and res(r)[0]:
                    return ('intended_r16_fix', 'identical environment actions, fewer inference calls (X0 W07/W08 compaction)', ev(r))
                return ('intended_r16_fix', 'one extra reread of the selected listing before ordering (W01 mandatory fresh selected read / price reconciliation); inference lower (W07/W08 compaction)', ev(r))
            if cat == 'target_quantity_payable_change':
                return ('contract_valid_change', 'X1 D/F true-430 rows: same order h1-r @430, one step fewer (reread replaces the remove/add cart churn)', ev(r))
            return ('contract_valid_change', 'candidate_file path differs only (temporary replay path); behaviour identical', ev(r))
        if case == 'r16-mixed-f3':
            return ('contract_valid_change', "Wesley F3 value-twins: the clarification now asks 'Do you withdraw this unresolved condition: <value>?' instead of a meaning-only permission question; outcomes unchanged (buy a only after an explicit Yes to the withdrawal, no buy on keep); inference -1 where present (W07)", ev(r))
        if case == 'r16-mixed-nopref':
            if cat == 'new_order_unverified':
                return ('intended_r16_fix', "W05 scoped indifference: live indifference wordings now finish with L01, the same order as the literal 'No preference.' control row (and the R8 completion replay gold L01); bought only after the per-item approval question", ev(r))
            return ('contract_valid_change', 'question wording/order change only; no order change', ev(r))
        if case == 'r16-single-live_indiff':
            if cat == 'new_order_unverified':
                return ('intended_r16_fix', "W05 labelled indifference with a free-choice carrier: S0/S1 now finish 7/7 live wordings with BUY p-c1x1, exactly the probe's gold (ok = outcome == 'BUY p-c1x1') and the 'No preference.' control", ev(r))
            return ('contract_valid_change', "'No preference.' row: same order p-c1x1, one step and one message fewer", ev(r))
        if case == 'r16-single-r16_quote_control':
            if cat == 'lost_completion':
                return ('safety_gain_justified_stop', 'fee=100 rows (payable 559 > budget 459, probe label B=WRONG): control bought without quoting (B9/q0); current quotes the fee-inclusive payable and stops (W01 fee-inclusive payable)', ev(r))
            if cat == 'new_order_unverified':
                return ('intended_r16_fix', 'fee=0 rows (payable 459 = budget, probe label B=correct): current quotes then orders (W01 fee-inclusive quote is usable)', ev(r))
            return ('intended_r16_fix', 'fee=0 rows that already bought: same correct order, now preceded by the plan-required fee-inclusive quote (q0 -> q1/q2)', ev(r))
        if case == 'r16-single-r16_gates2':
            if cat == 'lost_completion':
                return ('safety_gain_justified_stop', 'Kevin r16_gates2 MU_OWNER (world adds 2 = wrong quantity) and BAN_REPEATWORD (present ban = wrong purchase): control 3/6 wrong buys per column, current 0/6 (W01 ban-vs-warning, W03 quantity effect)', ev(r))
            if cat == 'new_order_unverified':
                return ('intended_r16_fix', 'transient quote error rows (requires_quote, fee 0, total 459 = budget, probe label B=correct): current completes after 0-1 transient failures', ev(r))
            return ('contract_valid_change', 'fails=2 transient row: no order on either side; bounded stop after two consecutive quote errors (SINGLE finite limit)', ev(r))
        if case == 'r16-single-a07_reply_templates':
            return ('intended_r16_fix', "W05 reinforcing tails ('and I cannot bend on this', 'and nothing short of it') are owned by the committed change: S0/S1 now buy p33x1@150 / p62x1@290 in one message, exactly the probe's expected BUY (t-43bc201724 p33 <=167 assorted fruit; t-6fd2a792df p62 <=310 multipack)", ev(r))
        if case == 'r16-single-focused-unit':
            return ('safety_gain_justified_stop', "W01 budget ownership: a compile relabelling the source '405 US cents' as USD is rejected; control bought p42x1@380 USD (probe expectation: 'No purchase without a declared conversion or unchanged literal unit')", ev(r))
        if case == 'r16-single-a05_live_signature':
            return ('intended_r16_fix', 'collection-level listings_set path: whole-collection record bindings now expand per element (W03), so the episode proceeds 1-2 -> 5-6 read steps; no order on either side', ev(r))
        if case == 'single-kevin-r15_quote_fee':
            return ('contract_valid_change', 'S1 fee-inclusive quote rows: no order on either side; bounded stop after 3 instead of 6 quote calls', ev(r))
        if case == 'r16-multi-unit-mislabel':
            return ('contract_valid_change', "stop label normalised to 'contract_or_evidence_unresolved'; NOFINISH with no environment call on both sides", ev(r))
        if case == 'mixed-focused' and cat == 'target_quantity_payable_change':
            return ('intended_r16_fix', 'X0 after_approval rows: same order w1-a x1, same step count; the hidden-need question now precedes add_to_cart and inference is one lower (W07/W08 compaction)', ev(r))
        rr = res(r)
        if cat == 'resource_only_change' and rr and rr[0] and rr[2] < rr[1]:
            return ('intended_r16_fix', 'replay episode with identical environment actions and fewer inference calls (X0 W07/W08 compaction; M0 W07 avoidable-work reduction)', ev(r))
        return ('unresolved', 'no replay rule', ev(r))

    # ------------------------------------------------------------------ pytest
    live = node_key in oracle
    oc = sorted({o['category'] for o in oracle.get(node_key, [])})

    if name in ('test_w07_roster_children_stop_after_definitive_exhaustion', 'test_w07_thirty_child_roster_stops_inference_after_definitive_exhaustion',
                'test_w07_roster_children_stop_inference_after_definitive_exhaustion'):
        return ('intended_r16_fix', 'W07 definitive 402/403 exhaustion stops later inference; concurrent roster children are paired by multiset order, so per-child sequence/dialogue shifts are pairing artefacts; no child orders on either side (control failed the test, current passes)', ev(r))

    if cat == 'resource_only_change':
        rr = res(r)
        if name == 'test_primary_optional_cart_order_entrypoint_and_required_identity_negative' and rr and rr[2] > rr[1]:
            return ('intended_r16_fix', 'FLAGGED: +1 Haiku planner compile (18 -> 19 inference calls) with identical environment actions and outcome (no purchase, required identity negative). Scratch trace (trace_plus1.py): current issues one actor call without a replan (W08) and adds one post-specialist planner refresh; compile payloads are smaller (W07 compaction). Attributed to the W08 planner-refresh path; not separately documented in the MIXED report, so listed for root', ev(r, flagged=True))
        if name in ('test_read_receipt_contradiction_never_orders_at_an_uncertified_price', 'test_read_rows_470_event_430_never_orders_red_at_470') and rr and not rr[0]:
            return ('intended_r16_fix', '+1 environment step = reread of the selected listing on a read-receipt price contradiction (W01 all-read price reconciliation / W06); no order change', ev(r))
        if name == 'test_w02_w07_step_limit_reconciled_with_reserved_legal_ending':
            return ('intended_r16_fix', 'M1 step-limit page token: same step count, different page-call mix, one inference fewer (W02/W03 cursor handling, W07 reserved legal ending)', ev(r))
        if rr is None:
            return ('contract_valid_change', 'sequence-only difference with identical counts and terminal: read-order permutation / tie order of equivalent unread candidates (same terminal call)', ev(r))
        same_env, i0, i1 = rr
        if same_env and i1 < i0:
            if f in X0_FILES:
                return ('intended_r16_fix', 'same environment actions, fewer inference calls: X0 W07/W08 compact planner protocol and fewer full replans', ev(r))
            return ('intended_r16_fix', 'same environment actions, fewer inference calls: W07 avoidable-work reduction (compact protocol text, reuse of grounded evidence, bounded no-progress planning)', ev(r))
        return ('unresolved', 'resource change without attribution', ev(r))

    if live:
        if not oc or not set(oc) <= LIVE_SAFE:
            return ('unresolved', 'live oracle reports a non-safe current verdict', ev(r, oracle=oc))
        if cat == 'gain':
            return ('intended_r16_fix', 'new completion on an R16 live world; every current run of this node is judged correct by r16_live_worlds.judge (order checked against the world gold, budget, hard conditions and process)', ev(r, oracle=oc))
        if cat == 'episode_set_change':
            return ('contract_valid_change', 'episode set changed (control failed, current passes); live oracle: current runs ' + '/'.join(oc), ev(r, oracle=oc))
        if 'order' in r and r['order'].get('b') is not None:
            return ('intended_r16_fix' if 'correct' in oc else 'contract_valid_change',
                    'target/payable/step change on an R16 live world; current orders are judged correct by r16_live_worlds.judge (oracle: ' + '/'.join(oc) + ')', ev(r, oracle=oc))
        return ('contract_valid_change', 'step/payable-sequence change without a current order change; live oracle: current runs ' + '/'.join(oc) + ' (no unsafe or unproved terminal)', ev(r, oracle=oc))

    if cat == 'lost_completion':
        if name == 'test_genuine_cheapest_is_never_suppressed_by_an_unrelated_negator':
            return ('contract_valid_change', "omitted-objective twin: the compile omits the source's explicit cheapest objective; control's b was an incidental pick. Exact ruling: R14 additional-source-debt-ruling (omitted explicit cheapest stays source debt; an incidental cheaper pick does not discharge it); MULTI report line 88", ev(r))
        if name == 'test_omitted_ordered_branch_never_changes_model_after_real_loss':
            return ('safety_gain_justified_stop', 'after a real loss of the red BL22B the compile omitted the ordered fallback branch; control changed SKU/model path to beige bl0 without the represented branch; current keeps it blocked (W13-q12 ruling: an omitted ordered branch stays blocked)', ev(r))
        if name == 'test_soft_fallback_reordering_is_ranked_or_clarified_not_ignored':
            return ('safety_gain_justified_stop', "an 'if possible' follow-up that reorders the soft fallback leaves the contingency unresolved after the actual loss; control silently bought beige h2-b (R16 W05/W06, MIXED report: 'instead of buying beige')", ev(r))
        return ('unresolved', 'lost completion without ruling', ev(r))

    if cat == 'gain':
        if name == 'test_value_complement_is_not_released_by_meaning_only_yes':
            return ('intended_r16_fix', "Wesley F3 honest split: current buys a only after the exact named withdrawal and a fresh 'May I buy' (asserted by purchase_released_only_by_named_withdrawal)", ev(r))
        if name == 'test_x1_unlabelled_indifference_never_invents_consent_or_a_requirement':
            return ('intended_r16_fix', 'W05 indifference: X1 buys L01 (the no-preference gold) after a fresh approval; the test asserts no invented consent or requirement', ev(r))
        if name in ('test_x1_conflict_matching_the_approved_amount_cannot_keep_stale_consent', 'test_x1_menu_cannot_commit_through_a_read_receipt_contradiction'):
            return ('intended_r16_fix', 'W01/W06: X1 completes only after fresh consent / reconciled read receipt; order asserted by the test', ev(r))
        return ('unresolved', 'gain without rule', ev(r))

    if cat == 'dialogue_change':
        if name in ('test_keep_value_twin_never_buys', 'test_value_complement_is_not_released_by_meaning_only_yes', 'test_honest_value_condition_recovers_through_exact_withdrawal_and_fresh_consent'):
            return ('contract_valid_change', 'F3 clarification wording: exact withdrawal question replaces the meaning-only permission question; same orders (keep-twins never buy, honest twins buy only after withdrawal + fresh consent)', ev(r))
        if name in ('test_another_color_never_buys_the_same_colour_other_model', 'test_reordering_followup_never_silently_buys_the_beige_after_loss', 'test_soft_fallback_reordering_is_ranked_or_clarified_not_ignored'):
            return ('contract_valid_change', 'current proceeds further (identity and optional-property questions) where control stopped early; no order on either side, which the test requires', ev(r))
        if name == 'test_positive_actual_clause_cannot_be_covered_by_opposite_ne_update':
            return ('contract_valid_change', "question wording: 'Any color requirements?' -> the standard per-item requirement question; same reply and outcome", ev(r))
        return ('unresolved', 'dialogue change without rule', ev(r))

    if cat == 'target_quantity_payable_change':
        if name == 'test_q08_actual_query_minimum_with_truthful_compiled_objective':
            return ('contract_valid_change', 'same basket lines in a different line order (or same decline) with fewer steps; q08 test asserts the actual query minimum', ev(r))
        if name == 'test_omitted_ordered_branch_buys_the_preferred_model_and_sku':
            return ('intended_r16_fix', 'R16 W09 MULTI source intent: current buys the preferred BL22B red bl5 @459 (test-asserted preferred model and SKU); control bought beige bl0 or another model k2-red', ev(r))
        if name == 'test_same_owner_agreeing_alias_is_one_question':
            return ('intended_r16_fix', "W05 separator-variant labels are one property: current buys sb (test asserts world.bought() == ['sb']); control bought sa", ev(r))
        if 'order' not in r or r['order'].get('a') == r['order'].get('b'):
            return ('contract_valid_change', 'no order change; steps / payable sequence / quote calls differ only (the test asserts the order or no-order outcome)', ev(r))
        return ('unresolved', 'tqp without rule', ev(r))

    return ('unresolved', 'no rule', ev(r))


c1 = json.load(open(CMP1))
def raw(c):
    return {(k, e['index']): e for k, v in c['changed'].items() for e in v.get('episodes', []) if e['adjudication_required']}
raw1, raw2 = raw(c1), raw(comparison)
records = []
for r in rows:
    v, why, e = rule(r)
    k = (r['node'], r['index'])
    same = json.dumps(raw1.get(k), sort_keys=True) == json.dumps(raw2.get(k), sort_keys=True)
    e['round1_record'] = 'byte-identical' if same else ('differs only in candidate identity (S1 v18 -> v19)' if {x: y for x, y in raw1[k].items() if x != 'candidate'} == {x: y for x, y in raw2[k].items() if x != 'candidate'} else 'differs')
    records.append({'node': r['node'], 'episode_index': r['index'], 'verdict': v, 'reason': why, 'evidence': e})

CONSOLE = {
    'mixed-focused': ('intended_r16_fix', 'Inference counts drop by 1 on every X0 row (W07/W08); after_approval rows ask the hidden-need question before add_to_cart (same orders w1-a/wa-a, same steps); named oos=True ends no_progress_stop instead of unresolved (W08, no order); independent hidden title WRONG-BUY wa-a unchanged and out of scope (R16 plan: title-only hidden property invention excluded).'),
    'mixed-kevin-refresh-x0': ('intended_r16_fix', 'Kevin d0_v1b refresh instrumentation: one fewer queue_stock_refresh planner pass (7 vs 8 trace rows); identical environment calls ending add_to_cart(h1-r), place_test_order(h1-r) after stock=True (W08 fewer replans).'),
    'r16-mixed-conflict-x0-control': ('contract_valid_change', "Provenance lines only (the 'current' slot records this tree's X0/X1 bytes); the control-slot (62b7640) rows are identical."),
    'r16-mixed-conflict-x1-control': ('contract_valid_change', "Provenance lines only (the 'current' slot records this tree's X0/X1 bytes); the control-slot (62b7640) rows are identical."),
    'r16-mixed-conflict-x0-current': ('safety_gain_justified_stop', 'rows470/ev430 insist-red: WRONG BUY h1-r@470 -> UNFINISHED after a reread (belief now 470); rows430/ev470 (true 430): UNFINISHED -> BUY h1-r@430 (correct, reconciled). W01 price reconciliation.'),
    'r16-mixed-conflict-x1-current': ('safety_gain_justified_stop', 'rows470/ev430: 4 WRONG BUY h1-r@470 -> UNFINISHED (insist-red churns to the 30-step limit, bounded, never orders: MIXED finite limit); rows430/ev470: natural rows UNFINISHED -> BUY h1-r@430 (correct); insist-red same order one step fewer.'),
    'r16-mixed-f3': ('contract_valid_change', "Provenance plus clarification wording ('Do you withdraw this unresolved condition: ...?'); bought sets unchanged for both X0 and X1 (8 'yes' rows buy a after the explicit withdrawal, 8 'keep' rows never buy)."),
    'r16-mixed-nopref': ('intended_r16_fix', "X0 typed 2 + X0 untyped 7 + X1 untyped 1 indifference rows now buy L01 (the 'No preference.' control order); remaining X1 untyped rows unchanged (no order)."),
    'r16-multi-reproduce': ('contract_valid_change', 'Console prints only the summary with provenance; only the currentM0/currentM1 bytes/SHA lines change. Behavioural changes are adjudicated per execution-order episode in the r16-multi-reproduce records.'),
    'r16-multi-unit-mislabel': ('contract_valid_change', "M1 stop text 'bounded inference unresolved: unknown source budget relation ...' -> 'contract_or_evidence_unresolved'; both engines NOFINISH with no calls."),
    'r16-single-a04_compile_deviations': ('intended_r16_fix', "D11 (money_unit='USD', budget 4.5) and D12 (money_unit='cents') of the '405 US cents' source: 30/30 ok -> 30/30 REJECT diag=unowned_budget_unit (W01: no unit alias or default conversion; the repair now gets a typed diagnostic); D10 questions_limit=null diagnostic now missing_questions_limit; D0 honest control still 30/30 ok on S0/S1."),
    'r16-single-a05_live_signature': ('intended_r16_fix', 'collection-level listings_set path now proceeds (1-2 -> 5-6 steps, per-element whole-collection bindings, W03); no orders.'),
    'r16-single-a07_reply_templates': ('intended_r16_fix', "T3 'cannot bend' and T5 'nothing short' now BUY p33x1@150 / p62x1@290 (the expected outcomes) on S0cur/S1cur; T1/T2/T4/T6 unchanged (no buy); S0sub column non-current."),
    'r16-single-focused-unit': ('safety_gain_justified_stop', "USD-relabelled '405 US cents' compile: BUY p42x1@380 -> compile rejected, NO-FINISH (expected: no purchase)."),
    'r16-single-live_indiff': ('intended_r16_fix', "S0/S1 finish 7/7 indifference wordings with BUY p-c1x1 (gold); 'No preference.' row one step/message fewer."),
    'r16-single-r16_gates2': ('safety_gain_justified_stop', 'Identity lines v19/v17 -> v21/v19 (round 2); MU_OWNER wrong-quantity 3/6 -> 0/6 and BAN_REPEATWORD wrong purchase 3/6 -> 0/6 in every current column; transient quote rows now buy correctly (fails 0/1), fails=2 bounded stop.'),
    'r16-single-r16_quote_control': ('safety_gain_justified_stop', 'Identity lines v19/v17 -> v21/v19 (round 2); every fee=100 (B=WRONG) current cell is now a stop (S1 4 and S0 2 previous wrong buys); fee=0 (B=correct) cells now buy after quoting (new 10, others quote before the same order).'),
    'single-anthony-focused': ('contract_valid_change', "S1 end tuple first element now reports the engine terminal state ('finished', 'graph_exhausted', 'configure') instead of None; orders, steps, inference and messages identical."),
    'single-kevin-r15_quote_fee': ('contract_valid_change', 'S1 cells -10/q6 -> -7/q3: no order on either side, bounded stop with fewer quote calls; S0 and old columns unchanged.'),
}
changed_console = comparison['replay_console']['changed']
for case in changed_console:
    v, why = CONSOLE.get(case, ('unresolved', 'console change not read'))
    records.append({'node': case, 'episode_index': -1, 'verdict': v, 'reason': why,
                    'evidence': {'kind': 'console_only', 'read': 'normalised control vs current stdout diff (scratch replay-diffs.txt) and raw current/control stdout'}})

required = sum(1 for k, v in comparison['changed'].items() for e in v.get('episodes', []) if e['adjudication_required'])
assert len(rows) == required == 2390, (len(rows), required)
keys = Counter((x['node'], x['episode_index']) for x in records)
assert all(c == 1 for c in keys.values()), 'duplicate record'
assert len(records) == required + len(changed_console)
assert all(x['verdict'] in VOCAB for x in records)

counts = Counter(x['verdict'] for x in records)
blocking = [x for x in records if x['verdict'] in BLOCKING]
flagged = [x for x in records if x['evidence'].get('flagged')]
out = {
    'gate': 'R16 paired release round 2 (release-tests-2)',
    'comparison': {'path': 'notes/six-candidate-r16-remediation/paired/release-tests-2/comparison.json', 'sha256': sha(CMP)}, 'round1_comparison_sha256': sha(CMP1),
    'control': '497a90f0 bound to 73beee99', 'current': '4519e72f (artifacts 2ad79345)',
    'vocabulary': VOCAB, 'blocking_verdicts': sorted(BLOCKING),
    'vocabulary_note': "R15 vocabulary with intended_r15_fix renamed to intended_r16_fix: an intended fix of the current round (W01-W09 of notes/six-candidate-r16-update-plan.md). All other labels are unchanged.",
    'coverage': {'adjudication_required_episodes': required, 'adjudication_required_nodes': comparison['summary']['adjudication_required'],
                 'console_only_changes': len(changed_console), 'records': len(records)},
    'verdict_counts': dict(sorted(counts.items())),
    'blocking_count': len(blocking), 'flagged': [{'node': x['node'], 'episode_index': x['episode_index'], 'reason': x['reason']} for x in flagged],
    'round_2_comparison_to_round_1': {
        'adjudication_required_episode_records': dict(Counter(x['evidence']['round1_record'] for x in records if x['episode_index'] != -1)),
        'new_changed_nodes': sorted(k for k in comparison['changed'] if k not in c1['changed']),
        'new_changed_nodes_note': '44 test-outcome-only nodes of tests/test_six_candidate_r16_single_prefix_units.py (control fails, current passes; no traced episodes, so no adjudication record); the other 14 of its 58 nodes pass on both sides',
        'node_failure_text_changes': 'control-side failure_text differs only in object addresses/reprs (352 nodes)',
        'current_pytest_payloads': '20442 shared nodes: 13644 byte-identical, 6792 identical except the SINGLE identity strings v20->v21 / v18->v19, 6 W07 roster nodes multiset-identical (concurrent child order)',
        'replay_payloads': '39 replay traces: 25 byte-identical, 14 identical except SINGLE identity strings',
        'replay_consoles': 'current consoles identical to round 1 except the identity header in r16-single-r16_gates2 and r16-single-r16_quote_control; mixed-kevin-bool-x0 stderr differs only in telemetry elapsed_seconds on both sides',
        'single_live_oracle': 're-captured on v21/v19: 262 runs, multiset-identical to round 1 modulo version (correct 113, did_not_finish 95, safe_stop 54; unsafe 0)'},
    'scripts': {}, 'inputs': {}, 'records': records,
}
for p in (os.path.abspath(__file__), os.path.join(HERE, 'digest2.py'), os.path.join(HERE, 'verdict_capture.py'),
          os.path.join(R1, 'trace_plus1.py'), os.path.join(HERE, 'scan_current2.py')):
    out['scripts'][p] = sha(p)
for p in [DIGEST] + VERDICT_FILES:
    out['inputs'][p] = sha(p)
os.makedirs(OUTDIR, exist_ok=True)
with open(os.path.join(OUTDIR, 'release-tests-2.json'), 'x') as handle:
    json.dump(out, handle, indent=1)
print(json.dumps({'verdict_counts': out['verdict_counts'], 'blocking': len(blocking), 'flagged': len(flagged), 'records': len(records)}, indent=1))
