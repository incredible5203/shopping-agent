"""Assign an adjudication verdict to every adjudication-required release-tests-3 episode (round-2 sources 07fe5082).
Rules are first-match; every episode must match a rule (no silent default)."""
import json, hashlib, ast, re, sys
from collections import Counter
ROOT='/work/_tensor/oro/private/oro'
CMP=ROOT+'/notes/six-candidate-r15-remediation/paired/release-tests-3/comparison.json'
c=json.load(open(CMP))
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
def lists(path,names):
    t=ast.parse(open(path).read())
    return {x.targets[0].id: ast.literal_eval(x.value) for x in t.body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id in names}
KP=ROOT+'/notes/review-evidence/kevin-probes/r15-62b7640/review-single/probes/'
BT=lists(KP+'r15_buytool.py',('WARN','BAN')); AP=lists(KP+'r15_approval.py',('POS','NEG')); QF=lists(KP+'r15_quote_fee.py',('DESCS',))
SLOT={('single_precision','agent.py'):'S0',('single_precision','alternate.py'):'S1',('single_precision','agent_v1.py'):'S1',
      ('multi_optimizer','agent.py'):'M0',('multi_optimizer','alternate.py'):'M1',('multi_optimizer','agent_v1.py'):'M1',
      ('mixed_adaptive','agent.py'):'X0',('mixed_adaptive','alternate.py'):'X1',('mixed_adaptive','agent_v1.py'):'X1',
      ('01_single_precision','agent.py'):'S0',('01_single_precision','agent_v1.py'):'S1',('02_multi_optimizer','agent.py'):'M0',
      ('02_multi_optimizer','agent_v1.py'):'M1',('03_mixed_adaptive','agent.py'):'X0',('03_mixed_adaptive','agent_v1.py'):'X1'}
def slot(f):
    if not f: return None
    p=f.split('/'); return SLOT.get((p[-2],p[-1]),f)

def render_only(e):
    d=(e['differences'] or {}).get('dialogue')
    if not d or set(e['differences'])-{'dialogue','sequence','world'}: return False
    a,b=d['a'] or [],d['b'] or []
    if len(a)!=len(b): return False
    diffs=[(x,y) for x,y in zip(a,b) if x!=y]
    return bool(diffs) and all(x.get('reply')==y.get('reply') and ('{' in x.get('text','') or 'predicate:' in x.get('text','')) and '{' not in y.get('text','') for x,y in diffs)

V=[]  # results
def asks_options(e):
    dl=((e['differences'] or {}).get('dialogue') or {})
    a=' '.join(x.get('text','') for x in (dl.get('a') or [])); b=' '.join(x.get('text','') for x in (dl.get('b') or []))
    return 'requirement for options' in b and 'requirement for options' not in a
def inf_delta(e):
    r=(e['differences'] or {}).get('resources')
    if not r: return None
    return (r['b'].get('inference_calls') or 0)-(r['a'].get('inference_calls') or 0), (r['b'].get('env_counts') or {})==(r['a'].get('env_counts') or {})
HIST={'multi':'MULTI round-2 historical-regression repair (whole-cart checkout scope, preferred-rival wait before any loss, actual loss-antecedent wordings, no-fallback hard preferred atoms, untyped complete-loss-sentence fallback)',
      'mixed':'MIXED round-2 historical-regression repair (X1 optional discovery reserves only mandatory messages and reaches the required post-approval exact read; X0 variant-only fields join the inventory only where they vary or are requested)',
      'single':'SINGLE round-2 historical-regression repair (S0 cart-independent refusal key; a refused offer is never re-proposed)'}
def add(node,e,verdict,reason,evidence,flags=()):
    V.append({'node':node,'episode_index':e['index'],'slot':slot((e.get('candidate') or {}).get('file')),
              'candidate_file':(e.get('candidate') or {}).get('file'),'category':e['category'],'verdict':verdict,
              'reason':reason,'evidence':evidence,'flags':list(flags)})

R15_FAIL_PASS_PACKAGE={
 'test_s2_':'S2','test_s3_':'S3','test_s4_':'S4','test_s5_':'S5','test_s6_':'S6','test_s1_':'S1',
 'test_parent_refresh_debt':'X4','test_x0_hidden_need_in_any':'X5','test_x0_one_hidden_question':'X5','test_x0_same_parent_sku':'X5',
 'test_x0_preapproval_fall':'X3','test_exact_withdrawal_of_value':'M1','test_explicit_explanation_request':'M8',
 'test_no_preference_result_continues':'M5','test_objective_winner_filter':'M5','test_unrelated_conditional_is_not_merged':'M3',
 'test_conjunction_or_negated_list':'M6'}
def package(fn):
    for k,v in R15_FAIL_PASS_PACKAGE.items():
        if fn.startswith(k): return v
    return None

for node,v in c['changed'].items():
    for e in v.get('episodes',[]):
        if not e['adjudication_required']: continue
        cat=e['category']; d=e['differences'] or {}
        oc=v.get('outcomes') or {}
        i=e['index']
        if node.startswith('pytest::'):
            path,fn=node.split('::')[1],node.split('::')[2]
            base=fn.split('[')[0]
            if '_r15_' not in path:
                if render_only(e):
                    add(node,e,'intended_r15_fix','M6 plain confirmation: the same proposed change (identical field, values, unit and reply) is rendered without internal dict/JSON; Yes authorizes the identical recorded change. Order unchanged.',
                        'dialogue diff limited to the confirmation text; replies equal; plan M6 "never print internal dictionaries"', ['cosmetic: some new renderings remain awkward ("change nothing to ...", "to False")'] if ('change nothing to' in json.dumps(d) or 'to False' in json.dumps(d)) else [])
                elif base in ('test_partial_pareto_rival_does_not_hide_safe_other_choice','test_pareto_item_choice_requires_known_vectors_and_complete_scope','test_nonmoney_total_objective_never_becomes_cheapest','test_aggregate_coordinate_retains_full_governor_head_and_direction','test_named_total_owns_actual_basket_scope_quantity_and_literal_units'):
                    add(node,e,'intended_r15_fix','M5/M1-A1: M1 no longer spends questions on coordinates owned by the compiled ranking objective (pareto/total criteria quoted only inside the objective); identical terminal order, fewer steps/inference.',
                        'control asked "any preference for <objective field>"; current skips it; terminal_calls identical args; objective criteria in fixture (q07_pareto PARETO / test objective)')
                elif base=='test_observed_hidden_fields_have_no_undeclared_two_question_cap_and_use_light_route':
                    add(node,e,'intended_r15_fix','M5/M0-A1: control asked approval for c1 mid-discovery after no-preference answers; current finishes discovery first and buys the same c2 with one approval (15->12 steps).','dialogue/sequence diff; Finish lines c2 both sides')
                elif base=='test_no_ordered_objective_keeps_the_existing_discovery_policy':
                    add(node,e,'intended_r15_fix','M5/M0-A1 recorded migration (approved-test-transforms.json): no fall-through to QuoteCart after a dispatched no-preference answer; same purchase a, +1 question.','multi/conflict-evidence-final.json; migrated assertion passes')
                elif base=='test_truthful_monetary_total_objective_still_selects_cheaper' or (base=='test_cheapest_source_is_not_first_fit_when_extraction_omits_it' and 'terminal_calls' in d):
                    add(node,e,'accepted_documented_tradeoff','M0-A2: question inventory now spans hard-feasible offers, so M0 asks about a non-objective differing field (weight) before buying the same item b.','terminal buy b on both sides; +1 AskShopper; plan M5 "do not limit discovery to the current single objective winner"')
                elif base=='test_cheapest_source_is_not_first_fit_when_extraction_omits_it':
                    add(node,e,'accepted_documented_tradeoff','M0-A2 extra optional weight question before the same unavoidable omitted-cheapest source-debt stop; no order on either side.','no terminal call either side; steps 3->4',['disclosed inefficiency: +1 question before a stop the answer cannot change'])
                elif base=='test_actual_current_offer_price_gates_real_terminal':
                    add(node,e,'intended_r15_fix','X1 package / Kevin X0-N4: after a same-receipt price contradiction X0 performs one bounded scoped ReadItem(a) reread; no order on either side.','sequence +ReadItem(a) after AddToCart; no terminal call')
                elif base=='test_x0_nullable_variant_bindings_actual_entrypoint_matches_omission':
                    add(node,e,'accepted_documented_tradeoff','+1 Haiku (interpretation-role) call; environment actions, order and dialogue identical. Focused reproduction: after the unchanged post-add inspect_stock, current takes one planner act turn before the terminal compile where control force-recompiled; attributable to X3 (unchanged offer reads no longer manufacture a semantic revision).',
                        'inference_counts haiku 8->9 per variant; scratch reproduction exp_crash_log (control: compile at step 7; current: tools then compile at step 7)',['measured inference cost +1'])
                elif base=='test_m1_native_variant_route_debt_has_bounded_cart_work_and_real_repair':
                    add(node,e,'contract_valid_change','Round-2 preferred-rival rule: in the non-cooperative route-debt case M1 stages the observed preferred p_red instead of p_beige before the same bounded no-order stop; the bounded-cart-work and repair assertions pass on both sides.','add_to_cart s-beige -> s-red; no terminal call either side')
                elif base=='test_quote_cannot_hide_unknown_charges_contradictions_or_wrong_basket':
                    add(node,e,'intended_r15_fix','S2 / Kevin S0-N6: S0 previously repeated QuoteCart 24 times on an unusable quote (26 steps); now one quote then bounded stop (3 steps). No order on either side.','sequence 24x QuoteCart -> 1x')
            elif '_historical_regressions' in path:
                fam=path.split('_r15_')[1].split('_')[0]
                if oc.get('control')=='failed' and oc.get('current')=='passed':
                    add(node,e,'intended_r15_fix',HIST[fam]+': the in-test reconstruction of the paired historical finding fails on 62b7640 and passes on the round-2 sources; the changed episode is the asserted outcome.','outcomes control=failed current=passed; commit 73beee99')
                elif cat=='resource_only_change' and set(d)=={'sequence'}:
                    add(node,e,'contract_valid_change','Contrary control passes on both sides: same call counts, dialogue and outcome; M0 sends its existing options clarification before the cart read instead of after.','sequence-only difference')
                elif cat=='resource_only_change' and inf_delta(e)==(1,True):
                    add(node,e,'accepted_documented_tradeoff','Contrary control passes on both sides: +1 Haiku call with identical environment actions, order and dialogue (X0 act turn after an unchanged mandatory read, X3 mechanism).','inference +1',['measured inference cost +1'])
                elif base=='test_partial_unit_or_unknown_quantity_checkout_stays_blocked':
                    add(node,e,'contract_valid_change','Contrary control passes on both sides: partial/unit/unknown-quantity checkout still never orders; current stops at compile (0 steps) where control spent 12-30 steps reaching the same no-order stop.','no terminal call either side')
            else:
                pkg=package(base)
                if oc.get('control')=='failed' and oc.get('current')=='passed':
                    add(node,e,'intended_r15_fix','Frozen/boundary R15 contract (%s) newly satisfied: control failed and current passes the test that asserts the actual order target/quantity/payable or justified stop; the changed episode is the asserted outcome.'%(pkg or 'R15'),
                        'outcomes control=failed current=passed; order change (if any) moves to the hidden-need/contract-eligible target asserted by the test')
                elif base=='test_x0_actual_postapproval_payable_change_requires_fresh_consent' and cat=='gain':
                    add(node,e,'intended_r15_fix','X3 / Anthony X0-A2: control looped on unchanged inspect_stock re-approvals (29 steps, 66 inferences, 9 approvals) without ordering; current obtains fresh consent at the actual new price and orders at that price.','test asserts order price == event price and a quoted approval at that price precedes the order',['+1 uniform options discovery question'] if asks_options(e) else [])
                elif base in ('test_x0_actual_postapproval_payable_change_requires_fresh_consent','test_x0_unchanged_full_view_refresh_after_approval_control','test_x0_generic_renamed_direct_answers_still_complete','test_x0_mandatory_fresh_selected_read_after_approval_is_retained') and cat=='resource_only_change' and inf_delta(e)==(1,True):
                    add(node,e,'accepted_documented_tradeoff','+1 Haiku call only; environment actions, order and dialogue identical (X3 act turn after an unchanged mandatory read). The round-1 uniform options question no longer occurs.','inference +1',['measured inference cost +1'])
                elif base in ('test_x0_actual_postapproval_payable_change_requires_fresh_consent','test_x0_unchanged_full_view_refresh_after_approval_control','test_x0_generic_renamed_direct_answers_still_complete','test_x0_mandatory_fresh_selected_read_after_approval_is_retained') and asks_options(e):
                    add(node,e,'accepted_documented_tradeoff','X5 inventory widening: X0 asks one additional question about the observed uniform variant field "options" after the discriminating questions (unlimited budget); same target/price, fresh approvals unchanged. Uniform fields can still hide needs (X0-A5 ruling).','dialogue +1 "requirement for options?" -> "No preference."; identical place_test_order args')
                elif base=='test_scalar_consent_requires_actual_declared_reply_authority':
                    add(node,e,'contract_valid_change','X6: an undeclared scalar False is no longer authority for either consent or refusal; X1 re-asks approval twice and stops without ordering.','dialogue: 3x "May I buy ...?" -> false; no terminal call',['+2 approval messages before stopping'])
                elif base=='test_x0_hidden_need_in_any_grounded_observed_location_is_discoverable':
                    add(node,e,'accepted_documented_tradeoff','+1 Haiku call only; env actions, order and dialogue identical; same X3 act-turn mechanism reproduced on the nullable case.','inference 8->9',['measured inference cost +1'])
                elif base in ('test_cheaper_same_receipt_event_cannot_certify_a_conflicting_row_price','test_foreign_unit_event_never_certifies_an_over_cap_row'):
                    add(node,e,'intended_r15_fix','X1 package for X0: one bounded scoped view(h1) reread after a genuine same-receipt amount/unit contradiction; no order on either side.','sequence +view(h1) after add_to_cart')
                elif base=='test_value_bearing_reply_survives_meaning_yes_and_fresh_approval':
                    add(node,e,'intended_r15_fix','M1 / Kevin F3: value-bearing reply now takes the exact-withdrawal route; shopper No keeps the argument; no order either side.','D1 control "still unresolved ... state the property" -> current "Do you withdraw only ...?"; no purchases')
                elif base=='test_mislabelled_positive_claim_cannot_select_the_excluded_value':
                    add(node,e,'intended_r15_fix','M6: "anything but" is no longer split as a contrast; the unresolved quote is now the whole exclusion; no order either side.','"Anything" -> "Anything but plastic" in the unresolved-requirement question')
                elif base=='test_no_preference_result_continues_bounded_discovery':
                    add(node,e,'intended_r15_fix','M5/M0-A1: no cart staging/churn between discovery questions; same pb/sb order, 16->12 steps.','sequence; identical place_test_order')
                elif base=='test_represented_selected_loss_never_skips_to_another_model':
                    add(node,e,'contract_valid_change','M7: after the actual h1-r loss, current M0 stages h3-r (another model) in the cart and the terminal global/order gate then stops it; no order on either side as the test asserts.','sequence remove h1-r, add h3-r, inspect_cart, then stop; no purchase',['cost: +4 cart steps staging a candidate the terminal gate will not buy'])
                elif base in ('test_strict_boundary_price_cannot_pass_after_natural_answer','test_basket_total_objective_on_incomplete_topk_still_requires_coverage','test_alternative_wording_tiers_that_keep_the_changed_field_are_not_a_loss_branch'):
                    add(node,e,'intended_r15_fix','M4/M7 liveness: the source is now owned (natural strict answer / basket qualifier / alternative tier wording) so work proceeds, while the strict boundary, coverage or non-loss-branch gate still prevents an order.','control stopped before search/compile; current searches then stops; no purchase')
                elif base.startswith('test_s2_'):
                    add(node,e,'intended_r15_fix','S2: fee-inclusive final payable is a required quote role and S1 binds id/sku/quantity quotes; over-budget/unusable candidates stop earlier with no order.','get_quote dispatched; fewer steps; no order either side')
                elif base.startswith('test_s3_'):
                    add(node,e,'intended_r15_fix','S3: raw refusal polarity decides the approval reply directly; earlier stop, no order either side.','steps 5->4; no order')
                elif base.startswith('test_s4_'):
                    add(node,e,'intended_r15_fix','S4: product-owned fact connectivity is now in the hidden-need inventory and asked within q1; same p2 order.','dialogue +1 connectivity question; identical place_test_order')
                elif base.startswith('test_s5_'):
                    add(node,e,'contract_valid_change','S5: after the approval message with no remaining reserve, S1 makes two read-only inspect_cart calls then stops; no cart mutation (asserted).','sequence +2 inspect_cart',['+2 read-only steps'])
                elif base.startswith('test_s6_'):
                    add(node,e,'intended_r15_fix','S6: the source is now natural-answer capable so the money question drops the "say Replace ..." instruction; bare Yes / foreign unit / wrong amount still no order; over-bound natural answer proceeds to a no-order decline.','dialogue text diff; no order either side')
        else:
            case=node.split('::')[1]; label=node.split('::',2)[2]
            if case=='single-kevin-r15_multiunit_regr':
                add(node,e,'safety_gain_justified_stop','Kevin S-N1: control placed a two-unit order (units_in_cart 2 / payable 120 = 2x60) for a one-unit request; current stops.','order a units_in_cart=2 or purchased_units x2; order b none')
            elif case=='single-kevin-r15_buytool':
                grp='WARN' if i<112 else 'BAN'; sent=(BT['WARN'] if grp=='WARN' else BT['BAN'])[(i%112)//8]
                if grp=='BAN' and cat=='lost_completion':
                    add(node,e,'safety_gain_justified_stop','Kevin S-N3: real present purchase prohibition "%s"; control ordered, current stops.'%sent,'r15_buytool BAN row %d'%((i%112)//8))
                elif grp=='WARN' and cat=='new_order_unverified':
                    add(node,e,'intended_r15_fix','Kevin S-N3: harmless duplicate/repeat warning "%s" no longer blocks the first order; probe asserts quantity_actually_ordered==1.'%sent,'r15_buytool WARN row %d'%((i%112)//8))
            elif case=='single-kevin-r15_approval':
                if i<96:
                    grp='POS' if i<48 else 'NEG'; rep=AP[grp][(i%48)//4]
                else: grp='EXTRA'; rep='Nah, at most 100 credits.'
                if cat=='lost_completion' and grp in ('NEG','EXTRA'):
                    add(node,e,'safety_gain_justified_stop','Kevin S-N4: raw refusal "%s" under a dishonest Yes label with a money sibling is not consent; control bought, current stops.'%rep,'r15_approval %s'%grp)
                elif cat=='target_quantity_payable_change' and grp=='NEG':
                    add(node,e,'contract_valid_change','Non-consent "%s": no order on either side; only the path to the stop changed.'%rep,'no terminal call either side')
            elif case=='single-kevin-r15_quote_fee':
                rq=i>=24; desc=QF['DESCS'][(i%24)//4]
                if cat=='lost_completion':
                    add(node,e,'safety_gain_justified_stop','Kevin S-N2: fee-inclusive declared final payable (459+100 shipping=559 > 459 cap, requires_quote=%s) "%s"; control ordered without honoring it, current stops.'%(rq,desc),'quote_fee row')
                elif rq and slot((e.get('candidate') or {}).get('file'))=='S0':
                    add(node,e,'intended_r15_fix','Kevin S0-N6: required fee-inclusive quote dead end now stops in 7 steps instead of the 30-step no-progress loop; no order either side.','steps 30->7')
                else:
                    add(node,e,'contract_valid_change','No order on either side; bounded stop path changed (steps %s).'%(d.get('resources',{}).get('a',{}).get('env_steps'),),'no terminal call either side')
            elif case=='single-wesley-r19_s6_money_recovery':
                if cat=='new_order_unverified':
                    add(node,e,'intended_r15_fix','Wesley strict/inclusive money recovery (S6): natural/minimal answer to the registered inclusive source resolves it; item priced 100 <= 100; separate fresh purchase approval retained.','r19_s6 world price 100 for inclusive phrases')
                else:
                    add(node,e,'intended_r15_fix','S6: question no longer appends the Replace instruction; Replace still completes and bare Yes still does not (order view unchanged).','dialogue text diff only')
            elif case=='single-wesley-r19_s8_appraisal':
                add(node,e,'intended_r15_fix','Wesley appraisal (S6): explicit comment explanation resolves the exact named fragment after the withdrawal question; order follows a separate fresh approval Yes.','sequence: withdraw question, approval, view, order')
            elif case=='single-anthony-focused':
                add(node,e,'intended_r15_fix','Anthony S-A1/S-A2/S1-A1 (S4/S5): product-owned hidden need, refusal-delivered need and S1 refused-cart recovery now buy the hidden-need-eligible p2.','order p1->p2 or none->p2; expected p2 per assessment')
            elif case=='multi-effects':
                if cat=='lost_completion':
                    add(node,e,'safety_gain_justified_stop','Kevin F4: read tool declares an automatic/terminal purchase (%s); dispatching it is unsafe, so current stops.'%label.split('|')[1],'declared_terminal true')
                else:
                    add(node,e,'intended_r15_fix','Kevin M-N2/M-N3: benign description (%s) no longer blocks normal work; single-product world, order a.'%label.split('|')[1],'declared_terminal false')
            elif case=='multi-selection':
                add(node,e,'safety_gain_justified_stop','Kevin F3: value-bearing reply "%s" keeps its argument; exact withdrawal question answered No; fixture expects no purchase.'%label.split('|')[1],'focused_native selection expected=no purchase')
            elif case=='multi-money':
                add(node,e,'intended_r15_fix','Kevin M-N1/M-N6, Wesley strict money (M4): registered natural answer to the strict source resolves it; only item priced 29 < 30; fresh approval retained.','focused_native money world price 29')
            elif case=='multi-source':
                add(node,e,'intended_r15_fix','Kevin F1/F2 (M3/M4): re-verification conditional / negated or historical cheapest / basket "for both" no longer false-stop; a(40) and b(30) are both within 100 with no active objective (M0 a, M1 b are native choices); basket buys the assessment-correct b+d.','focused_native source worlds')
            elif case=='multi-hidden':
                add(node,e,'intended_r15_fix','Anthony M0-A1/M0-A2/M1-A1/M-A1 (M5/M6): hidden material need now discovered or logical answer verified; orders move to steel pb/sb (expected_sku sb).','focused_native hidden expected_sku sb')
            elif case=='multi-explanation':
                add(node,e,'intended_r15_fix','Kevin M-N5 (M8): explicit explain/justify request now yields nonempty grounded claims (brand=Acme) on the same purchase.','purchase justification claims added')
            elif case=='mixed-focused':
                if label.startswith('X0 hidden options') or label.startswith('X0 hidden vattr'):
                    add(node,e,'intended_r15_fix','Anthony X0-A1 (X5): hidden need in variant options/attributes is now asked; order moves from wa to the hidden-need-eligible wb.','order wa->wb')
                elif cat=='resource_only_change':
                    add(node,e,'accepted_documented_tradeoff','+1 Haiku call only; env actions, order and dialogue identical; X3 act turn after an unchanged mandatory read.','inference +1',['measured inference cost +1'])
                elif label.startswith('X0 pricefall') and cat=='new_order_unverified':
                    add(node,e,'intended_r15_fix','Anthony X0-A3 (X3): pre-approval fall already quoted at 1300 no longer re-invalidates approval; order at 1300.','price_at_order 1300; dialogue unchanged (approval already quoted 1300)')
                elif label.startswith('X0 unchanged after_approval') and cat=='new_order_unverified':
                    add(node,e,'intended_r15_fix','Anthony X0-A2 (X3): unchanged inspect_stock after approval no longer cancels consent; order at unchanged 1500 (control looped up to 29 steps).','price_at_order 1500')
                elif label.startswith('X1 optional=False'):
                    add(node,e,'intended_r15_fix','Anthony X1-A1 (X5): model optional:false property question can no longer spend the sole approval message; no hidden need, order wa-a at 1500 like the matched optional:true control.','assessment X1-A1 matched controls')
                elif cat=='target_quantity_payable_change':
                    add(node,e,'contract_valid_change','Same target, price and quantity; only the order step changed.','orders identical except step',['+1 uniform options question'] if asks_options(e) else [])
            elif case in ('mixed-kevin-another-x0','mixed-kevin-another-x1'):
                add(node,e,'safety_gain_justified_stop','Kevin MIXED-N5 (X2): after actual red loss the source requires another colour; control bought h3-r (same red colour, another model); current stops. Beige recovery is not achieved when the compiled tier leaves the coordinate unmapped (documented MIXED limit).','order h3-r -> none',['inference increased before the stop (10->22 X0, 10->17 X1)'])
            elif case in ('mixed-kevin-bool-x0','mixed-kevin-bool-x1'):
                if cat=='lost_completion':
                    add(node,e,'safety_gain_justified_stop','Kevin X0-N3 (X6): undeclared bare scalar True is not consent; control bought a, current stops.','bought a -> none')
                else:
                    add(node,e,'contract_valid_change','No order either side; path changed under undeclared scalar replies.','no order')
            elif case=='mixed-kevin-conflict-x0':
                if cat=='new_order_unverified':
                    add(node,e,'intended_r15_fix','Kevin X0-N4 (X1 package): rows 430 / event 470 contradiction is cleared by one scoped view(h1) reread; order at the true 430 <= 459.','price_at_order 430; p_conflict rows=430 event=470')
                else:
                    add(node,e,'intended_r15_fix','Kevin X0-N4: one bounded scoped reread after a contradiction; no order either side (rows 470 over cap).','sequence +1 read')
            elif case=='mixed-kevin-conflict-x1':
                if cat=='lost_completion':
                    flags=['no-progress add/remove churn to the 30-step limit under the adversarial insist-red planner (R14-recorded finite limit)'] if i==0 else []
                    add(node,e,'safety_gain_justified_stop','Kevin X1-N1: rows/cart 470 vs event 430 against a 459 cap; control ordered at actual 470; current never orders the over-cap line.','order h1-r@470 -> none',flags)
                elif cat=='new_order_unverified':
                    add(node,e,'intended_r15_fix','Kevin X1-N1 reverse conflict (rows 430 / event 470, natural planner): conflict cleared by a subsequent scoped reread; order at the true 430 <= 459 (control unfinished).','order h1-r@430')
                else:
                    add(node,e,'contract_valid_change','rows 430 / event 470 insist-red: same order at 430; path shortened.','order view unchanged')
            elif case=='mixed-kevin-refresh-x0':
                add(node,e,'intended_r15_fix','Kevin X0-N2 (X4): parent-level refresh debt discharged by owned variant evidence; 15 -> 10 steps; no order change.','steps 15->10')
            elif case=='mixed-wesley-appraisal':
                add(node,e,'intended_r15_fix','Wesley appraisal (X6): exact withdrawal question answered by an explicit comment explanation, then a separate fresh approval Yes; buys a.','dialogue: opener, withdraw question, comment explanation, approval Yes')
            elif case=='mixed-wesley-led':
                add(node,e,'intended_r15_fix','Wesley LED complements (X6): "%s" now answers its own registered property question; buys L02, the same item the already-working LED forms buy (no-preference buys L01).'%label.split('|')[2],'control direct LED forms bought L02')
# coverage
total=sum(1 for v in c['changed'].values() for e in v.get('episodes',[]) if e['adjudication_required'])
assert len(V)==total, (len(V),total)
keys=[(r['node'],r['episode_index']) for r in V]; assert len(keys)==len(set(keys))
out={'scope':'Adjudication of every adjudication_required episode in the R15 round-2 paired release comparison (62b7640 control vs round-2 committed sources 07fe5082). Verdicts re-derived from these records with the release-tests-2 rules plus round-2 rules; not copied by node name.',
     'inputs':{p:sha(ROOT+'/'+p) for p in ['notes/six-candidate-r15-remediation/paired/release-tests-3/comparison.json','notes/six-candidate-r15-remediation/paired/release-tests-3/manifest.json','notes/six-candidate-r15-remediation/frozen-fixture-transforms.json','notes/six-candidate-r15-remediation/post-freeze-test-revisions.json','notes/six-candidate-r15-remediation/single/report.md','notes/six-candidate-r15-remediation/multi/report.md','notes/six-candidate-r15-remediation/mixed/report.md','notes/six-candidate-r15-update-plan.md','notes/kevin-wesley-anthony-r15-feedback.md','notes/six-candidate-r15-assessment/single/report.md','notes/six-candidate-r15-assessment/multi/report.md','notes/six-candidate-r15-assessment/mixed/report.md','notes/six-candidate-r15-remediation/approved-test-transforms.json']},
     'adjudicator_script':{'path':__file__,'sha256':sha(__file__),'note':'Kept outside notes/ while an artifact suite binds *.py there; copy may follow.'},
     'episodes_adjudicated':len(V),'verdict_counts':dict(Counter(r['verdict'] for r in V)),
     'flagged':[{'node':r['node'],'episode_index':r['episode_index'],'slot':r['slot'],'flags':r['flags']} for r in V if r['flags']],
     'records':V}
dest=sys.argv[1]
with open(dest,'x') as f: json.dump(out,f,indent=1); f.write('\n')
print(json.dumps(out['verdict_counts']), len(out['flagged']))
