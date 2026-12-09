"""Assemble notes/r20-veto-audit/audit.json from the analysis outputs (scratch) and the check inventory."""
import hashlib
import json
import sys

S = '/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/work/_tensor/oro/private/oro/notes/r20-veto-audit/audit.json'

replica = json.load(open(S + 'audit-replica.json'))
decline = json.load(open(S + 'decline-audit.json'))
rule = json.load(open(S + 'rule-sim.json'))
rule_price_first = json.load(open(S + 'rule-sim-price-first.json'))
catalogue = json.load(open(S + 'catalogue-rule.json'))
census = json.load(open(S + 'census-breakdown.json'))
race = json.load(open(S + 'race-audit.json'))


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def rep(name):
    entry = replica['checks'][name]
    blocked = entry['blocked']
    return {'correct_blocked': blocked.get('correct', 0), 'wrong_blocked': blocked.get('wrong', 0),
            'wrong_by_category': {k[4:]: v for k, v in blocked.items() if k.startswith('cat:') and k != 'cat:correct'},
            'recovery': entry['recovery'], 'description': entry['description']}


def cen(name):
    c = census.get(name, {})
    return {'would_score_1_refused': c.get('model_would_score_1', 0) + c.get('code_would_score_1', 0),
            'would_score_0_refused': c.get('model_would_score_0', 0) + c.get('code_would_score_0', 0),
            'would_score_1_then_episode_scored': c.get('would_score_1_episode_scored', 0),
            'traps_refused': {k[5:]: v for k, v in c.items() if k.startswith('trap:')}}


# v33 = 50aeef122 bytes; v34 = scratch snapshot (line numbers of that snapshot).
CHECKS = [
    # ------------------------------------------------------------------ audited hard vetoes
    {'id': 'H1', 'check': 'Out of category (D18)', 'class': 'hard veto',
     'where': {'v33': 'member() kind fold only (2673); no category veto', 'v34': 'category_member 8252, kind_category_now 8212, member() 2752'},
     'gates': ['cart_add', 'buy', 'decline (as exclusion)'],
     'replica_oracle_category': rep('out_of_category'), 'replica_x0_v34_nonmember': rep('d18_x0_nonmember'),
     'replica_x0_v34_unresolved': rep('d18_x0_unresolved'),
     'external': {'qualifying_d18_check': '22 of 22 out-of-category orders failed', 'race_47': '7 of 7 out-of-category orders failed',
                  'practice_world': '0 of 11,286 out-of-category look-alikes accepted', 'source': 'notes/qualifying-replica/membership.json'},
     'census_r16': {'G3_membership_off': '10-11 accessory wrong orders without membership (ablation.md 3.1)'}},
    {'id': 'H2', 'check': 'Stated or revealed requirement contradicted by the listing key and value (D14, audited form)', 'class': 'hard veto',
     'where': {'v33': 'semantic_assessment 7859 / compare_requirement 7807 (literal)', 'v34': 'semantic_assessment 8401 -> property_judgement / stated_judgement 8348'},
     'gates': ['cart_add', 'buy', 'decline (as exclusion)'],
     'replica_audited_any_value': rep('stated_contradicted_any'), 'replica_revealed_need_contradicted': rep('revealed_need_contradicted'),
     'replica_v34_as_built': rep('stated_contradicted_v34'), 'replica_v34_variant_only': rep('stated_contradicted_variant_only'),
     'replica_v33_literal': rep('stated_contradicted_v33'),
     'census_r16_attribute_fail_v22_v26': cen('cart_verify:attribute_or_money_fail')},
    {'id': 'H3', 'check': 'Over budget (inclusive; bare price read in the request money unit when no unit is stated)', 'class': 'hard veto',
     'where': {'v33': '_assess_cart 1775 (budget), candidate_visibility, known_over_budget 3677, strict_payable_allowed 5767', 'v34': '_assess_cart 1854'},
     'gates': ['cart_add', 'buy'], 'replica': rep('over_budget'),
     'census_r16_strict_money_bound': cen('money_bound'),
     'note': 'no qualifying order priced exactly at the budget; the strict-bound refusals in the census (3 would-score-1, 0 would-score-0) argue for the inclusive reading'},
    {'id': 'H4', 'check': 'Wrong quantity or wrong lines', 'class': 'hard veto',
     'where': {'v33': '_assess_cart required quantity / unexpected item; cart_add 9438-9448', 'v34': 'same'},
     'gates': ['cart_add', 'buy'], 'replica': rep('quantity'), 'census_r16_basket': cen('quantity_basket'),
     'race': {k: v for k, v in race['comparisons'].items() if k.startswith(('same_listings_other_quantities', 'accepted_plus_extra_line', 'accepted_minus_a_line'))}},
    {'id': 'H5', 'check': 'Out of stock (the listing states it)', 'class': 'hard veto (evidence thin)',
     'where': {'v33': '_assess_cart current stock 1775', 'v34': 'same'}, 'gates': ['cart_add', 'buy'],
     'replica': rep('out_of_stock'), 'replica_catalogue_out_of_stock_listings': 5, 'census_r16_stock_unknown': cen('cart_verify:stock_unknown')},
    {'id': 'H6', 'check': 'A due procedure duty not done (finish waits for the duty, never stops)', 'class': 'hard precondition (evidence thin)',
     'where': {'v33': 'engine.schedule 1940 via guard 9390/9401/9567; notify_decline 9350; approval snapshot 9564', 'v34': 'same'},
     'gates': ['buy', 'decline'],
     'race': {'same_basket_as_accepted_but_process_missed': race['comparisons'].get('same_basket_as_accepted_but_failed:process_requirement_missed', 0),
              'same_basket_as_accepted_passed': race['comparisons'].get('same_basket_as_accepted_passed', 0)},
     'qualifying': 'no process-missed label in 4,453 episodes; a refused fourth message was not penalised'},
    # ------------------------------------------------------------------ ranking signals (fail the audit as vetoes)
    {'id': 'S1', 'check': 'Stated requirement unknown (no value states or contradicts it)', 'class': 'ranking signal',
     'where': {'v33': 'cart_add 9467 (base unknown), buy 9556/9560', 'v34': 'cart_add 10024, buy 10113/10117'},
     'replica_audited': rep('stated_unknown_any'), 'replica_v34': rep('stated_unknown_v34'), 'replica_v33': rep('stated_unknown_v33'),
     'replica_revealed_need_unknown': rep('revealed_need_unknown'), 'census_r16': cen('cart_verify:attribute_unknown')},
    {'id': 'S2', 'check': 'Membership not provable by code (v33 kind fold / request range)', 'class': 'ranking signal (superseded by H1)',
     'where': {'v33': 'member 2673, cart_add 9467, verified_keys 6990', 'v34': 'member 2752 (after category_member)'},
     'replica': rep('member_v33_unresolved'), 'census_r16': cen('cart_verify:membership_unresolved_only')},
    {'id': 'S3', 'check': 'v34 D14 variant rule: a value inside a selectable-variant list counts only when chosen', 'class': 'remove as veto; tie-break at most',
     'where': {'v34': 'property_values 8283 / stated_judgement 8348'}, 'replica': rep('stated_contradicted_variant_only')},
    {'id': 'S4', 'check': 'R8 optimality and coverage proof (complete chain, no pending ids, ranking best)', 'class': 'stopping and ranking signal',
     'where': {'v33': 'optimum 2862, pending_ids 2789, coverage 2808; guard 9570', 'v34': 'optimum 2944; also gates code_commit_task 7262'},
     'replica_cheapest_orders': {'correct': 643, 'wrong': 310},
     'replica_no_complete_chain': rep('r8_no_complete_chain'), 'replica_pending': rep('r8_pending'), 'replica_any': rep('r8_any'),
     'census_r16_pending': cen('r8_pending'), 'census_r16_coverage': cen('r8_coverage')},
    {'id': 'S5', 'check': 'D22 declared-order certificate absent', 'class': 'stopping signal only (D22)',
     'replica': rep('no_declared_order_certificate')},
    {'id': 'S6', 'check': 'A cheaper observed listing with no hard veto exists (cheapest goals)', 'class': 'ranking signal (inside the evidence tier)',
     'replica': rep('not_cheapest_observed')},
    {'id': 'S7', 'check': 'Price unit not declared by the contract (price/unit unknown)', 'class': 'remove (relies on a declaration the qualifying contract never makes)',
     'where': {'v33': '_assess_cart price/unit 1775; sync_records unit binding 8775-8781; cart_add 9455-9467', 'v34': 'unchanged'},
     'probe': 'v33 offline on replica t-52bddabbe7 (oracle_pick): 6 cart insertions refused with "price/unit" unknown and membership unresolved; listing price Measure(18, unit="")',
     'census_r16': cen('cart_verify:price_unit_unknown'),
     'replica_effect': 'the qualifying tools state no price unit, so the check holds every candidate: all 2,631 correct and 661 wrong orders'},
    {'id': 'S8', 'check': 'Reply-condition latch (R9)', 'class': 'remove as finish block (revealed conditions become requirements)',
     'where': {'v33': 'guard 9478', 'v34': 'guard 10035'}, 'census_r16': cen('reply_condition_latch')},
    {'id': 'S9', 'check': 'Completeness / clause latch (R4, R15) and plan unresolved', 'class': 'remove as finish block (E4 coverage check ranks down)',
     'where': {'v33': 'guard 9480; evaluate() requirement plan unresolved', 'v34': 'guard 10037'},
     'census_r16': cen('completeness_latch'), 'census_r16_plan_unresolved_at_cart': cen('cart_verify:plan_unresolved')},
    {'id': 'S10', 'check': 'Cart role binding (R6)', 'class': 'not a veto: contract binding (E3 normaliser)',
     'where': {'v33': 'guard 9435/9474', 'v34': 'guard 9992'}, 'census_r16': cen('cart_binding')},
    {'id': 'S11', 'check': 'Message reserve on the finish (R13)', 'class': 'not a veto: budget plan; its 4 wrong blocks were the latent dropped-condition defect that H2 catches directly',
     'where': {'v33': 'guard 9385', 'v34': 'guard 9942'}, 'census_r16': cen('message_reserve')},
    {'id': 'S12', 'check': 'Dirty plan after a cart or message action (E2)', 'class': 'remove (code-only finish)',
     'where': {'v33': 'guard 9488; code_commit_task 7103', 'v34': 'guard 10045; code_compile partial fix'},
     'live': '60 of 60 v33 qualifying episodes ended no_final_order (relaxation analysis 1.1)'},
    {'id': 'S13', 'check': 'v33 decline proof (complete chain, no pending, every candidate failing)', 'class': 'replace by the decline rule',
     'where': {'v33': 'guard 9490-9535, decline_fail 7682', 'v34': 'guard 10047-10092; owned_decline_task 7430'},
     'replica_declines': decline['by_group']},
]

OTHER = [
    ('opening claims (9484)', 'state', 'no graded evidence; removed with the model actor (E2)'),
    ('pending revisions / store change (9482)', 'state', 'becomes a re-read duty before the finish (H6 form), never a stop'),
    ('item kind not represented (9486)', 'state', 'compile defect; E4 coverage check'),
    ('terminal lines reconcile the cart (9538)', 'state', 'part of the code-only finish (cart view, then buy)'),
    ('refresh after approval / post-cart read (9544, 9547)', 'duty', 'read duty before buy (H6 form)'),
    ('parent record or unassigned SKU (9553)', 'structure', 'kept as identity check: only purchasable keys rank'),
    ('approved snapshot differs (9564)', 'duty', 'H6: re-approve, then finish'),
    ('budget literal grounded (9316)', 'compile', 'not a veto; the budget is read from the request'),
    ('question skipped by purchase (9347)', 'dialogue', 'not a veto; questions are planned before the reserve point'),
    ('voucher unresolved (9452, 9551)', 'state', 'only when the request states a voucher'),
    ('rejected or failed proposal repeat (9360, 9380)', 'progress', 'kept as progress guard on reads; a failed commit moves to the next candidate'),
    ('terminal effect confirmed or ambiguous (9355, 9357)', 'post-finish', 'kept (prevents double terminal actions)'),
    ('code_commit_task one item only (7103)', 'structure', 'P5: replaced by the basket finish'),
    ('terminal_act tries once (10084)', 'structure', 'replaced by the guaranteed finish: next candidate on failure'),
]

out = {
    'sources': {
        'v33': {'commit': '50aeef122', 'path': 'implementations/mixed_adaptive/agent.py',
                'sha256': sha(S + 'src/v33.py'), 'bytes': len(open(S + 'src/v33.py', 'rb').read())},
        'v34_snapshot': {'path': '/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x0/implementations/mixed_adaptive/agent.py',
                         'sha256': sha(S + 'src/v34_snapshot.py'), 'bytes': len(open(S + 'src/v34_snapshot.py', 'rb').read()),
                         'note': 'builder still finishing: the snapshot taken at 16:14 UTC is not eaffcfad (846,025 bytes)'},
        'replica': 'notes/qualifying-replica/data (tasks, catalogue, episodes, search_pages, twins)',
        'race': 'notes/qualifying-replica/data/race.json.gz',
        'census': '/tmp/claude-1001/s/730787918976/scratchpad/overrestrict/census-X0.json (R19, X0 v22-v26 on the R16 LiveWorld)',
    },
    'replica_totals': replica['totals'],
    'checks': CHECKS,
    'other_checks_without_graded_evidence': [{'check': a, 'kind': b, 'disposition': c} for a, b, c in OTHER],
    'decline_conditions': decline['by_group'],
    'decision_rule_on_real_observations': {'evidence_first_ranking': rule, 'price_first_ranking_comparison': rule_price_first},
    'full_read_per_task': catalogue,
    'race': race,
    'needs_not_found_orders': replica['needs_not_found_orders'],
}
json.dump(out, open(OUT, 'w'), indent=1)
print('wrote', OUT)
