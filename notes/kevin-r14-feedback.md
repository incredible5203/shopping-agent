# Feedback on Kevin's round-14 review

Status: independent assessment and proposed repairs, not an implementation
report. The original reviews/probes/results and all six current miners remain
unchanged. This is prepared local feedback; no message has been sent.

The decisions and per-candidate work packages are in
[the R14 update plan](six-candidate-r14-update-plan.md). Detailed source and
execution evidence are in the [SINGLE](six-candidate-r14-assessment/single/report.md),
[MULTI](six-candidate-r14-assessment/multi/report.md) and
[MIXED](six-candidate-r14-assessment/mixed/report.md) assessments.

## Accepted findings and preserved successful repairs

The review correctly identifies a substantial liveness problem in R13:
small positive grammars reject previously valid descriptions, monetary
propositions and contingencies. This is not evidence that the earlier safety
checks should be removed. The next update must retain the lower-bound/negation
protection, independent source arguments, target-aware events, actual cart
reconciliation and visible preferred-rival protection while restoring valid
neighboring cases.

Our independent controls confirm the SINGLE quantity risk with actual checkout
semantics: two distinct explicit two-unit descriptions purchase two units
against a request for one. The one-unit twin buys one and a known two-unit
negative blocks. Both descriptions produce the same wrong order in each prior
slot: four current and four historical wrong-order traces in total.
The published wider matrix annotates cart quantity but is not by itself a
complete charged-quantity oracle for every row. We preserve that evidence
and distinguish it from the independently completed quantity controls.

The SINGLE warning scan also misses actual session prohibitions. This is an
authority/safety defect in addition to the documented false stops. It needs a
complete scope repair, not only an exemption for irreversibility warnings.

The MULTI replays reproduce the two-item total-budget loss (16/16 to 6/16),
the result-order noun error, M1 message-description loss and the inherited
fresh preposed-fragment failures. These are valid repair targets. Lower-bound
false-cap protection must remain: the new source is safer than the old source
on that control, while truthful fresh lower-bound completion still has gaps.

We extend M-N8 from a note to an optimization-safety work package. With an
exhaustive truthful inventory, `lowest total weight` and a separate monetary
budget can produce a payable-price objective when the compiler omits the real
objective. Both current candidates then buy the cheaper, heavier item. An
explicit correct weight objective buys the lighter item. The old M0 omission
control buys the lighter item; old M1 already chooses the heavier item. Thus
the new monetary inference creates an M0 regression and exposes an inherited
M1 coverage gap; the old M0 success does not prove correct general objective
verification. The review's same-sentence fixture stops before exposing the
wrong-order consequence. Source objective ownership needs a native assertion.

The canonical M1 controls also narrow the old enthusiastic-approval comparison:
both old and current complete 5/10 at each one-, two- and three-message limit.
The initial lower old count came from the response-protocol filename mismatch,
not an implementation regression. The remaining refusal/argument scope and
question-usability gaps are still legitimate investigation targets.

## Recommendations requiring correction or qualification

| Review point or proposed extension | Decision and reason |
|---|---|
| Prefer identifying prohibitions over exact positive forms. | Accept the critique of brittle positive lists; reject a universal denylist replacement. Silence of a finite prohibition matcher is not proof of permission, quantity, complete effect or source coverage. Real session prohibitions currently bypass that matcher too. Require independently scoped operation/source proof and paired live/safe controls. |
| Treat an unrecognized contingency consequence as no trigger. | Reject this as a general rule. The unrecognized span may contain a prohibition, notification, retained hard condition or else duty. Unsupported permission cannot authorize fallback; preferred work may continue only after source-duty separation is established. Otherwise clarify or retain uncertainty. |
| Reject any count attached to an add effect. | Accept that any explicit non-one effect must defeat a one-unit certificate. Distinguish sellable-unit count from quantities in a duration, cart summary, unrelated clause or pack description. Rejecting every number would create another false-stop grammar. Do not probe an unproved mutation to learn its count. |
| Read any `new_price` independently of event kind. | Accept event-kind independence for authoritative current price observations, with exact target, SKU, quantity, unit, source path and revision ownership. Reject arbitrary key-based attribution of another product's or conflicting event price to the selected line. Actual add/cart facts must invalidate stale proof even with no event. |
| X1 targetless stockout, described by the review as outside `oro_event_v3`. | Accept the authority defect: missing/unknown target scope can become unsupported selected-loss permission. Public examples have targets, but we have not independently established a formal exhaustive event schema proving every targetless payload invalid. Repair ownership without claiming production frequency or an unverified schema guarantee. |
| Refusal or withdrawal language should recover naturally. | Accept better question scoping and registered answer interpretation. A No to withdrawal retains the argument. It cannot be turned into withdrawal, eligibility proof or fresh consent to restore a purchase count. Meaning, informative property evidence, exact withdrawal and purchase approval are separate. |
| Harmless envelope keys and null fields should be accepted. | Support only contract-proven reply paths and omission-equivalent optional fields. Unknown substantive sidebands, null mandatory proof and conflicts remain unresolved. The public TF6 tool declarations do not supply `response_schema`; extension tests do not establish an upstream promise for that field. |
| Open-every-row liveness cost, marked intended in the review. | Agree that the cost alone does not establish a correctness defect. A still-possible preferred rival cannot be ignored to save reads. Optimize only with actual field, query and revision evidence establishing irrelevance. Titles, profiles and top-k truncation are insufficient proof of absence. |
| Rerun every historical probe and diff outputs. | Accept an audited liveness replay gate. Preserve every original file, isolate Git-exported old private sources, inspect side effects and use new exclusive outputs. Do not run restore scripts or archive-overwriting runners. Classify real semantic outcomes; always-Yes shoppers, fixture errors and zero exits do not define correctness. |
| Historical M1 language/approval comparisons. | Shared response helpers select M1 fields by canonical `alternate.py`/`agent_v1.py` filenames. A renamed old export can receive M0 response fields. Preserve initial raw outputs, then use an explicitly recorded canonical-filename/native-protocol control before attributing an old M1 language outcome to its implementation. This does not invalidate independently reproduced budget and tool-role regressions. |
| Honest TF6 trigger and unfinished stockout. | A source-aligned compiler quote is not proof that loss of one selected SKU satisfies a condition about color/model availability. Without sufficient scope and competitor evidence, unfinished fallback is not automatically a liveness defect. Preserve explicit selected-offer positive controls and normal-work regressions separately; do not waive top-k/global preference protections. |
| `claims:[]` on a reason request. | Separate schema validity from declared procedure. Generic tools may permit an optional empty array with an otherwise sufficient explanation. The exact public TF6 declaration additionally requires structured claims when a reason is requested; the reproduced empty array violates that conditional duty despite being schema-valid. |
| X0-N4's second add description. | The `given variant ... Each call adds one unit` regression is independently reproduced. It is absent from the cited `t0_desc.out`; that output's `a single variant ... Each call ...` form buys on both versions. Correct the evidential citation rather than rejecting the independently confirmed defect. |
| Compile-call counts unchanged (M-N9). | Qualify by case. An independently replayed `for under ... total` case increases compilation from one to two calls before its natural readback is rejected, within unchanged caps. A short prompt-growth observation cannot establish unchanged dispatch counts for every regressed case or measured billed cost. |
| File/prompt growth and cost notes. | Accept measured bytes and prompt lengths as such. Current files remain below 900000 bytes. Storage and character growth alone do not measure billed tokens, actual model quality or latency; preserve non-thinking policy and existing dispatch limits. |
| Prefer S0/M0/X1. | Retain as a finite probe preference, not sufficient evidence to drop S1/M1/X0 or merge the six niches. The requested deliverable remains six separate specialists. |

The recorded public TF6 beige order has `final_in_gold:false` and reward 0.
A synthetic stockout completion is therefore not a measured gold success or
official reward. Tests should preserve real hard conditions and tier semantics,
not inject hidden gold IDs into the agent.

## Acceptance response

For every changed gate, the next update will report valid completions gained
or lost, unsafe dispatches, actual delivered order/quantity/payable, required
questions and event/read delivery. It will add independently authored syntax,
scope and adverse variants before source edits, then run source gates,
committed-input builds and the entire rebuilt-artifact suite. The unchanged
576-attempt matrix and six native policy suites have separate roles; matrix
completion is not a native strategy leaderboard.

No model switch, extra inference allowance, thinking, paid call, live practice,
registration, submission, push or automatic baseline promotion is proposed.
