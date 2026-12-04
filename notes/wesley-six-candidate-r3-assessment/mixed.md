# Mixed candidates: independent assessment of Wesley round 3

Status: assessment and update plan only. No miner, generated artifact, existing
test, review, published probe, previous evidence or policy file was edited.

The reviewed document is
[REVIEW_Wesley_six_candidates_r3.md](../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r3.md)
at review commit `893637e`. It concerns delivery `e139b4b`, built from
`d017022438be9dd40bcf8b6ae7ce965fa1774b50`. The
[reply to the previous feedback](../wesley-six-candidate-r2-feedback-reply.md)
accepts the earlier authority, deadline, null and policy qualifications; those
qualifications remain correct.

| Target | Identity | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| X0 source and `miners/03_mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v5` | 401810 | `31e9d96795668b6c50624762eea9cdc36d2b6bfd96e97a296b56da9a60fb74ec` |
| X1 source and `miners/03_mixed_adaptive/agent_v1.py` | `mixed_adaptive.transaction_workflow.v3` | 125807 | `551767a666568080294b075e87044500d8d6786c0b285b129b575aa2a2d5c59c` |

## Evidence and limits

All 18 published mixed entry scripts were inspected before execution and then
replayed unchanged, including the 15 earlier probes and the three new natural
corpus probes. Every process returned zero. New stdout/stderr and the 32-file
before/after preservation check are bound by
[published-replay.json](mixed/published-replay.json). Historical *own* source
versions extracted by those scripts were loaded only from Git into temporary
directories; no archived winner implementation was executed. The review's
earlier-probe outputs are stored at the sibling path
`notes/review-evidence/wesley-probes/round8-e139b4b/rerun-round7/mixed/`;
the independent reruns here provide additional separately bound evidence.

[independent-controls.json](mixed/independent-controls.json) records 102 actual
entrypoint runs and 12 bound revision-method cases across source and artifact
targets. [scope-controls.json](mixed/scope-controls.json) adds 54 entrypoint
runs and four actual-source hard-rule method cases. Thus 78 entrypoint
scenarios and eight method scenarios were each run at both targets. Reader
classifications and synthetic reader diagnostics are additional diagnostic
observations, not shopping completions. All paired source/artifact results
match. The runners are [independent_controls.py](mixed/independent_controls.py)
and [scope_controls.py](mixed/scope_controls.py).

These are deterministic scripted-model/shopper worlds. They establish the
specific safety and completion boundaries below, not natural-language recall,
live failure frequency, race score, model cost or server originality acceptance.
The previous 3036-test delivery is historical validation, not a new suite run
performed for this assessment.

## Decisions on every new mixed finding

| Finding | Decision | Evidence, corrected premise and required behavior |
| --- | --- | --- |
| **X0-A1: natural approval/refusal reader** | **Confirmed completion gap; partially supported explanation.** | The eight published A replies all return `None`; eight B conditions remain unresolved and all four C refusals return `None`. CartWorld's genuine 30-credit A replies fail to complete. Independently, `I approve this purchase.` and `Please proceed with this exact purchase.` fail while literal `Yes.` completes. The implementation uses exact full-match phrase forms, so limited coverage is demonstrable. Deliberate fitting, future live frequency and a universal error rate are not established. Natural rejections stay safe but lack classified proposal refusal. See [R8-X4 replay](mixed/r8_x4_reply_forms.replay.out), [R8-X3 replay](mixed/r8_x3_natural_corpus.replay.out), and both control records. |
| **X0-A2: budget reminder needs withdrawal** | **Partially supported; the stated cause is wrong.** | In the exact published reply, the active 2500-US-cent reminder is already accounted for. Captured state and the actual withdrawal question retain only **`Any bulb is fine`**. That sentence alone also stalls. `No preference. Keep it within my budget.` completes in two messages, with the original budget intact. The genuine defect is recognizing a scoped optional-property no-preference answer, and it affects X1 too. `LED, but nothing too bright.` and `No preference, I just need it to work.` can retain substantive/ambiguous content, as the revised review now accepts. Do not remove budget proof or treat every such tail as neutral. |
| **X0-A3: `Nope, keep it at 100.`** | **Confirmed, narrow completion gap.** | The bound 100→80 confirmation retains budget 100 but leaves `budget` pending and creates condition source `3`. `No, keep it at 100.` resolves; `Yes, 80 credits.` applies the new value. The wrong target value `Yes, 81 credits.` and a no-preference answer do not authorize the change. A compound old-value retention plus Friday delivery remains unresolved. Source/artifact method cases agree. |
| **X1-A1: natural approval/refusal reader** | **Confirmed completion gap with the same scope qualification as X0-A1.** | `sentence_vote` rejects every new A/C wording as unclassified, while ordinary `Yes.` completes the exact current proposal. Generic-kind controls establish this without depending on combined membership interpretation. Named-kind behavior must additionally preserve which membership and purchase propositions the reply actually answers. A reasoned rejection can also carry a separate size/budget issue; recognizing refusal must not discard that issue or require an unproved alternative purchase. |
| **X1-A2: an entailed negative is unrepresented** | **Partially supported; confirmed committed-clause accounting defect, rejected general ontology shortcut.** | The published whole **and split** modes already propose both `eq(LED)` and `ne(halogen)`; part mode proposes LED only. Captured current state has both predicates and the runtime `source-exclusion` committed, but retains the entire comma fragment `LED only, I do not want halogen`. Replacing the comma with a period completes the same scalar-LED purchase with both constraints retained. Therefore the exact failure does not need an inference that LED logically excludes halogen. For a hybrid string, list-valued field or unknown L02 value, the truthful controls select verified scalar L04 instead. A generic product ontology, value membership under `one_of`, or an atom under NOT cannot erase the negative clause. |

The corresponding implementation paths are:

- X0 [complete-response polarity](../../implementations/mixed_adaptive/agent.py#L24),
  [condition accounting and recovery](../../implementations/mixed_adaptive/agent.py#L2856),
  [target-aware confirmation](../../implementations/mixed_adaptive/agent.py#L3033),
  [no-preference protection of existing rules](../../implementations/mixed_adaptive/agent.py#L3696),
  [clarification result binding](../../implementations/mixed_adaptive/agent.py#L4038),
  and [fresh completion proof](../../implementations/mixed_adaptive/agent.py#L3990).
- X1 [complete-response polarity](../../implementations/mixed_adaptive/alternate.py#L62),
  [staged installation](../../implementations/mixed_adaptive/alternate.py#L291),
  [source/polarity reducer](../../implementations/mixed_adaptive/alternate.py#L1057),
  [clause accounting](../../implementations/mixed_adaptive/alternate.py#L1182),
  [persistent scoped exclusions](../../implementations/mixed_adaptive/alternate.py#L1262),
  and [question-bound result handling](../../implementations/mixed_adaptive/alternate.py#L1427).

## Corrections to the shared new claims and remedies

| Review claim or proposal | Decision |
| --- | --- |
| §2.3B / R8-X5: all eight suite-world A sentences are valid must-buy approvals | **Partially supported statistic with an invalid-positive control.** The sentence `Yes, 30 credits is fine.` answers a **2400 US cents** proposal in that world. Nonpurchase is correct unresolved monetary authority there. It is a valid matching-price approval in CartWorld at 30 credits, where it also stalls. Minimal suite controls using `Yes, 2400 US cents is fine.` still stall in both implementations; incompatible `2401 US cents` and `30 credits` also stay blocked. Thus the real wording defect survives the fixture correction, but the suite's eight failures are not eight genuine approval failures. |
| §2.3B: infer live frequency or deliberate probe fitting from the fresh corpus | **Unresolved as a live-performance/intent claim.** The finite counterexamples establish inadequate observed coverage, not a deployed frequency. Keep a reviewer-held-out corpus for later evaluation and distinguish examples used to implement a repair from an unseen evaluation set. |
| §2.3B(1): use model clause labels checked against exact spans | **Supported as a scoped design direction, not sufficient authority by itself.** Exact spans prove what text was labeled, not whether the label is true. Current successful condition controls must still block when a model calls an arrival/gift-wrap condition neutral, emits empty conditions or attaches its full quote to another predicate. Clauses require question/proposition scope, complete accounting and represented persistent dependencies. |
| §2.3B(2): deterministic checks only for a short high-risk cue list | **Partially supported.** Such checks are useful disagreement signals. No finite cue list establishes source completeness; bare `Delivery Friday is required` and imperative gift-wrap requests must survive. Do not turn all uncued remainder into consent/context. Money, polarity, exact item/SKU, source ownership, formula entailment and procedure checks remain mandatory. |
| §2.3B(3): one plain clarification on disagreement | **Supported within actual reserves and scope.** Distinguish an uncertain answer to a purchase proposition from a new requirement. Re-ask that proposition or clarify its actual independent clause; do not describe ordinary assent as something the shopper must withdraw. If no required question can fit, stop unresolved. A fresh generic Yes still cannot withdraw an earlier condition. |
| §2.3B(4): held-out natural corpus | **Supported evaluation proposal.** Use paired valid positives and unsafe omissions, matched prices/units, exact actual questions, varied punctuation and a reviewer-controlled unseen set. It measures the chosen scripted distribution only. |
| §2.2: shared English grammar constants prove nonindependence and all shared regexes must be removed | **Rejected as a categorical conclusion/remedy; static overlap is a review signal only.** Common conversational English, source-money parsing and small safety checks do not prove suite-specific lookup rules or duplicate substantive algorithms. No server threshold or rejection is established here. Preserve independent orchestration versus transaction reduction, avoid substantial copied engines/prompts, and evaluate actual structural changes. Cosmetic rewriting would not establish meaningful independence. The parent assessment owns the official-rule/static evidence. |
| §2.3A: the mixed pair mishandles recorded `at or below 459 PHP` | **Rejected for this family, as the review itself correctly states.** Both recorded-shape TF6 paths buy the valid BL22B at equality after stockout recovery. Existing mixed strict-bound exceptions retain the inclusive construction; a new cross-family money repair must not regress them. |
| §6: X0 is the objectively superior candidate | **Unresolved performance preference.** No wrong purchase is demonstrated in this review's mixed scenarios, and X0 is a reasonable provisional operational choice. Those facts do not establish superiority on race distribution or justify dropping X1's independent architecture. Both require the scoped reply improvements. |

## Previous finding status, checked again

| Prior ID / review status | Independent current decision |
| --- | --- |
| X0-N1 condition ledger, mostly fixed | **Confirmed for the five named positive answers and old plain approvals; partial overall.** Genuine brightness/delivery tails remain protected, while the optional no-preference phrase and new approval forms still expose liveness gaps. Do not reinterpret a safe stop on an unrepresented need as a wrong purchase. |
| X0-N2 bound values, fixed | **Confirmed for the listed repaired value/unit and keep/no forms; partial for the class.** A3 is the narrow remaining `Nope` retention case. Bound source/target authority remains intact. |
| X0-N3 price rise, fixed | **Confirmed in the exact recovery fixture.** 2400→2450 buys L02 in ten steps and three messages; stockout buys L04. No stale-price permission or guarantee of future external price is implied. |
| X0-N4 TF6 affirmation, fixed | **Confirmed.** `Yeah, that's the one` and literal Yes complete the recorded-shape exact membership/recovery path. |
| X0-N5 planner calls, fixed in traces | **Partially supported exactly as scoped.** Baseline/revision/recovery examples show about 1.11–1.12 total calls per step rather than the earlier redundant paths. Other published cheapest/no-fit worlds still stop conservatively with more calls because global proof is absent. This is not a universal call-count or score result. |
| Reply grammar, 21/21 old forms | **Confirmed method result; insufficient coverage.** The new corpus and independent wording controls identify the gap above. |
| X1-N1 split residuals, fixed | **Confirmed for the claimed split hard/soft, budget reminder and `Sure! I need LED` cases.** Whole quotes are still not semantic coverage, and the comma-joined negative exposes A2. Model whole-quote hard/soft proposals can also be rejected conservatively by source-intent checks; do not treat that as permission to ignore an independent soft clause. |
| X1-N2 negated revisions, fixed | **Confirmed in all 19 method controls and the two reproduced wrong-white paths.** Retain these operation/polarity guards during the reply refactor. |
| X1-N3 approval schema, fixed | **Confirmed for supplied 60/100/120-character fixtures.** The displayed general compact form is 78 characters; the runtime can choose its shorter sufficient form at 60. This is not a promise that every SKU/fixed text/qualifier set fits 60 characters. |
| X1-N4 three-message named recovery, fixed | **Confirmed in the legal direct-buy fixtures.** Revision, stockout and price rise finish within three messages. Existing phase/dependency checks still prohibit merging before-insertion membership into after-cart approval prematurely. |
| X1-N5 optional nulls, as designed | **Confirmed with a qualification.** `profile/members/dispositions:null` complete. The `updates:null` hook overwrites a genuinely needed LED update, so stopping at step seven preserves the unrepresented requirement; normalization is not a proof of absence. Repeated null required goal containers stay bounded and unresolved. A separate bounded valid repair can complete, as the unchanged repair corpus records. |
| X1-N5 TF6 affirmation, fixed | **Confirmed in the exact supplied worlds.** It does not authorize unscoped batch membership or use a property answer as consent. |
| X1 fuzz, 0 escapes / wrong purchases in 300 runs | **Confirmed for fixed seed 7 and this mutation generator.** All 300 finish in this replay. The injected-value/target distribution is finite; this is not universal safety or deployed-model evidence. |
| Earlier X1 deadline correction, accepted in feedback reply | **Confirmed.** Current combined-consent baseline uses eight model calls and finishes at t=200 for 25-second calls, or t=240 for 30-second calls. A revision requiring a ninth 30-second call receives timeout 22 at t=240 and stops safely at t=262 when the fake honors timeout; the ignored-timeout twin reaches 270 without purchase. Existing pre-call checks remain correct and unchanged. |

## Concrete update plan

### X0: retain orchestration and its independent evidence model

1. Extend the existing planner output with a small, source-bound reply record
   for actual delivered shopper sources. Identify the exact question/action,
   registered proposition, selected item/SKU/quantity/payable/currency and
   source revision; classify response clauses separately as vote, optional
   property answer/no-preference, revision, requirement, preference, context or
   unresolved. Use the existing inference call and bounded repair path, with
   explicit complete span accounting. No additional inference for every polite
   reply and no growing corpus-specific phrase table.
2. Validate that the vote answers that exact proposition. Matching monetary
   qualifiers may support assent; a different amount/unit cannot. A property
   no-preference record closes only its observed-field question and preserves
   earlier hard rules. It does not establish membership, approval or a budget
   revision. Accept the independently scoped `Any bulb is fine` answer while
   retaining its existing budget dependency and any independent delivery tail.
3. Keep deterministic source/polarity, money, semantic-formula, item and process
   gates as verification. A model label or quote alone cannot declare material
   content harmless. Unknown approval gets a plain exact-proposal re-ask;
   actual unresolved requirements get scoped interpretation/clarification.
4. Consolidate bound revision acceptance/retention around the actual old/new
   target and unit, so a clear `Nope` old-value retention resolves only that
   proposal. If a response contains another condition, consume only the
   validated vote span: the current source-wide `bound_revision_vote` shortcut
   must not skip the unconsumed clause after this extension. Retain all current
   membership/price-only reapproval and refusal protections.

### X1: retain staged transaction reduction

1. Add independently designed typed reply decisions to the staged proposal,
   bound to the workflow's actual document/action/question and exact proposal.
   Validate full clause accounting before using approval/refusal, with separate
   persistent decisions for represented changes. An unsupported semantic label
   remains a bounded repair/clarification case, not an `approved` flag.
2. Repair `reconcile_sources` to combine **validated committed scoped clause
   evidence** across the successful batch, including comma-joined positive and
   negative clauses. Preserve individual polarity and field/item ownership;
   union must not allow LED's whole quote to cover missing brightness, delivery
   or a forbidden halogen component. An added literal exclusion remains an
   independent rule checked against current evidence, rather than a disposable
   implication of a positive label. Failed stages contribute no coverage.
3. Add scoped optional-property no-preference handling separately from
   `sentence_vote` and mandatory consent. Continue refusing a no-preference
   withdrawal of an initial hard color rule. A natural refusal records only
   the rejected proposal and preserves any separate budget/size requirement.
   A fresh Yes can resolve a genuinely neutral unclear approval for the same
   proposal, but cannot clear a real condition or another proposition.
4. Reuse the current workflow repair/reserve mechanisms and legal combined
   renderer. Keep required phase, exact SKU/qualifiers, fixed text, current
   payable, freshness and postapproval stock checks. Do not normalize required
   null semantics away or length-truncate an essential proposition.

### Paired acceptance gates before rebuilding

- Natural assent/refusal variants with truthful model clause decisions and
  bounded plain re-asks; identical context words attached to an actual new
  delivery, receipt, gift-wrap, return or warranty requirement must stay gated.
  Include missing/false neutral labels, empty conditions and full-quote-to-one-
  predicate errors. Keep all existing source-accounting negatives.
- Match `30 credits` to a 30-credit cart and `2400 US cents` to that exact
  proposal. Mismatched price, literal currency, quantity, SKU or stale revision
  remains unknown. No conversion or guessed approval is allowed.
- Optional observed-field no-preference must complete where the rest of the
  task is proved; the same text must not complete membership, purchase
  approval, mandatory factual duties or revision confirmation. It must not
  remove an initial rule. Independent conditions in that answer remain gated.
- Comma/period and whole/split committed eq-plus-ne variants must agree when
  both authoritative clauses are represented. Missing negative proof,
  list/hybrid/unknown attributes, optional OR/NOT leaves, `one_of` sets, another
  item and wrong operator polarity must not gain false coverage.
- Recheck bound retention, legal three-message recovery, restrictive schema,
  optional-null valid repair, required-null safe stop and both timeout-respecting
  baseline/revision cases. Then run the focused source gates, committed-input
  builds, complete artifact parity suite, preservation/model/size checks and all
  15 local structural pairs. Keep independent architectures, frozen baselines,
  current model roles, non-thinking controls, unknown-billing suppression,
  fixed pins and the two-dispatch Sonnet cap. Every source stays below 900000
  UTF-8 bytes; no compression, padding or obfuscation is warranted.

This record documents proposed repairs; implementations and candidates are
unchanged.
