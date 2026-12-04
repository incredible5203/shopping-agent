# Independent assessment of Wesley's second six-candidate mixed review

Status: assessment and scoped update plan only. No miner source, generated
submission, review, published probe, historical note, or preserved control was
changed for this assessment. The six candidates have not been repaired again.

The reviewed evidence is
[Wesley's round-two mixed review](../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r2.md),
committed in `77844117512407fcfa671abd730d967c71f15c8b`. Its current mixed targets
match source checkpoint `85eba17` and delivery `5447b8e` exactly:

| Target | Independent implementation | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| X0, `agent.py` | `mixed_adaptive.orchestrator.v4` | 388,006 | `75d9054e7a0cf02c4f6931e2f6ce965d0fb6d087fbd19e86d2fad8964b6cea81` |
| X1, `agent_v1.py` | `mixed_adaptive.transaction_workflow.v2` | 106,016 | `05cc8d6ceac2487d52c4ecefece4fc9849e13c7da9b38897072713ea30cdd3ea` |

Both need scoped updates. X0's unnecessary condition latch is a substantial
demonstrated liveness regression. X1 has demonstrated wrong purchases when a
misread model proposal weakens a requirement or selects an explicitly rejected
value. These are different failure classes and require different fixes.

## Evidence and limits

All 14 published `p7_*.py` probes, plus the published `dbg_x0_price.py`, were
inspected before running. Their clients, products, shoppers, and clocks are
scripted; `common7.old_path` reads our earlier mixed sources from Git `f85f1bc`,
not an archived winner. The TF6 harness reads the public fixture as data.
Published scripts and saved outputs were left unchanged. New stdout/stderr is
under [mixed/](mixed/); the main command/output/hash ledger is
[published-replay.json](mixed/published-replay.json).

[independent_checks.py](mixed/independent_checks.py) adds 20 paired cases: 40
actual runs comparing each current source with its generated submission. Every
pair produced the same result. [independent-checks.json](mixed/independent-checks.json)
contains full traces, current target hashes, committed requirements, condition
state, and inference timeout values. This demonstrates source/artifact parity,
not correctness of every extracted natural-language instruction.

No live inference, network request, wallet, registration, submission, or archived
winner execution was used. Synthetic wordings cannot establish the real
shopper's distribution, extraction error rate, race score, model latency or
server acceptance. Therefore "largest score risk", "most robust of all six",
and the recommendation to prefer X0 are hypotheses rather than measured
rankings. Keep both mixed candidates available for the eventual comparison.

The unavailable, uncommitted round-six scripts cannot be independently replayed
from this review commit. Their 600-run fuzz claims and exact historical routing
reruns remain attributed observations. The committed new-key fuzz is replayable:
seed 7, 350 runs, 349 purchases, zero reported wrong purchases and zero escaping
exceptions. That finite corpus does not settle the separate polarity defects.

## Decisions on every current numbered finding

"Confirmed" means the scoped failure was reproduced or follows from its exact
reachable contract. "Partial" accepts only the stated demonstrated portion.
"Rejected" identifies a mistaken premise. "Unresolved" retains missing evidence.

| Finding | Decision and class | Evidence, actual scope, and plan |
|---|---|---|
| Shared §2.3, X0-N1 | **Partial; confirmed liveness regression, overbroad examples and proposed remedy rejected.** | X0 rejects a fully represented `It must be LED.` through a separate withdrawal latch; `Sounds good, go ahead.` after an exact approval also becomes a material condition instead of an unclassified approval. Terse `LED, please.` still buys. See `p7_x0_hidden_need.out`, `p7_supersede.out`, and the independent paired cases. But `LED, but nothing too bright.` includes an unrepresented brightness condition; the old purchase is not proof of correct fulfillment. `I just need it to work` is potentially ambiguous functional content. Do not mark all seven wordings harmless. Package X0-A below replaces the latch without dropping new requirements. |
| X0-N2 | **Confirmed; target-aware revision liveness.** | `Yes, 80.` and `Yes, blue.` are recognized by `observe_revision_answer`, then rejected by the generic authority recheck. `No, keep it.`, `No, keep the current budget.`, and `No, keep it red.` regress; `No, don't change it.` and explicit old scalar forms work. The in-memory one-check demonstration reproduces the cause, but a global whitelist for two values is not an acceptable production fix. Use one proposition-bound confirmation decision throughout (X0-B). |
| X0-N3 | **Confirmed; pre-existing price-change recovery liveness, not stale-price purchase.** | After 2400→2450, still under the 2500 cap, X0 correctly invalidates consent but never completes a new approval; stockout in the same position recovers to L04. `p7_e2e_recovery.out` and `dbg_x0_price.out` reproduce both versions. Existing membership can remain valid when only price changes; an early membership-confirmation skip also skips a requested combined reapproval. X0-C separates the two dependencies. A new approval must follow fresh payable evidence and preserve objectives, not always force the same listing. |
| X0-N4 | **Confirmed; scoped affirmation liveness.** | TF6 `Yes.` recovers red→beige; `Yeah, that's the one.` stops at step 4. Both source/artifact pairs reproduce it. X0-B/X1-C add bounded common affirmation forms for the actual single-item proposition. A yes to membership cannot authorize purchase, and a single-item affirmation cannot establish every member of an arbitrary batch. |
| X0-N5, model calls | **Partial; observed synthetic overhead, unmeasured performance proposal.** | The stalled suite traces reproduce approximately 2.2–2.7 inference calls/step. This is diagnostic evidence, not a live cost or score estimate. Fix repeated unresolved scheduling first, then compare model calls on the same fixtures; do not lower safety gates to reduce calls. |
| X0-N5, question wording | **Confirmed; presentation.** | Withdrawal questions include an internal reply number and quote a complete source as if every clause were an additional condition. X0-A renders the actual unresolved clause, with a precise confirmation/clarification option rather than automatic withdrawal as the sole recovery path. |
| X1-N1 | **Confirmed for separately committed clauses; part of the claimed corpus needs qualification.** | A split LED hard rule plus USB soft preference both commit, yet `pending.s5` remains `unrepresented_statement`. The independent trace records both final tests. `Sure! I need LED, thanks.` similarly leaves neutral fragments. A full quote containing both hard LED and `prefer USB` is rejected by the hard/soft scoping check in **both** versions; that malformed full-quote proposal is not evidence that every full-quote form should buy. A source containing an actual second hard condition must remain represented or pending. Package X1-A aggregates only actually committed clause coverage. |
| X1-N2 | **Confirmed; model-error robustness with actual unsafe purchases.** | `LED, please. And don't drop the black requirement.` misread as withdrawal buys white L03 in 7 steps in v2; v1 refuses that update. `Black rather than white.` misread as positive white buys L03 with and without approval in both versions. Method probes also accept negated strength weakening and `Don't raise my budget to 3000 US cents.`; `I can't spend 3000 US cents.` and `Black is not optional.` were already unsafe at reducer level. The accepted typed proposal contradicts actual sourced polarity. X1-B must check all update operations and target scope, not only replacements. |
| X1-N3 | **Confirmed where the supplied schema is restrictive; "common" frequency unmeasured.** | Current full/compact messages are 128/116 characters. At `maxLength` 60 and 100 the approval is refused before dispatch; at 120 compact form fits. A compact renderer already exists, so the gap is insufficient semantic compaction, not absence of any schema check. X1-C prioritizes exact identity/quantity/payable and relevant human qualifiers; do not remove a required fixed text or silently truncate a material qualifier. |
| X1-N4 | **Confirmed in the named-kind three-message fixture; procedural optimization must remain conditional.** | Hidden need, named membership batch, initial approval consume all three messages. Revision, stockout or price-rise requires another; the generic-kind controls finish. This demonstrates reserve/combination headroom, not permission to merge every duty. X1-C combines one exact membership/approval proposition only where actual phase, tool, fixed wording and duty dependencies permit. Otherwise retain separate questions and avoid optional work that would consume recovery reserve. |
| X1-N5, optional `null` keys | **Partial; bounded protocol robustness, not an escaping-exception or automatic-acceptance requirement.** | All ten injected fields halt before an action; `goals.clauses` and `dispositions` differ from v1. The new validator intentionally rejects wrong container types and diagnostics stay bounded. Do not blindly map `duties:null` to `[]`: this fixture explicitly requires approval. Do not treat `clauses:null` as a valid empty omission ledger. X1-D may normalize genuinely optional empty envelopes, but must request a bounded repair for required semantics or conflicting initial coverage. |
| X1-N5, TF6 affirmation | **Confirmed; same scoped liveness as X0-N4.** | See paired TF6 runs; retain exact membership scope when adding wording variants. |
| X1-N5, 30-second latency | **Partial observation; rejected missing-precheck cause and impossible completion expectation.** | The 25-second control buys at t=225. At t=240 the ninth call already has timeout 22 seconds (270 deadline minus 8 dispatch reserve), but the review fake advances 30 seconds anyway. A timeout-respecting twin stops safely at t=262. `fetch` already checks remaining time before **both** inference and environment I/O. Nine 30-second calls cannot finish inside that budget. Reducing calls/reserving estimated inference work is an optimization proposal; bypassing the deadline or dispatching a late purchase is not a fix. |

Important source points (all at the reviewed checkpoint):

- X0 [_reply_polarity / _conditional_statement](../../implementations/mixed_adaptive/agent.py#L24),
  [new source latch](../../implementations/mixed_adaptive/agent.py#L4253),
  [nested shopper latch](../../implementations/mixed_adaptive/agent.py#L2353),
  [withdrawal-only recovery](../../implementations/mixed_adaptive/agent.py#L2830),
  [target-aware confirmation](../../implementations/mixed_adaptive/agent.py#L2878),
  [authority recheck](../../implementations/mixed_adaptive/agent.py#L3296),
  [early membership skip / combined binding](../../implementations/mixed_adaptive/agent.py#L1595).
- X1 [typed staged install](../../implementations/mixed_adaptive/alternate.py#L282),
  [approval rendering and compact fallback](../../implementations/mixed_adaptive/alternate.py#L834),
  [phase/duty validation](../../implementations/mixed_adaptive/alternate.py#L889),
  [all update branches](../../implementations/mixed_adaptive/alternate.py#L989),
  [single-quote residual](../../implementations/mixed_adaptive/alternate.py#L1080),
  [answer/pending lifecycle](../../implementations/mixed_adaptive/alternate.py#L1230),
  [pre-call deadline and timeout](../../implementations/mixed_adaptive/alternate.py#L1319).

## Decisions on the review's seven shared scoping proposals (§2.3)

1. **Reject "only consent or revision replies create obligations" as a blanket
   rule.** A property reply or declared nested shopper event can introduce a
   separate hard condition. The independent reply `LED. Delivery this week is
   required.` currently buys L02 in **both** X0 and X1 when the scripted model
   quotes the whole answer but represents LED only. No delivery evidence was
   provided. This is an additional omission counterexample, not a successful
   run to preserve. Keep clause accounting on every authoritative shopper
   source; distinguish condition, preference, fact and consent state.
2. **Reject "only explicit condition cues" as the completeness rule.** That
   delivery sentence has no `if`, `unless`, `as long as`, `provided`, `only when`
   or similar cue. Cues can prompt investigation but cannot define the entire
   set of substantive requirements. Removing `must/need/not/but` from a broad
   detector alone would exchange false positives for unsafe omissions.
3. **Accept evidence-based satisfaction with a retained dependency.** A literal
   `under 40` requires a strict comparable total below 40; `still in stock`
   requires the exact SKU and quantity's fresh stock evidence. A clause covered
   by verified active gates need not demand withdrawal. Keep its requirement,
   provenance, operator, unit and freshness dependencies so later changes can
   reopen verification.
4. **Accept genuine restatement coverage.** `It must be LED` is answered by the
   actual LED rule and corresponding property evidence. Do not infer this
   merely because a desired value occurs somewhere in a quote or inventory.
5. **Accept scoped neutral language handling.** Politeness and connectives can
   remain after all substantive clauses are covered. An explanatory clause can
   also introduce a new requirement; classification is per span and scope.
6. **Partially accept additional resolution paths.** A verified typed
   representation, a precise clarification, an explicitly sourced correction,
   or an actual withdrawal can resolve its own clause. A fresh generic purchase
   `Yes`, an omitted `conditions` array or a model `no_change` label cannot erase
   an earlier real condition. A fresh approval that explicitly names the
   condition still needs actual fulfillment evidence or an explicit relaxation.
   Prevent identical repeated questions in an unchanged context, while allowing
   bounded follow-up after genuinely incomplete answers or changed evidence.
7. **Accept a natural-reply regression corpus.** Add paired safe/unsafe variants,
   not a list that asserts every chatty wording should buy. Measure message and
   inference counts as well as purchase correctness; preserve all original
   stock, quote, order-effect, budget and model-policy regressions.

## Previous-finding status reconciliation

This accounts for the previous IDs repeated in the new review; it does not
reclassify historical evidence or claim the unavailable scripts were replayed.

| Previous finding | Current assessment |
|---|---|
| X0 F1 clause ledger | Carried implementation and existing regressions retained. Its unavailable round-six reruns are not fresh independent evidence here. New shopper-source omission remains separately demonstrated above. |
| X0 F2 reply gate | Confirmed 15/21 versus 12/21 classification in this finite corpus. Unknown replies still require scoped recovery; they are not universally negative or conditional. |
| X0 F3 revisions | Confirmed mixed result, as detailed in X0-N2; do not describe the whole package as fixed. |
| X0 F4 order errors | No new wrong-order claim is established by this review. Preserve unknown-effect and definitive-refusal distinction; do not broaden retry authority. |
| X0 F5 TF6 | Confirmed for `Yes.` and the recorded tool shapes, not a universal stockout guarantee. Chatty affirmation is an independent liveness issue. |
| X0 F6–F8 and F10 | Historical accepted repair state carried; exact uncommitted reruns unavailable from this review commit. No new source change justified solely by the status label. |
| X0 recovery after approval | Stockout positive confirmed; price-rise reapproval gap confirmed, as above. |
| X0 cheapest/no-fit | Correctly unresolved under top-k/no-completeness evidence. The review's intended unfinished result is accepted; buying a sampled cheapest or declaring global no-fit would violate the supplied scope. |
| X1-1 pending latch | Approval grammar improves to 14/21, but false material pending entries and split-clause latching remain. Confirmed partial, not globally fixed. |
| X1-2 negated revisions | Confirmed partial fix plus new unsafe weakening. Preserve working `Keep black, not white` rejection while adding operation-wide source validation. |
| X1-3 escapes | New-key 350-run corpus reproduced with zero escapes/wrong purchases; unavailable old 600-run script not independently repeated. A finite fuzz pass does not refute targeted polarity failures. |
| X1-4 Luna fallback | Implementation now has bounded transient fallback; preserve policy and existing regressions. Exact uncommitted round-six 400/429/503 rerun not independently replayable here. Do not infer missing-billing calls are free or permit thinking. |
| X1-5 membership question | Named baseline buys in 9 steps/3 messages, generic in 8/2; batch titles work. Message headroom gap is confirmed, as X1-N4. |
| X1-6 medium findings | Opening and fenced-JSON status carried; null strictness is scoped above. No blanket rollback of the staged validator. |
| X1-7 low findings | The larger rendered approval exposes restrictive-schema liveness; preserve its useful exact proposal facts while repairing compaction. |

## Separate implementation work packages

The following is an update plan, not completed implementation. Keep the existing
X0 orchestration/evidence architecture and X1 transaction reducer independent;
share behavioral fixtures rather than copying engines or prompts.

| Package | Scope and concrete change | Required positive and negative acceptance cases |
|---|---|---|
| **X0-A, priority 0** | Replace source-wide withdrawal latching with source/statement coverage integrated into `LivePlan`'s actual clarification, revision and conditional evidence. Account for represented requirements and genuinely neutral spans. Preserve remaining substantive clauses from property, approval, revision and declared nested shopper channels; prefer precise interpretation/clarification before withdrawal. Separate an unclassified approval attempt from a material condition. | `It must be LED`, sourced LED exclusions, polite/no-preference reminders and ordinary fresh approval finish without a withdrawal tax; genuine brightness/delivery tails remain pending unless represented and verified. `LED. Delivery this week is required.` must not buy from a whole quote mapped only to LED. Generic later Yes and empty extractor conditions must not clear a prior material condition. |
| **X1-A, priority 0** | Maintain per-source coverage across the **staged batch** of successfully validated updates/dispositions. Union actual represented spans rather than recomputing from one quote after each reducer call. Keep hard/soft/operator scope and unresolved spans separate. A broad quote alone does not prove all clauses were represented. | Split hard LED plus soft USB and split LED plus valid `ne halogen` commit without false residual; `Sure! ... thanks` is neutral after coverage. An omitted independent hard clause remains material, including full-quote partial semantic updates; a failed/rolled-back second update contributes no coverage. Same-source replay and older updates cannot erase newer intent. |
| **X1-B, priority 0** | Apply operation- and target-aware source-polarity validation to budget, quantity, predicate add/replace/withdraw/strength, duties and joint semantic updates. Represent positive, forbidden, retained and preferred spans separately. On a conflict, retain the established rule and request one explicit scoped confirmation; do not apply the contradictory model proposal. | Both actual white-purchase counterexamples stop or clarify; every negated withdrawal/softening/budget increase is blocked. Positive `Drop the black requirement`, `Make black optional` and an actual explicit 3000-unit budget change remain available. Valid negative predicates such as `Anything but white` remain negative, not auto-rejected because they contain negation. Contrast or preference never becomes positive authorization for the rejected value. |
| **X0-B, priority 1** | Interpret one runtime-bound confirmation proposition once and carry that decision into its exact generated authority record; retain source, target, before/after, registration and revision stamps. Extend ordinary affirmation/retention grammar within the actual question scope. | Budget/color value-bearing Yes and old-value keep/no forms resolve correctly; contradictory scalar, additional condition, mismatched unit, a Yes to another field, stale answer and negated command do not. TF6 `Yeah, that's the one` matches one observed membership only. |
| **X0-C, priority 1** | Separate valid membership caching from current purchase-consent scheduling. On a price-only refresh keep identity proof but obtain new payable evidence and an independent fresh approval; then refresh required stock before purchase. Respect hard cap, objectives and remaining messages. | The named 2400→2450 case finishes with a third message, fresh 2450 consent and postapproval stock; a rise beyond the cap never purchases. Stockout still recovers to L04; an unknown prior order never triggers a new order or new approval sequence. |
| **X1-C, priority 1** | Add schema-sensitive semantic approval rendering and a legal combined membership/approval question with independently bound results. Remove internal serialization clutter, preserve exact SKU/quantity/total/unit and necessary distinguishing qualifiers. Reserve recovery work. | Named baseline plus one revision/stockout/price change fits three messages where actual contract permits combining; restrictive `maxLength` 100 fits an exact concise proposal. At 60, use a genuinely sufficient shorter form or remain unresolved if essential semantics cannot fit. Required fixed wording and phase ordering are never truncated or bypassed; mixed batch answers do not certify every listing. |
| **X1-D, priority 2** | Improve schema repair/optional-null handling only with a documented protocol distinction between absent optional collections and required semantic coverage. Keep the staged validator, depth/node bounds and atomic rollback. | Empty optional `updates/profile/members/dispositions` may be normalized under the protocol; null/malformed required items, predicates, objectives, duties or clause evidence cannot erase actual request obligations. A bounded repair can supply valid data; repeated malformed output stays unresolved without escaping exceptions or unsafe dispatch. |
| **Both, priority 2** | After the safety/liveness packages, profile same-fixture inference attempts and reserve decisions. Keep existing pre-I/O deadline and SDK timeout caps; reduce redundant work if measured. | Retain 25-second completion and timeout-respecting 30-second stop; never dispatch late because a fake ignores timeout. Compare calls/step and messages on unchanged scenarios without weakening stock, price, approval or clause gates. |

## Completion gates for the later implementation

Keep `agent.py` / `agent_v1.py`, the frozen development bases, preserved mixed
control, historical reviews and all original evidence bytes. Use only approved
OpenRouter models with thinking disabled, bounded fallback, per-call specialist
eligibility and unknown-billing suppression. Keep UTF-8 source strictly below
900,000 bytes without obfuscation or padding. Do not introduce product-specific
property tables or choose policies from race identity or calendar time.

After implementing each architecture independently, run its paired positive
and negative entrypoint corpus on source and rebuilt artifact, then the joint
offline suite and preservation/build/model/size checks. Recompute all 15 local
structural pairs without claiming server clearance. A later evaluation must
measure actual task success and model cost before either mixed candidate is
promoted. Nothing in this assessment changes the designated development bases.
