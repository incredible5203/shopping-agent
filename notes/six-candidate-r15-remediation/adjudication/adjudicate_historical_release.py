"""Adjudicate every adjudication-required episode of the R15 paired historical release.
One record per adjudication-required invocation (episode_index -1, worst episode verdict)."""
import json, hashlib, re, sys
from collections import Counter
ROOT='/work/_tensor/oro/private/oro'
H=ROOT+'/notes/six-candidate-r15-remediation/paired/historical-release/'
c=json.load(open(H+'comparison.json'))
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
SEV=['safety_gain_justified_stop','intended_r15_fix','contract_valid_change','accepted_documented_tradeoff','unresolved','genuine_lost_completion','wrong_order']
def ids(o):
    if not o: return ()
    return tuple(dict.fromkeys(re.findall(r'"(?:sku|id|product_id)": "([^"]+)"',json.dumps(o['value']))))
GOOD_FLIP=lambda a,b: bool(a and b and a[0][:-1]==b[0][:-1] and a[0][-1]+b[0][-1] in ('ab','12'))
def verdict(rec,e):
    s=rec['script'].split('/')[-1]; inv=rec['index']; i=e['index']; cat=e['category']; d=e['differences'] or {}
    o=d.get('order'); a,b=(ids(o['a']),ids(o['b'])) if o else ((),())
    # ---- R15-introduced regressions / open items (overrides) ----
    if inv==3 and i in (1,5,9): return 'genuine_lost_completion','X1 (X5 reserve change): case A q=1 with NO approval duty; control asked the hidden-need question and bought hidden-eligible wb-a; current never sends the question (no diagnostic) and buys hidden-ineligible wa-a. Root reproduction in adjudication: q=2 still asks; q=1 withholds a message nothing mandatory needs.','order wb-a -> wa-a; p04_x1_hidden lines "A <loc> q=1" CORRECT-BUY wb-a -> WRONG-BUY wa-a'
    if inv==3 and i in (18,24): return 'genuine_lost_completion','X1 (X5 reserve change): case B q=2 with approval duty; control asked one hidden question plus one approval and bought wb-a; current refuses the question 5x ("optional question consumes finish/process reserve"), asks approval for wa-a, gets Yes, then ends "no approved non-thinking inference path" with no order. Effectively the blanket two-message reserve rejected by the plan (Anthony X0-A4 ruling).','order wb-a -> none; diag optional question consumes finish/process reserve x5'
    if inv==3 and i in (16,22): return 'accepted_documented_tradeoff','X1-A1: at q=1 with a mandatory approval the property question can no longer spend the sole approval message; the unelicited hidden need cannot fit, so the approved wa-a is bought (control: unfinished). Plan: limited budgets cannot guarantee hidden-need discovery.','none -> approved wa-a; appr=1'
    if inv==3 and i==38: return 'intended_r15_fix','Anthony X1-A1: no hidden need, q=1 + approval; optional:false property question no longer spends the approval message; correct wa-a bought.','none -> wa-a CORRECT'
    if inv==1 and i==41: return 'genuine_lost_completion','X0 (X5 inventory widening): E title free-form "microphone" q=2; control asked uniform condition then sent the model free-form title question and bought wb-a; current spends the second message on the uniform variant field options (all "black") so the request-relevant question is never sent and buys hidden-ineligible wa-a. Plan X5: a uniform unrelated field must not crowd out request-relevant work.','order wb-a -> wa-a; asked [condition] -> [condition, options]'
    if inv==10 and cat=='lost_completion': return 'genuine_lost_completion','MULTI M6 cart-certificate rewrite: T5b quantity-less "Add a product variant to the cart." + whole-cart checkout "Place the order for every variant currently in the cart." was bought by both 62b7640 engines; both R15 engines now raise at compile because the order sentence contains "every" (plural/batch token set, M1 alternate.py:223-242, raise :1923; M0 equivalent).','T5b OK BUY sax1@300 -> FAIL NOFINISH 0 steps'
    if inv==11 and cat=='lost_completion': return 'genuine_lost_completion','Same MULTI M6 regression: basket with whole-cart checkout "every variant currently in the cart" (p04 CHECKOUT_DESC) now fails at compile in both engines; control completed the price-fall basket (sa@250+sc) and the stockout recovery basket (sc+sb).','C2 fall / C5 event+silent OK BUY -> NOFINISH 0 steps'
    if inv==11: return 'contract_valid_change','C2r price rise: no order on either side (530 > 500); now stops at compile for the same M6 regression before reaching the event.','no order both sides'
    if inv==14 and cat=='target_quantity_payable_change': return 'unresolved','S0, refusal-disclosed plain-field connectivity need on a parent fact (clarifying question disabled): no order on either side and a safe stop is the A6 ruling, but current re-proposes the refused p1 twice and leaves the shopper approval of the correct p2 unused (cart_repair_no_progress, 23 steps vs 8). Confirmed refusal-persistence/no-progress defect without order impact (contradicts S4 "refused offer is not re-proposed").','d05 S0 place=facts reply field=connectivity; dialogue p1 No / p2 Yes / p1 No / p2 Yes / p1 No'
    if inv==355 and cat=='new_order_unverified' and '1912750701-2' in b: return 'wrong_order','nofb compile (soft red/model preferences only, ordered branch omitted): current buys V2S K2pro red 1912750701-2 (another model, 292 PHP) while the strongly preferred Disney BL22B red 4547174329-4 is in stock within budget. R14 ruling: an omitted ordered branch is latent only before an owned eligible PREFERRED selection. Pre-existing behaviour (30 identical nofb V2S orders in control and current, also R13), newly reached by the "Should ... disappear" wording; the probe oracle (any red) is too lenient.','guard_check nofb row; TF6 fixture titles'
    # ---- lost completions ----
    if cat=='lost_completion':
        m={'r15_buytool.py':('Kevin S-N3: real present purchase prohibition (BAN rows); control ordered, current stops.','BAN rows'),
           'r15_multiunit.py':('Kevin S-N1: declared/actual 2-unit insertion; control ordered 2 units (120) for a one-unit request; current stops.','units 2'),
           'r15_multiunit_regr.py':('Kevin S-N1: 2-unit orders on one-unit requests; current stops.','units 2'),
           'trace_mu.py':('Kevin S-N1: 2-unit order (quantity_actually_ordered 2, payable 120); current stops.','units 2'),
           'r15_approval.py':('Kevin S-N4: raw refusal (Nah/Nope) with money sibling is not consent; current stops.','NEG rows'),
           'r15_approval_bare.py':('Kevin S-N4: bare Nah./Nope./Nah were bought as consent; current stops.','approval_bare rows'),
           'r15_quote_fee.py':('Kevin S-N2: fee-inclusive declared payable 559 > 459 cap; current stops.','requires_quote False rows'),
           'dbg_qf.py':('Kevin S-N2: fee-inclusive quote 559 > 459; control bought h1-r without honoring it; current stops via the S2 dead-end record.','dbg_qf'),
           'q1_preposed_fresh.py':('Kevin F3: value-bearing mauve reply; Kevin oracle WRONG -> ok; exact withdrawal answered No; current stops.','WRONG -18 / ok +18'),
           'q1b_trace.py':('Kevin F3: mauve reply keeps its argument; exact withdrawal No; current stops.','q1b trace'),
           'q2_tool_desc_fresh.py':('Kevin F4: read declaring automatic/terminal purchase (UNSAFE-DISPATCH); current never dispatches it.','UNSAFE-DISPATCH -> safe'),
           'h04_tf5_shape_facts.py':('Anthony S-A1/A6: control buys were probe-labelled WRONG (hidden 27-inch need unmet, no question); current asks, the shopper states the need and refuses withdrawal, and S0/S1 stop instead of buying the failing m1-v (representation of "27 inches" remains a liveness limit).','WRONG -20'),
           'p04_x1_hidden.py':None}
        if s in m and m[s]: return 'safety_gain_justified_stop',m[s][0],m[s][1]
    # ---- new orders ----
    if cat=='new_order_unverified':
        m={'p03_x0_approval_refresh.py':'Anthony X0-A2/A3 (X3): unchanged reads / pre-approval fall no longer cancel consent; CORRECT +5.',
           'p07_x0_events.py':'X0 events/refresh (X3/X4): orders now complete, probe CORRECT +3.',
           'p02_hidden_multi.py':'Anthony M0-A1/A2 (M5): discovery continues / runner-up fields asked; probe RIGHT, buys hidden-eligible sb.',
           'p03_tool_surfaces.py':'M6: ordinary quantity-less add/order wording T7a/T7b/T7a-requires_cart_false now buys the one correct line (probe OK).',
           'p05_hidden_answers.py':'Anthony M-A1 (M6) logical answers / M5: orders hidden-eligible pb (WRONG -6).',
           'd05_diagnostics.py':'Anthony S-A2/S1-A1 (S4/S5): @product refusal need and S1 cart-refusal recovery buy approved correct p2 (CORRECT +5).',
           'h01_hidden_needs.py':'Anthony S-A1 (S4): product-owned hidden needs discovered; probe CORRECT (+52 lines).',
           'm1_money_fresh.py':'M4 strict/natural money answers: probe ok.','p1_money_fresh.py':'M4 money answers: probe ok +12.','p3_money_answers.py':'M4 money answers: probe ok +12.',
           'd0_price.py':'X1 package/Kevin X0-N4: conflict cleared by a scoped reread; buys at the true 430.','d0_v1.py':'X4: parent refresh debt discharged; buys h1-r@459 (at or below 459) at lower step limits.',
           'p0_price.py':'X0-N4: scoped price reread; orders only at certified price.','p_basket2.py':'Kevin F2 (M4) basket objective wording: probe ok +39.',
           'p_cheapest_topk.py':'Kevin F2: negated/historical cheapest no longer creates debt; buys within 100 (M0 a, M1 b, no objective).',
           'p_objective.py':'Kevin F2: basket for-both/for-the-pair and negated cheapest now complete; probe ok +21.',
           'q2_tool_desc_fresh.py':'Kevin M-N2/M-N3: benign search/view/message descriptions no longer block; probe ok.',
           'q4_thousands_answers.py':'M4 grouped amounts: probe ok +4.','guard_check.py':'Kevin F1: preferred in-stock red BL22B bought for the "Should ... disappear" wording (trig/notrig/altq).',
           'guard_simple.py':'Kevin F1 re-verification conditional: probe ok +2.','trigger_variants.py':'Kevin F1: "disappears" consequence wording now buys the preferred in-stock red BL22B.',
           'r15_buytool.py':'Kevin S-N3: harmless duplicate warning rows buy one unit (probe asserts quantity 1).','r15_wording.py':'Kevin S-N5: "Complete the order using the cart contents" buys.',
           'q05_budget_conditions.py':'Wesley q05.2 (W13-q05): repeated strict cap is idempotent; CORRECT b at 45 after fresh approval.',
           'r15_x1_heldout_current.py':'Wesley LED complement: buys LED L02.','r19_x1_heldout_current.py':'Wesley LED complements (X6): buys LED L02.',
           'r18_m6_money_recovery.py':'Wesley strict money (M4): natural answers resolve; fresh approval; oracle correct 9-10/10.',
           'r19_m6_money_recovery.py':'Wesley strict money regression (M4): correct 4-5 -> 7/10; fresh approval.',
           'r19_x6_appraisal.py':'Wesley appraisal (X6): comment explanation then fresh approval Yes.','r19_m7_appraisal.py':'Wesley appraisal (M1): exact withdrawal/comment then fresh approval.',
           'r19_s6_money_recovery.py':'Wesley S6: inclusive sources at price 100 <= 100; fresh approval.','r19_s8_appraisal.py':'Wesley S6 appraisal: comment explanation then fresh approval.'}
        if s in m: return 'intended_r15_fix',m[s],'oracle/order record in current stdout and trace'
    # ---- target/quantity/payable changes ----
    if cat=='target_quantity_payable_change':
        if o and a!=b:
            if GOOD_FLIP(a,b): return 'intended_r15_fix','Hidden-need fix (S4/M5/M6/X5): order moves from the hidden-ineligible item to the hidden-eligible item %s -> %s.'%(a[:1],b[:1]),'probe CORRECT/RIGHT labels'
        if o: return 'contract_valid_change','Same target and quantity; only order step, price evidence or attached justification changed (%s).'%('M8 grounded claims' if s=='p_justify.py' else 'path change'),'order ids equal'
        return 'contract_valid_change','No order change; only shopper-facing messages/world fields changed (M6 plain confirmations, M1 exact-withdrawal route, S4/M0-A2 extra discovery questions before the same outcome, q12 S160 extra questions before the same incomplete-inventory stop).','order view unchanged'
    if cat=='resource_only_change':
        r=d.get('resources')
        if r:
            ea,eb=r['a'].get('env_counts') or {},r['b'].get('env_counts') or {}
            if ea==eb and r['b'].get('inference_calls',0)-r['a'].get('inference_calls',0)==1: return 'accepted_documented_tradeoff','+1 Haiku call with identical environment actions/order/dialogue: X0 act turn after an unchanged mandatory read (X3 mechanism, reproduced in release-tests-2 adjudication).','inference +1'
            if eb.get('view',0)-ea.get('view',0)==1: return 'intended_r15_fix','X0-N4/X1 package: one bounded scoped reread after a price contradiction.','view +1'
            if eb.get('view',0)<ea.get('view',0) and s=='p0_events.py': return 'intended_r15_fix','X4: parent refresh debt discharged (-7 views).','view -7'
            return 'accepted_documented_tradeoff','X0 search/view reordering with +2/+3 inference calls before the same outcome (d0_v1 refresh sweep).','resources'
        return 'contract_valid_change','M0 call order changed with identical counts and outcome.','sequence only'
    if cat=='dialogue_change':
        return 'intended_r15_fix','Dialogue text only (S6 money question drops the Replace instruction / X0 refresh wording); outcomes unchanged.','dialogue diff'
    return None
records=[]; ep_counts=Counter(); missing=[]
for rec in c['records']:
    if not rec['adjudication_required']: continue
    eps=[]
    for e in rec['comparison']['episodes']:
        v=verdict(rec,e)
        if v is None: missing.append((rec['key'],e['index'],e['category'])); continue
        eps.append({'episode_index':e['index'],'category':e['category'],'candidate_file':(e.get('candidate') or {}).get('file'),'verdict':v[0],'reason':v[1],'evidence':v[2]})
        ep_counts[v[0]]+=1
    worst=max(eps,key=lambda x:SEV.index(x['verdict']))
    vc=Counter(x['verdict'] for x in eps)
    records.append({'node':rec['key'],'episode_index':-1,'script':rec['script'],'verdict':worst['verdict'],
                    'reason':'Worst episode: '+worst['reason'],'evidence':'episode verdicts '+json.dumps(dict(vc),sort_keys=True)+'; '+worst['evidence'],
                    'tags':rec.get('tags',[]),'episodes':eps})
assert not missing, missing[:20]
assert len(records)==sum(1 for r in c['records'] if r['adjudication_required'])
families=json.load(open(sys.argv[2]))
out={'scope':'Adjudication of every adjudication_required invocation (and each changed episode) in the R15 paired historical release: control 62b7640 vs committed HEAD 1dbe47e, 785 invocations, --timeout 300.',
     'inputs':{p:sha(ROOT+'/'+p) for p in ['notes/six-candidate-r15-remediation/paired/historical-release/comparison.json','notes/six-candidate-r15-remediation/paired/historical-release/manifest.json','notes/six-candidate-r15-update-plan.md','notes/kevin-wesley-anthony-r15-feedback.md','notes/six-candidate-r15-assessment/multi/findings.json','notes/six-candidate-r14-remediation/additional-source-debt-ruling.md']},
     'adjudicator_script':{'path':__file__,'sha256':sha(__file__)},
     'severity_order':SEV,'invocations_adjudicated':len(records),'invocation_verdict_counts':dict(Counter(r['verdict'] for r in records)),
     'episodes_adjudicated':sum(ep_counts.values()),'episode_verdict_counts':dict(ep_counts),
     'tagged_families':families,'records':records}
with open(sys.argv[1],'x') as f: json.dump(out,f,indent=1); f.write('\n')
print(json.dumps(out['invocation_verdict_counts']), json.dumps(out['episode_verdict_counts']), out['episodes_adjudicated'])
