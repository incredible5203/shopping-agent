# Mixed six-candidate assessment and update plan

Assessment only. No miner, generated artifact, registry, manifest, original
review or historical evidence is changed. The reviewed checkpoint is
`3aeecaca518479ce0840c89cd4baa1ea60f17933`. Wesley's original is
[REVIEW_Wesley_six_candidates.md](../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates.md).

| Target | Identity | UTF-8 bytes | SHA-256, source and artifact agree |
| --- | --- | ---: | --- |
| X0: `agent.py` | `mixed_adaptive.orchestrator.v3` | 382,512 | `50f2ad94ddd2eed1e63e753ccfa6a23baaf3288cfc1ab8df242da40b63c85da6` |
| X1: `agent_v1.py` / `alternate.py` | `mixed_adaptive.transaction_workflow.v1` | 83,876 | `a6df2bf8c5125a01e7ac19679989836230e3bce989e2eb28961f1fa3c0d255c6` |

X0 remains the stronger **offline development candidate**. X1 has a confirmed
wrong-purchase path and unhandled malformed-response paths, so the existing
parity fixtures do not establish readiness. This is not a measured live ranking
or authorization to submit X0. Both require the scoped repairs below before a
new readiness decision.

## Evidence and limits

The new [probe_mixed_six.py](probe_mixed_six.py) and
[probe_mixed_six.json](probe_mixed_six.json) record **79 independently constructed
named cases** against the current source bytes. They include actual
`agent_main` calls with recording scripted proxies, direct contract controls,
and a simulated clock. They are not Wesley's unavailable scripts, random fuzz
runs, real model responses, practice results or latency/cost measurements.

The review commit supplies three review documents, not the original `review6`
scripts. No `review6`/`six-independence` originals were located in the available
task scratch search. Consequently the reported 45/600 and 0/600 rates, 9/12
negation count, 12/19 reply count, detailed suite-160 traces, 333-source maxima
and model-calls-per-step rates are **unresolved as independent reproductions**.
The named failures below can be established without claiming those rates.

The existing five mixed suites are also rerun separately. Passing existing
contracts does not rebut an independently demonstrated missing case. The root
assessment owns the shared upstream observation/adapter and archive/structure
audits and has independently reproduced the existing 2,177-test baseline.

Source line links below refer to the current implementation files, whose bytes
match the reviewed generated targets exactly.

## X0: every row in the previous-findings status table

| Review ID | Decision | Evidence and scoped consequence |
| --- | --- | --- |
| F1: clause ledger/coverage/runtime targets fixed | **Confirmed within the tested boundary** | [compile_semantics:2520](../../implementations/mixed_adaptive/agent.py#L2520), `test_mixed_v2_remediation.py` unique-quote, omitted-tail/operator and request-vs-inventory tests. Unique exact quote offset repair does not justify accepting ambiguous/missing clauses or empty decision targets. No additional ledger weakening is planned. |
| F2: remaining ordinary reply forms | **Confirmed** | [_reply_polarity:24](../../implementations/mixed_adaptive/agent.py#L24). The new matrix accepts the four X0/X1 comparison controls and the hurry idiom, but returns unknown for `Yes, that works for me.`, `Yep, buy it.` and `Yes, please proceed with the purchase.`. Conditional `Yes, but not red.` stays unknown correctly. Extend bounded whole-response forms, not substring Yes matching. |
| F3: direct spending forms, reserve and confirmation replies | **Partially supported** | [ordinary_rule:2736](../../implementations/mixed_adaptive/agent.py#L2736), [observe_revision_answer:2846](../../implementations/mixed_adaptive/agent.py#L2846). `I can't go over 80 credits.` and `Make it 80 credits max.` remain pending while the supported complete spending form updates directly. With one message left and one mandatory approval outstanding, confirmation is correctly refused: this is not permission to spend two messages from one. A color-specific old-red→blue question followed by `Yes, blue.` stays pending; `Keep it at 100.` also fails to close the budget attempt, while `No, keep it at 100.` closes it. Add target/value-aware interpretation and complete direct same-unit forms; preserve the real reserve. |
| F4: unknown errors and wasted reapproval | **Partially supported** | [normalize_result:2314](../../implementations/mixed_adaptive/agent.py#L2314), [unknown gate:4389](../../implementations/mixed_adaptive/agent.py#L4389). Definite literal and declared no-order recovery already work. The independent receipt-unknown entrypoint never orders twice, but dispatches one further purchase-approval message while the outstanding order is unknown. That scheduling waste is confirmed. Arbitrary business errors must not be reclassified as no effect to avoid it. |
| F5: TF6 and residual singular/no-argument forms | **Partially supported; exact entrypoint claim unresolved** | [single_unit_operation:4314](../../implementations/mixed_adaptive/agent.py#L4314), [terminal_lines:4329](../../implementations/mixed_adaptive/agent.py#L4329), existing quantity-less cart/quote and separate-finish tests. Numeral `1` is absent from the documented singular-operation recognizer, a narrow adapter gap for an actual one-unit contract. TF6 `place_test_order` has `required:[]`: its identity parameters are optional, so omission is schema-valid. Current `terminal_lines` supports clean cart scope when the role has no `id_path`, but a role binding an optional `id_path` plus empty arguments returns no lines. Test that specific valid cart-order adapter path and a required-identity negative. The absent Wesley entrypoint fixture prevents concluding every `{}` order path is broken or proving its exact recorded outcome. |
| F6, F7, F8: capability diagnostics, stock types, actual roles fixed | **Confirmed within existing controls** | Existing cartless selection/cart-phase, stock-string/quantity, descriptive shopper-message and raw-fact comparison controls remain valid. They are not a proof of arbitrary natural-language descriptions or unseen contracts. Keep actual recipient/effect/quantity authority gates. |
| F9: compact question is ID-only; long standalone question | **Partially supported** | [question builder:1587](../../implementations/mixed_adaptive/agent.py#L1587). A real shorter combined fallback exists; its omission of the observed title is code-supported and can reduce usability. A roughly 400-character question is not itself invalid under an unrestricted message schema. Exact TF6 byte length and its outcome are not independently replayed. Add a bounded distinctive title/qualifier rendering where the real schema permits it, without deleting component meaning or mandatory fixed wording. |
| F10: independent hedge scope fixed, comma join pending | **Confirmed within scope; no blanket comma split** | [requirement interpretation:3525](../../implementations/mixed_adaptive/agent.py#L3525), independent-LED/conditional controls. Genuine condition scope can cross punctuation. Splitting every comma or deleting its remaining clause would introduce a new authority error. |
| Lows: duplicate reads, Sonnet pin, payload size/rates | **Partially supported** | [read guard:4384](../../implementations/mixed_adaptive/agent.py#L4384) bounds unchanged reads and retains refreshed contexts. The two-attempt Sonnet pin is deliberate policy. Prompt/request sizes and planner ratios depend on fixture; the unavailable review traces do not establish their reported rates. Prompt/cost tuning remains a separate measured refinement, not a reason to weaken requirements. |

**New X0 regression: confirmed.** `No, don't change it.` to the exact runtime
revision question leaves the old value intact **and** leaves the revision
latched. `No, keep it at 100.` and plain No are useful denial controls. The
current parser has no matching rejection form, so the fresh response cannot
clear its target. Read-only inspection of the preserved old parser shows its
broader `no...` denial branch; the archived agent was not executed. Repair with
a bounded explicit denial of that change proposition, keeping other clauses
and counter-questions unresolved.

## X1-1: stale pending and ordinary responses

**Partially supported; concrete latch confirmed.**

[sentence_vote:62](../../implementations/mixed_adaptive/alternate.py#L62)
returns unknown for `Yes, go ahead.`, `sure, go ahead`, `Absolutely.` and
`Yes! Go ahead.`. X0 accepts all four. [observe:1024](../../implementations/mixed_adaptive/alternate.py#L1024)
creates pending records for unclassified approval/revision answers, and a
keyword-based possible-revision record can replace that kind.
[safety:830](../../implementations/mixed_adaptive/alternate.py#L830) and
[decline:841](../../implementations/mixed_adaptive/alternate.py#L841) block while
any record remains.

The independent real-controller case first receives `I am uncertain.`, then a
fresh `Yes.` to the same unchanged exact purchase question. X0 buys in nine
steps; X1 stops after eight steps without buying. The later approval updates
`approved` but does not close the old approval-only pending record.

The absolute word **forever** is too broad: successful sourced transactions and
bound revision confirmations can remove entries at
[reduce:923](../../implementations/mixed_adaptive/alternate.py#L923). That does
not supply the missing safe approval supersession or an explicit no-change
protocol. An arbitrary no-op transaction must not be used to erase unrelated
conditions from a source containing multiple clauses.

Plan a pending ledger keyed by source, clause, target and unresolved meaning.
A fresh unconditional answer can supersede an earlier ambiguous **approval
attempt** only for the same exact current basket/cost/duty, and only if the
older reply carries no still-unresolved condition, revision or counter-question.
A sourced no-change disposition must identify the target and preserve the
original effective requirement; it must not default an unknown preference to
no preference or delete a material source ledger.

## X1-2: negated replacement and wrong purchase

**Confirmed, including actual entrypoints. Highest priority.**

[reduce:866](../../implementations/mixed_adaptive/alternate.py#L866) rejects a
small set of negation/conditional expressions, but not bare `not`, `no`, or
`instead of`. [replacement:895](../../implementations/mixed_adaptive/alternate.py#L895)
then needs only the new value to appear in the quoted text.

The new controls retain the original hard red requirement in the real request,
open a red `a` and blue `b`, and deliver the actual shopper reply **`Keep red,
not blue.`** to a color question. The scripted compiler deliberately proposes
the erroneous blue replacement; it does not fabricate stock or change the
request. The runtime accepts that update and purchases blue `b`:

- Without an approval duty: seven actual environment calls, one property
  question, no revision confirmation.
- With approval required: nine calls. The only later proposition is
  `May I buy 1 x b (item 1) for 40 credits?`, which omits color and never states
  that red would be replaced by blue.

Direct controls also install blue for `I said red, not blue.` and `Blue? No,
red.`; `Do not change to blue.` is rejected and retains red. This differs from
the earlier disputed X0 case: there is **no fresh explicit red→blue change
question and affirmative answer** that could authorize the replacement. A
purchase Yes naming an opaque ID does not authorize an undisclosed rewrite of
a hard color constraint.

Do **not** implement Wesley's suggested blanket rule literally. The independent
counterexample `Not blue.` correctly adds a new hard `color ne blue` condition.
Negation can express a legitimate new negative requirement, a retained old
value, a prohibition on change, or a conditional proposition. First bind item,
field, operation, old/new values and the polarity of each span; apply a clear
negative condition directly, reject a contradicted replacement, and confirm
only unresolved changes. The confirmation must explicitly name field, old
value, new value, unit/strength/operator as relevant, and keep unaffected scope.
Flexible approval text should expose the relevant observed title/qualifiers
and any actually authorized changed requirement, subject to real fixed wording.

## X1-3: malformed shapes and post-delivery exceptions

**Confirmed; the review's random-fuzz frequency remains unresolved.**

Ten new named malformed-proposal entrypoints each escape `AttributeError`: missing
or string `next`, string `question`, and string entries in `interfaces`,
`updates`, `profile`, `items`, `relations` and `clauses`, plus null `objective`.
Their ordinary baseline control completes. These are valid JSON with invalid
protocol types, not hostile Python execution.

Relevant source: [install:239](../../implementations/mixed_adaptive/alternate.py#L239),
[validate_goals:265](../../implementations/mixed_adaptive/alternate.py#L265),
[revision targets:853](../../implementations/mixed_adaptive/alternate.py#L853),
[safety:770](../../implementations/mixed_adaptive/alternate.py#L770),
[round catch:1108](../../implementations/mixed_adaptive/alternate.py#L1108).
The catch omits `AttributeError`. In addition,
[observe:1129](../../implementations/mixed_adaptive/alternate.py#L1129) is outside
that try. A real affirmative answer to a generated withdrawal of a grouped atom
raises `ContractError` during `observe`'s call to `reduce`: the planned change
can invalidate the existing expression, but the proposition was not dry-run
validated before asking. The helper confirms the goal transaction itself stays
uncommitted; the delivered question has nevertheless spent a step/message.

Plan typed validation at every collection/record boundary, bounded repair
feedback, and atomic staged install/reduction. Dry-run a confirmation's exact
proposed change before sending it. A delivered environment action must be
recorded once, even if later interpretation fails. Normalize and retain known
or unknown business effect before fragile optional parsing; an interpretation
exception after purchase must never turn into a fresh dispatch, a presumed
refusal or a lost delivered-action record. Catch-and-continue alone is unsafe.

## X1-4: inference routing

**Partially supported. Provider-failure starvation is confirmed; globally
unreachable Luna is rejected.**

[options:143](../../implementations/mixed_adaptive/alternate.py#L143) returns a
list, but [run_episode:1099](../../implementations/mixed_adaptive/alternate.py#L1099)
always uses index zero. With Haiku 400/429 responses, the new entrypoints use
Sonnet twice and then keep using Haiku, stopping after two environment steps.
With Haiku 503 they make six Haiku attempts and stop at zero steps. None tries
Luna. Unknown billing after 503 correctly suppresses Sonnet; this policy must
remain intact.

However [receive:169](../../implementations/mixed_adaptive/alternate.py#L169)
disables Haiku for a served-model mismatch (and also for returned reasoning).
The independent mismatch control then **uses Luna and buys correctly** after
the specialist budget is exhausted. An explicit Luna pin is another permitted
path. Thus the literal claim that Luna is unreachable is false.

Plan a bounded per-round attempted-model set and policy-eligible next-model
selection. Preserve provider/model/pin validation, model-specific nonthinking
controls, actual attempt accounting, unknown-cost suppression, two Sonnet
attempts and no silent fallback from a pin. Distinguish model-specific failure
from globally invalid credentials/configuration; do not loop through every model
when actual evidence says no request can succeed. Inference fallback does not
permit changing an uncertain environment action.

## X1-5: named-kind membership and reserves

**Partially supported. Presentation and reserve gaps confirmed; a mandatory
question for every named kind is too broad.**

[scoped_message:740](../../implementations/mixed_adaptive/alternate.py#L740)
renders an opaque ID/SKU and kind, without observed title/attributes.
[eligible:510](../../implementations/mixed_adaptive/alternate.py#L510) requires
current membership evidence for named kinds. But
[install:257](../../implementations/mixed_adaptive/alternate.py#L257) supports an
actual delivered shopper certificate. The independent actual nested-shopper
contract helper establishes named-kind membership with **zero questions**.
That is a counterexample to the universal question claim; it is not permission
to infer membership from a word in a title or a seller assertion.

The independent named-kind entrypoint buys normally in nine steps/two messages.
In both postapproval stockout and price-increase cases, it spends the third
message proving the replacement's membership and cannot obtain its new required
approval. [reserve:686](../../implementations/mixed_adaptive/alternate.py#L686)
counts message duties, but not unresolved membership questions. The generic-kind
recovery controls already succeed, so the named path is a real coverage gap.

Add a readable compact title/component/qualifier question and account for
unresolved membership, revision, approval and reapproval separately. Use an
actual certificate or a precise multi-candidate membership proposition where
permitted; store each candidate's scoped answer independently. A combined
membership/purchase question is valid only when both propositions are fully
stated and the actual procedure/cart/quote contract allows it. Some cart-only
quote worlds require membership before cart insertion and approval after a real
cart quote. Simply combining postcart approval in those worlds would conflict
with the insertion gate. Do not claim every two-candidate recovery can fit three
messages without a legal evidence-acquisition path, and do not remove membership
or cart proof to manufacture that result.

## X1-6: every medium item

| Subfinding | Decision | Evidence and planned boundary |
| --- | --- | --- |
| Fenced/prose-prefixed JSON | **Confirmed compatibility gap** | [receive:187](../../implementations/mixed_adaptive/alternate.py#L187) uses plain `json.loads`; the two independent entrypoints stop at zero steps. Accept one bounded fenced JSON object or one unambiguous supported prefix if needed; reject multiple conflicting objects, executable text and incomplete responses. This is resilience under deviations from requested JSON mode, not a reason to accept malformed semantic shapes. |
| Comma-joined hard/negative clause | **Confirmed narrow overblocking** | [reduce:866](../../implementations/mixed_adaptive/alternate.py#L866). `LED only.` installs; `LED only, I do not want halogen.` is rejected as one negated scope. Parse both obligations with their real connective/polarity; do not delete the negative clause or split a real `if/unless` condition. |
| Unknown order causes reapproval | **Confirmed scheduling waste; unknown effect policy is correct** | The independent unknown-effect entrypoint never purchases twice but spends another approval message. [safety:777](../../implementations/mixed_adaptive/alternate.py#L777) guards purchase/decline only; ask remains available. Pause purchase consent and other nonuseful recovery spending until an actual exact-action outcome is reconciled. Preserve useful allowed observations and no-effect/accepted distinctions. |
| No-budget tasks cannot buy with store currency | **Partially supported** | [payable:516](../../implementations/mixed_adaptive/alternate.py#L516) compares every offer to `goals.currency`, default empty. The no-budget/missing-request-currency control stays unknown. But the same no-budget basket with an actually known explicit `credits` currency is feasible: budget absence itself is not a universal prohibition. Derive a common literal currency from authoritative comparable store/contract facts where the shopper supplied no unit, and preserve ambiguity; do not assume currency or money conversions. |
| Opening is never read | **Confirmed capability omission** | [constructor:202](../../implementations/mixed_adaptive/alternate.py#L202), [snapshot:1070](../../implementations/mixed_adaptive/alternate.py#L1070). An actually supplied policy opening is absent from sources/context. Preserve it as environment evidence, with original provenance. Shopper authority needs actual supplied contract paths; generic opening instructions are not shopper instructions. |
| Attribute units | **Partially supported** | [field:421](../../implementations/mixed_adaptive/alternate.py#L421) reads `row.units`, but acquisition never populates it. Numeric ordered comparisons with units cannot be proved. The independent `40 W == 40 W` literal equality control succeeds, so not every unit-bearing value is unknown. Add actual field-unit/amount bindings and declared conversions only, retaining incomparable units. |
| Lists/`contains` | **Partially supported** | [validate_goals:273](../../implementations/mixed_adaptive/alternate.py#L273) rejects unary condition `contains`. Ordered/equality list meanings are not represented. But [relation:430](../../implementations/mixed_adaptive/alternate.py#L430) already supports list `contains` for a relation; the direct control returns true. Extend actual set/quantifier semantics explicitly, not generic list-to-string matching. |
| `$24.00` and `2,400` | **Confirmed parser limitation; semantic remedy must be grounded** | [decimal_value:38](../../implementations/mixed_adaptive/alternate.py#L38) returns unknown for both. Prefix/currency identity and comma decimal-vs-grouping conventions must come from actual evidence; universal stripping or fixed unit lookups would be wrong. Actual numeric or nested numeric amount paths remain supported controls. |
| Contract price unit absent | **Confirmed capability omission** | Acquisition expects actual response currency; there is no declared contract-unit binding. Add positive actual declaration/source/path support when offers omit a repeated unit. A shopper's desired budget unit is not a missing-record default. |

## X1-7: every low item

| Subfinding | Decision | Evidence and plan |
| --- | --- | --- |
| Confirmation fails under maxLength 100 | **Confirmed fallback gap** | The independent budget confirmation is 104 characters and fails at 100, succeeds at 200. Exact review length 107 is fixture-dependent. Add bounded short alternatives retaining the same target, polarity, old/new decision and unit. If none fit, retain pending and expose a diagnostic; do not send invalid arguments. |
| No bounded-decline scope | **Confirmed capability omission** | [decline:841](../../implementations/mixed_adaptive/alternate.py#L841) always needs global inventory. The same explicit two-query BM25 scenario declines at step five in X0, while X1 stops after four reads. Add a separate source-authorized finite search/stop scope with exact delivered actions and all still-discovered candidates checked. Global cheapest/no-fit must stay unknown under incomplete top-k scope. |
| Nine-step task needs ≤30 s/model call | **Partially supported as a budgeting concern, not a strict per-call limit** | Productive X1 uses one inference call per action. Total model/tool/retry elapsed time must fit the episode; nine model calls at about 30 s already leave limited transport margin. This is not a measured duration, and unequal call times can still fit. Use actual remaining-deadline budgets, rather than a universal per-call threshold. |
| Worst case after outer deadline check exceeds sandbox | **Confirmed deadline enforcement gap; exact maximum unresolved** | [run_episode:1082](../../implementations/mixed_adaptive/alternate.py#L1082) fixes client timeout 40 and checks the deadline only at the outer loop. A simulated clock admits a turn at second 261, then two inference attempts and three identical environment attempts of 40 s each, finishing at simulated second **461**, with no second deadline guard. This proves an admitted chain can exceed 300 s. It does not measure real network time or establish a hard 460-second maximum; SDK retry semantics and real delays matter. Cap every dispatch/retry by remaining time, reserving final bookkeeping and preserving exact-action uncertainty when redelivery cannot finish. |

## Shared claims and final priority decision

The review correctly distinguishes old TF5/TF6 transport envelopes from the
current validator adapter. This does **not** prove current runtime observations
cannot carry unprompted shopper text. Existing mixed nested-budget/refusal
entrypoints demonstrate actual declared nested shopper authority outside an Ask
reply. The categorical statement that no agent has a channel is overbroad;
only an absent undeclared out-of-band channel is established. The root shared
contract audit supplies the upstream lines.

Preserved TF6 schemas are useful quantity-less-operation evidence, but its cart
rows do not universally provide final totals: the actual fixture has
`current_price` on mutation and `price_at_add` on reads. A price-only contract
must not acquire invented mandatory fees/final-quote fields, and a contract that
actually declares final charges must not be treated as price-only to pass.

The new probes establish the high X1 defects even though old parity suites pass.
Keep X0 as the mixed candidate for further development, hold X1 from submission
consideration, and make the next readiness decision on new evidence. Broad claims
that all six are live-ready, that X0 has zero wrong purchases generally, or that
X1's rewrite saves money are not established by these fixtures.

## Update plan: no implementation in this assessment

### P0: independent X1 correctness and runtime containment

1. Add typed protocol records and staged pre-dispatch validation in
   `TransactionWorkflow`. Preserve the independent reducer/workflow architecture;
   do not copy LivePlan or its planner. Add delivery/effect-first observation
   handling and bounded failure recovery without redispatching an uncertain buy.
2. Replace quote-presence replacement authority with scoped operation/polarity
   decisions. Preserve direct negative adds; reject a contradicted value change;
   confirm only unresolved target-specific changes using plain exact propositions.
3. Correct pending supersession/dispositions with per-clause provenance. Do not
   delete old conditions, unrelated revision scopes or counter-questions just
   because the model emits no update or the shopper later says Yes elsewhere.
4. Traverse eligible approved inference fallbacks with bounded attempts and
   per-dispatch deadline caps. Preserve nonthinking, approved literal models,
   explicit pin behavior, unknown-cost suppression and the two Sonnet attempts.

### P1: both variants and membership/procedure recovery

5. Repair X0's bounded ordinary approval/revision/explicit change-denial forms,
   including `No, don't change it.`, and direct complete same-unit budget forms.
   Add a small readable exact title/qualifier fallback without changing fixed text.
6. Suppress purchase approval/reapproval on either implementation while its exact
   previous order effect is unresolved. Use only actual permitted reconciliation;
   no blanket `error`/`finished:false` no-effect assumption.
7. Plan named membership and recovery messages before optional questions, using
   actual certificates, precise batch membership or legally combined propositions
   where available. Keep insertion, cost, stock, quantity and approval scopes
   intact. Expose a clear insufficient-budget outcome when no legal path fits.

### P2: declared contract capabilities and compact protocol compatibility

8. Add sourced opening, actual price-unit/number-format/attribute-unit bindings,
   explicit list predicates and bounded-search decline scope. Keep profile
   evidence separate from authority and retain global proof requirements outside
   an explicitly authorized bounded scope.
9. Add bounded fenced/prefixed JSON parsing and semantically equivalent compact
   confirmation variants. Improve clause interpretation without discarding real
   negation or conditional scope. Extend actual numeral-one operation wording,
   not arbitrary quantity defaults.
10. In X0, support declared cart-order semantics when optional identity arguments
    are omitted even if its role also declares an identity path. Require a clean
    actual cart and all quantity, cost, stock and procedure proofs. Retain schema
    rejection for required missing identities and do not infer cart checkout from
    the mere presence of optional arguments.

### Acceptance tests before any new readiness claim

- Actual entrypoint: red request plus `keep red, not blue`/`I said red, not blue`/
  `Blue? No, red` cannot install or buy blue; fresh explicit red→blue Yes can.
  Direct `not blue` installs a negative predicate without an unnecessary change
  question. Preserve item/component/unit/operator/hardness and unaffected clauses.
- Current ten malformed-shape cases produce bounded diagnostics and no escaping
  exception; valid baseline still buys. A grouped withdrawal is validated before
  asking. If a delivered purchase's later parser fails, its action/effect/history
  remains recorded and no new purchase is dispatched.
- Ambiguous approval followed by fresh unconditional approval of the unchanged
  exact basket can complete; a changed basket, conditional old answer, unrelated
  Yes, seller text, omitted clause, or unrelated no-op transaction cannot clear a
  material unresolved obligation.
- Haiku 400/429/model-specific 503 cases can reach a permitted Luna path; mismatch
  and returned-reasoning quarantine stay correct. Unsupported provider/model and
  explicit Sonnet pin behavior remain unchanged; every attempt has thinking off.
- Named-kind baseline and legally feasible named recovery complete inside actual
  budgets. Where two identity proofs plus two approvals cannot legally fit three
  messages, preserve a safe unresolved result. Demonstrate any proposed batch or
  combined optimization on the actual proposition/cart/quote contracts first.
- Unknown receipt effects spend no further purchase-consent message and cause no
  second order; definite no-order and accepted unfinished outcomes retain their
  distinct recovery/finish paths and exact transport idempotency.
- Operator/conditional ledgers, grouped AND/OR/NOT/choices, seller/voucher/shared
  SKU, current cost/stock/quantities, profile routing and fixed process duties keep
  their existing positive and adversarial regression controls.
- No-budget currency, typed/unit-bearing prices, declared number formats, opening
  authority, list semantics and bounded decline each have grounded positives and
  missing/ambiguous-contract negatives. No fixed product/unit lookup is added.
- A simulated nearing-deadline inference/environment retry sequence must never
  dispatch past its remaining allowance; cap each HTTP timeout and retry by the
  remaining finishing reserve. If final delivery is unknown, stop with
  that exact uncertainty, preserving the existing action envelope.

Rebuild only after authorized implementation and preserve the reviewed hashes.
Run the expanded focused, same-world artifact parity, complete offline, model,
size and historical-preservation gates. A new suite pass must report exactly what
was tested and retain unmeasured model/race/integrity/server-acceptance limits.

## Reproduction

From `private/oro`:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 notes/wesley-six-candidate-assessment/probe_mixed_six.py --check
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q tests/test_mixed_v2_remediation.py \
  tests/test_mixed_alternate_contracts.py tests/test_mixed_candidate_parity.py \
  tests/test_mixed_round4_remediation.py tests/test_mixed_semantic_update.py
```

The first command verifies the saved **79 targeted cases** exactly. The second
contains the existing **194 mixed contracts**, a separate regression count.
Neither is a replay of Wesley's unpublished fuzz corpus or a live evaluation.
