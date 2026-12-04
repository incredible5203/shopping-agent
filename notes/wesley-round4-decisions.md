# Wesley round-four review: verified findings and settled changes

Assessment date: December 3, 2026. Review commit:
`71d803d92c6e91c04ef1c7641a5cc59f5b460749`; reviewed implementation commit:
`1211214`. **This is an assessment and implementation decision record. No miner
code was modified.** The three original reviews, generated agents, independent
sources, mixed control and frozen v1 bases remain unchanged.

## Subsequent reply and published probes

Wesley added [errata and a reply](wesley-round4-reply.md) in `40ecb7d`, followed
by the [original probe scripts and outputs](review-evidence/wesley-probes/README.md)
in `07dad85`. The [reply assessment](wesley-round4-reply-assessment.md) records
their independent replay, an explicit O2 decision and the corrected O13 verdict.
It supersedes earlier statements that the probe scripts were unavailable.

## Scope reconfirmation recorded at `dd7fcdf`

At that follow-up, `71d803d` was Wesley's latest review in the available local
references, followed by assessment commit `4a52b8a`. No later review was found
then; a remote refresh could not authenticate. The subsequent local reply and
probe commits above are now available and assessed separately.

The three original reviews, 13 runtime/helper inputs and three frozen baseline
files still match the recorded hashes. All three active agent files are also
byte-identical to reviewed implementation commit `1211214`. The follow-up
rechecks decision coverage and saved evidence; it does not rerun or expand the
previous 1,070-test result. The settled implementation scope remains unchanged.

## Decision

Implement the demonstrated compatibility, consent, revision, evidence and
recovery defects below. Retain the independent FSM, candidate-table optimizer
and mixed orchestration designs. Do not adopt a review recommendation merely
because a scripted episode stopped: incomplete evidence can correctly prevent
a purchase or a global no-fit claim. Each accepted change must preserve the
existing positive paths and the negative authority/constraint checks.

The requested cart-stockout follow-up is included. Both replacements already
recover from stockout on insertion in the reproduced actual-cart world. The
remaining failures concern postapproval freshness in single, business-error
recovery in both, and single's no-alternative recovery after scope invalidation.
Those distinctions determine the repair scope.

## Evidence and identities

| Family | Current bytes | SHA-256 prefix | Design retained |
| --- | ---: | --- | --- |
| Single precision | 119,033 | `d4c6b2e6` | Incremental verification FSM |
| Multi optimizer | 116,147 | `787bf830` | Candidate domains and joint basket optimization |
| Mixed adaptive | 272,012 | `71e26ed4` | Preserved broad orchestration control |

Full hashes, review inputs and evidence files are bound by the
[manifest](review-evidence/wesley-round4-2026-12-03/manifest.json).
Assessment records:

- [Single assessment](review-evidence/wesley-round4-2026-12-03/single-assessment.md):
  all S1–S13, 53 recorded observations from actual entrypoints and explicitly
  labeled isolated-method checks, plus 18 offline assertions including causal
  comparisons.
- [Multi assessment](review-evidence/wesley-round4-2026-12-03/multi-assessment.md):
  all O1–O15 and their subclaims, 37 actual-entrypoint synthetic cases.
- [Mixed decisions](review-evidence/wesley-round4-2026-12-03/mixed-decisions.json)
  and [results](review-evidence/wesley-round4-2026-12-03/mixed-results.json):
  routing, ordinary-reply, revision, scope and optimizer rechecks on the
  unchanged control, including positive counterexamples.
- [Stockout traces](review-evidence/wesley-round4-2026-12-03/stockout-results.json):
  12 actual-entrypoint cases, including two successful no-event controls.
- Existing full suite rerun: **1,070 passed in 19.55 seconds**, with
  [raw JUnit](review-evidence/wesley-round4-2026-12-03/baseline-suite.xml) and
  [summary](review-evidence/wesley-round4-2026-12-03/baseline-suite.json).

The new probes assert recorded behavior and causal comparisons, including
defects. They are not additional passing production regression tests or proof
that the proposed fixes are implemented. Wesley's own probe scripts were not
committed; exact undisclosed fixtures, repetition counts and similarity metrics
cannot simply be treated as independently reproduced. All inference/store
responses in our probes are scripted. No real model accuracy, provider cost,
practice/race score, server acceptance or remote submission history was measured.

## Single: final disposition

Detailed source locations and counterexamples are in the single assessment.
"Partial" means the finding combines valid and invalid or unproved subclaims.

| ID | Verdict | Settled action or qualification |
| --- | --- | --- |
| S1 | Partial | Add source-backed textual availability and declared money-unit semantics. Missing stock/currency stays unknown; grounded conversions already work. No request-currency default without an actual contract guarantee. |
| S2 | Confirmed | Support contractually one-unit `order(id)`, current-cart argumentless checkout, and authoritative full search records where no detail tool exists. Do not promote incomplete summaries. |
| S3 | Partial | Repair legitimate tool-wording false positives and recover locally. Keep independently grounded terminal/cart/message effects; schema-valid model labels alone are insufficient. |
| S4 | Confirmed | Treat definitive listing/message/order business errors locally; retain viable alternatives. Do not inspect arbitrary opening store IDs as product IDs. Separate uncertain transport from a delivered error. |
| S5 | Partial | Fix budget-only single-item no-fit under complete scope and known payable costs. `global` is already declared. Replace brittle scope equality only with a supported semantic coverage proof, never with keyword overlap. |
| S6 | Partial | Name identity/quantity/payable total in flexible approvals; remember refusal and counterquestions; bound retries. Joint approval already names the item. Fresh later consent can reverse an earlier refusal. |
| S7 | Partial | Scope pending state to affected listing/requirement/procedure. Retire explicitly rejected revisions. Confirm an omitted currency from actual context rather than silently assuming it. |
| S8 | Confirmed | An incidental harmless `if` falsely vetoes an otherwise supported reply. Use suspicion for bounded interpretation/clarification; preserve genuine conditional consent. |
| S9 | Partial | Preserve clear new conditions even beside `keep` wording; follow up on yes-have-a-requirement; reinterpret affected non-exact values after a new condition; make observed-field selection deterministic and metadata-aware. Do not harden every soft preference or relax literal exactness. |
| S10 | Confirmed | Reconcile bindings once per observation so identical rereads do not manufacture revisions and erase shopper answers. Invalidate only genuinely changed dependencies. |
| S11 | Confirmed | Produce concise schema-fitting identity questions and plain-language recovery. Preserve required exact wording and essential scope; never silently truncate a condition. |
| S12 | Partial | Retain conservative dispatched-cost uncertainty. Task-specific quarantine breadth is observed, but different content alone does not establish a different compatible wire shape. Require evidence before changing that policy. |
| S13 | Partial | Handle arithmetic overflow locally and guard construction defensively. A third identical transport delivery is a bounded option, not a demonstrated round-three mandate; malformed-input severity is distinct from valid-world failures. |

## Multi: final disposition

| ID | Verdict | Settled action or qualification |
| --- | --- | --- |
| O1 | Partial | Global cheapest works with exhaustive scope; BM25-only scope remains unknown. P1.5 additionally confirms a false scope rejection of "at most 50 per page" despite a full-catalog guarantee, all three rows, total 3 and no continuation. Distinguish page limits from truncated scope; do not replace a global objective with an observed-sample objective. |
| O2 | Partial | Complete infeasible inventory can already decline. Bounded query exhaustion or zero hits cannot prove global no-fit. The suite-160 sentence "Nothing found? Just say so, and don't offer a substitute" alone does not expressly authorize bounded-search decline. Compile a genuinely explicit search-limited rule as a distinct scoped duty; see the reply assessment for the decision and its reachability cost. |
| O3 | Confirmed defect; proposed shortcut rejected | Support the upstream message description and ordinary paraphrases through grounded capability interpretation. Retain actual shopper authority and mutation gates. |
| O4 | Confirmed | Remember proposal-scoped refusal; distinguish current reply progress from an old revision counter; answer a factual counterquestion once; bound identical requests. No is not automatically permanent product ineligibility. |
| O5 | Confirmed in unsolicited-revision path | Add a typed, source-scoped new-predicate revision and invalidate dependencies. New conditions already work through some clarification/opening paths; preserve those. |
| O6 | Partial | Improve automatic observed-field scheduling, useful discrimination and actual message/step reserve. Multiple compiled hints already work. Do not replace grounded questions with an ungrounded generic must-haves question. Wesley proposes one open question; the objection concerns grounding, not unlimited repetition. |
| O7 | Confirmed for three interfaces/phases | Support verified multi-line argumentless checkout, explicitly guaranteed unit rows and approval before cart mutation. Preserve successful single-line/lines-argument carts and reject unsupported quantity defaults. |
| O8 | Confirmed on demonstrated error paths | A local detail error must not reset all candidates and starve alternatives; a nonterminal order error must enter recovery rather than return the episode. Retain real global-event invalidation and idempotent transport handling. |
| O9 | Partial | Validate reply types, repair semantically invalid compilation once within limits, and keep local interpretation failures recoverable. One transient model call already has fallback; the headline's universal claim is false. Invalid source quotes must not be accepted to avoid repair. |
| O10 | Partial | Add bounded query-text refinement from actual request/observations. Dynamic cursor searches already exist, disproving the literal compile-time-only claim. Pagination is not the missing feature. |
| O11 | Partial | Keep uncertain-dispatch specialist suppression and cross-task availability. Revisit within-task signature granularity only with actual request/error scope evidence; do not assume 503 was free. |
| O12 | Confirmed | Normalize valid answer wrappers while preserving compound fields; bare/wrapped conditional replies must have identical safety behavior. A wrong extractor with a valid substring quote currently bypasses the wrapped guard. |
| O13 | Confirmed representation/scheduling gap | Wesley's actual P8.5 uses no invented phase field. The protocol cannot preserve its selection-dependent requirement, and the message runs before search. Add selection/cart/quote/approval dependencies and evidence-backed selected-product wording; preserve genuine pre-search duties. The earlier invented-field caveat applied to our independent fixture, not Wesley's. |
| O14 | Confirmed presentation issue | Replace internal line JSON with concise product/SKU/quantity/payable wording when flexible; retain exact fixed text and action binding. Increased real confusion is unmeasured. |
| O15 | Partial | Retain necessary freshness reads; improve bounded unresolved-preference retries and acquisition priority. Membership can eliminate an unknown-price rival. Specialist allocation is an experiment, not a proven gain. Reject a negated revision even when its positive substring is quoted. |

## Mixed: final disposition

M1, M3 and M4 remain demonstrated integration defects. Repair the reference-model
pin collision, definite-rejection billing classification and actor-versus-plan
quarantine in a separately identified mixed version. M2's non-OpenRouter
rejection remains required behavior and must not be removed.

The X3/X4, X5/X6/X9 and membership/approval integration defects remain on the
same control bytes. Ordinary free-text replies and scoped new/revised predicates
need recovery; booleans, exact confirmations and some structured authority paths
already work. Correct scope and evidence gaps must not be erased to force a
finish. Preserve the mixed architecture and implement its own behaviors rather
than copying either replacement's substantial private engine or prompts.

Before a later active mixed update, preserve the current artifact, child
registry and README as an immutable control snapshot with their original Git
paths/commit and hashes. Give the repaired implementation a new identity and
an explicit build target. Extend the preservation manifest/verifier to bind
that snapshot before changing the active path; do not bless modified control
bytes by replacing their expected hashes. Keep `mixed_adaptive.v1` unchanged
and retain exactly three active functional families. This review performs none
of that migration.

Repair is necessary before a fair default-harness strategy comparison or
deployment decision, since mixed currently aborts under the reference default.
It is not necessary to prohibit clearly labeled immutable-control experiments.
Its complete cart-stockout recovery has not been measured by our two-replacement
cart probe; include it in the later mixed-specific acceptance suite.

**Correction to our earlier X1 assessment:** the passing structured-shopper
case has no optimization objective or no-fit requirement. It proves membership
and a feasible purchase without a tool certificate, not a counterexample to
optimum/decline blockage. We withdraw that broader inference from `4a52b8a` and
correct the mixed decision record. The reported failing scope cases remain
reproduced; universality across ordinary interfaces remains unresolved by
these probes. The raw traces and settled repair scope are unchanged.

## Incorrect claims and recommendations not accepted

These factual overstatements must be corrected separately from the genuine
defects in the same findings. The linked assessments contain their source
locations and recorded counterexamples.

| Review claim | Verified correction | Repair that remains accepted |
| --- | --- | --- |
| S5: `global` is never defined in the extraction protocol. | The `single.request` protocol explicitly declares `global:boolean`. | Fix complete-scope payable no-fit and justified semantic coverage; do not silently weaken the objective. |
| S6: approval never names the item. | The joint membership/approval branch already names the title, ID/SKU, quantity and payable total. | Improve the ordinary flexible approval branch, refusal memory and counterquestion handling. |
| O9: one failed model call ends the episode. | A saved actual-entrypoint case recovers from one relation-call 503 through fallback and finishes. Other exhausted or malformed-response paths still fail. | Repair those demonstrated paths with bounded retries and typed validation. |
| O10: only compile-time searches ever run. | Actual observed continuation cursors append and execute new searches after compilation. | Add bounded query-text refinement; retain working pagination. |
| All three reviews: local `submitted:false` proves no earlier shared copy is live on another hotkey. | Local metadata cannot establish remote submission history. | Verify remote history separately before any deployment decision; retain independent implementations. |

Some proposals are rejected for a different reason: they would replace missing
evidence with assumptions or conflict with the required behavioral policy.

1. **Treat missing facts as facts.** An omitted currency is not the request unit,
   an omitted stock field is not availability, and a model cannot invent a
   one-unit cart guarantee. Source-backed interpretation is accepted; unsupported
   defaults are not.
2. **Relax global correctness to get a finish.** Finite BM25 observations admit
   unseen better or eligible products. Request-authorized observed scope is
   distinct from silently weakening cheapest/no-fit. The existing protocol
   explicitly includes `global:boolean`; the review's contrary assertion is false.
3. **Trust role labels because arguments validate.** A string-argument read can
   still be mislabeled as shopper messaging, and a buy can be mislabeled detail.
   Preserve effect/authority validation while fixing lexical false positives.
4. **Assume an unpriced 502/503 was free.** Dispatched inference may have been
   billed. The replacements' conservative specialist suppression follows the
   settled cost policy. Mixed's conflation of definite 429 rejection with that
   uncertainty is a different, confirmed defect.
5. **Treat No followed by fresh Yes as proof of consent bypass.** The latest
   unambiguous consent may change. The demonstrated defects are refusal-state
   recovery, unclear identity and pointless repeated prompting; a permanent
   automatic product blacklist would also overinterpret the shopper.
6. **Remove every extra selected-product read.** Our postapproval stockout case
   demonstrates why that refresh matters. Reuse requires an actual relevant
   validity/reservation guarantee, not an assumption that nothing changed.
7. **Infer remote history from local metadata.** `submitted:false` records local
   state, not actual remote hotkey versions. The remote state is unresolved here.
   Distinct source designs support independence; unpublished shingle percentages
   cannot establish server clearance. The official
   [code requirements](https://oroagents.com/docs/miners/code-requirements)
   require meaningful independent logic and assess code and prompts separately.

The frozen public request taxonomy does confirm 30 requests in US cents, 30
no-fit rules and nine cheapest objectives. Its own scope is
`public_qualifying_request_only_not_race`. Those counts do not prove actual
observation field shapes, current hidden-world capabilities, failure frequency,
or a measured score impact. Record-shape prevalence remains unmeasured.

## Cart-stockout decision

All cases below use actual generated entrypoints, real cart add/remove/read
actions in an in-memory synthetic world, exact quote lines, required approval
and hard constraints. An atomic order error does not create a successful order.

| Scenario | Single | Multi | Decision |
| --- | --- | --- | --- |
| No-event control | Buys a, 10 steps | Buys a, 12 steps | Retain positive controls. |
| Stockout on adding a | Removes a, buys b, 17 steps | Removes a, buys b, 20 steps | Existing complete replacement path works here; preserve it. |
| Quantity 2 falls to stock 1 | Buys two b, 17 steps | Buys two b, 20 steps | Preserve numeric quantity handling and replacement. |
| Stockout after approval | Attempts a; order rejected; unfinished, 10 steps | Refreshes, selects b, obtains fresh approval, finishes, 22 steps | Add single's approval-dependent final refresh and preserve multi's working path. |
| Stockout at atomic purchase | Order rejected; unfinished, 10 steps | Order rejected; unfinished, 12 steps | Add action-local terminal-error recovery in both. |
| No alternative after cart stockout | No purchase, unfinished, 7 steps | Declines, 9 steps | Reacquire invalidated coverage where the actual interface supports it; never infer no-fit from an incomplete sample. |

Future acceptance also includes exact SKU/component identity, combined shared-SKU
quantity shortages, before/after-cart approval phases, alternative price/seller
changes, zero remaining questions and missing removal/quote capabilities.
Those additional integrated cases are requirements, not claimed passing results
of these 12 traces. Preserve all budget/objective/quantity constraints during
replacement. No last read can guarantee availability after a later external
change; use only actual reservation/atomic guarantees and recover from a
definitive failed order without assuming success or safely repeatable mutation.

## Settled implementation order and acceptance

1. **Consent and requirement integrity:** O12/O15.5, S6–S9 and O4/O5/O9. Bind
   complete propositions, preserve negation and conditional/soft intent, scope
   pending records and refusal, validate types before state mutation, and
   re-evaluate affected listings after new conditions. Lexical suspicion should
   trigger bounded grounded repair, not silently veto harmless language or
   authorize unsupported consent.
2. **Recoverable actions and stock:** S4/S10/S13 and O8/O9, plus the stockout
   matrix. Distinguish transport ambiguity, definitive business errors and real
   global events; reconcile bindings once; retain unrelated viable evidence;
   refresh affected stock/cost/approval and recover or remain safely unresolved.
3. **Tool/cart/procedure capabilities:** S1–S3/S11 and O3/O7/O13/O14. Support
   actual one-unit/full-record/cart-only contracts, ordinary descriptions,
   human-readable schema-fitting questions and phase-correct duties. Keep
   terminal, shopper-authority and freshness negative controls.
4. **Feasibility and acquisition:** fix single's complete-scope payable no-fit,
   scoped coverage recovery and bounded query refinement. Improve deterministic
   observed-field question scheduling and exact finishing reserve. Do not
   change hard objectives or fabricate coverage. Measure call-saving ideas
   separately from correctness.
5. **Repaired mixed version:** preserve and identify the control first; fix
   configuration/routing and the applicable semantic/recovery defects inside
   mixed's own design. Retain the agreed OpenRouter-only three approved models,
   thinking OFF, actual cost accounting and bounded specialist attempts.
6. **Delivery validation:** turn demonstrated failures into desired-behavior
   regressions with positive/adversarial counterparts, rerun the full private
   suite on generated artifacts, verify frozen/control/source provenance and
   selected rebuilds, and keep every UTF-8 artifact strictly below 900,000 bytes.
   Local checks do not establish live performance equivalence or server admission.

The detailed assessments constrain these work packages. A confirmed observation
does not authorize an unsafe reviewer-proposed fix. The original reviews remain
available for Wesley to reconsider the explicit rebuttals and qualifications.
