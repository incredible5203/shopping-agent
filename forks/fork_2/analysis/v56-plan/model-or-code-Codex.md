# When a model and a programmed check disagree

December 19, 2026 in Berlin · [Coverage](README.md) · [Failure analysis](review-agent-v55-Codex.md) · [Decision](../../update-plan-agent-v56-Codex-2026-12-19.md)

The system needs a separate answer for each claim. A model can identify which sentence describes a gift, while a program can establish that the current bill exceeds a stated maximum. Neither answer establishes who has permission to pay. For each disputed claim, keep its subject, original words or store field, source, applicable condition, observation time and scope. Check it against independent evidence. If that evidence is absent, mark the claim unresolved. No confidence threshold can recover facts that neither side saw.

## 1. What the recorded models actually did

[The observer](recorded-Codex.py) reproduced the native v29 run for each of 74 prior paid histories. It then replayed the recorded answers on [v55](recorded-Codex.json) and [C](c-recorded-Codex.json). It stops before returning an answer to a changed request or store state. All 1,392 requests and 2,569 store actions matched in this subset. The two sources produced identical observed events. The 51 historical wins are inherited from those exact histories. They provide no new live score.

The first readable model brief and installed role each agreed with the store's canonical action for all 495 distinct observed episode-role pairs. This includes 46 observations under renamed contracts. The count excludes unobserved roles and the allowance tool. A role is easier to verify after a call. At decision time, use the model to propose the mapping and require name, schema, action and argument checks before an irreversible call.

| Model's proposed review | Internal verdict after reconciliation | Events | Interpretation |
|---|---|---:|---|
| Accept | True | 88 | No effective veto remained. Sixteen still had a missing-proof finding. |
| Accept | False | 4 | Listing evidence contradicted a requirement. The later result does not label the refused proposal. |
| Reject | False | 12 | Ten required proof. Two had a confirmed reason. |
| Reject | Unresolved | 5 | The objection could not establish a binding rejection. |

There are 109 review events across 74 histories. Repeated reviews and alternative products are possible. The internal verdict already consumes the model answer, so these are correlated decisions. Treating them as independent votes exaggerates certainty.

Only 52 last reviews referred to the same quantities and identifiers and immediately preceded payment. All 52 had affirmative model and internal results. Forty-two received a successful historical label. Five orders were incomplete, three missed the best option, one failed the request and one missed a need. These are final order labels. A bad result can arise from another obligation even when a particular product judgement was correct.

Nine linked orders still had a missing-proof finding. Five succeeded and four were incomplete. Blocking all nine could discard five successes. A correct replacement for those refusals is unknown. Of the 43 without a recorded conflict, six also failed. Disagreement frequency, model confidence and the absence of a code objection are all insufficient as correctness tests.

## 2. Controlled comparisons with independent answers

[The product experiment](review-Codex.py) supplies 112 fixed product situations per response mode. There are 40 eligible and 72 ineligible or unproven situations. Eligibility is defined by the fixture before the agent sees the review. The buyer accepts red as one of several colors, treats leather as genuine hide and requires a width with a known unit. Application-specific semantics can change those labels. The store is local. The model responses in the following table were deliberately injected, so this is a sensitivity test.

| Advice supplied to v55 | Correct actions /112 | Ineligible orders placed | Eligible orders missed |
|---|---:|---:|---:|
| No final reviewer | 68 | 36 | 8 |
| Always approve | 68 | 36 | 8 |
| Reject and name the exact requirement | 80 | 4 | 28 |
| Reject without a bound claim | 68 | 36 | 8 |
| Unreadable review | 68 | 36 | 8 |
| C with approval, absent review, unreadable review or unbound objection, each | 72 | 32 | 8 |
| C with the named objection | 80 | 4 | 28 |

The no-review control retains the already prepared item list. It measures the contribution of the final reviewer only. A named objection stops 32 formerly ineligible purchases and loses twenty formerly valid purchases. A direct, correctly keyed contradiction is stronger evidence than the vote. When the evidence is missing, simply forcing a negative vote redistributes error. A model-only constant yes would accept all 72 ineligible cases. A constant no would miss all 40 eligible cases. Those last two figures are consequences of the labels, not observed model accuracy.

### Where disagreement begins earlier

[The brief intervention](brief-Codex.py) holds the customer and proposed store actions constant and changes one model field before `agent_main` consumes it. [Results](brief-Codex.json) are identical on v55 and C.

| Reading intervention | Correct | Failure mechanism |
|---|---:|---|
| Unchanged reading | 40/40 | Twenty purchases and twenty justified abstentions. |
| Add one to the first requested quantity | 0/40 | Forty wrong quantities, 24 wrong charges and eight misses, with overlap. |
| Replace the first item name | 20/40 | The opening restriction can stop matching even though the shelf and proposed item are unchanged. |
| Omit the last line of a compound request | 0/16 | Sixteen wrong orders. The internal coverage check uses a shortened list. |
| Map comparison to the cart tool as well | 35/40 | Five prohibited writes. The unique-role protection cannot establish its scope. |
| Invent a low budget | 20/40 | All twenty otherwise valid purchases are lost. |

These are injected error consequences. The historical incidence of these errors is unknown. The most consequential issue is a shared input. Once the model drops a line, later code can verify every entry in the wrong list and still fail the actual request.

[An experimental recount](align-Codex.py) reads complete, simple quantity phrases from the customer's own words and requires a one-to-one name match. It leaves unsupported units, opaque names, changed requirements and unknown clauses alone. [The result](align-Codex.json) recovered twelve of the forty distorted quantities without changing another tested history. All twelve were single-line file or wedge requests. No compound order was recovered. Reading the first sentence alone would undo five correct later instructions among fifteen controls. The experiment is external to the miner and lacks complete correction, variant and bundle coverage. Keep it separate from C.

## 3. Decision procedure by function

The table gives the engineering policy for follow-up work. Only the exact latest negative evidence check is selected for v56. The other rows describe controls to preserve or experiments still required.

| Decision and existing functions | Model contribution | Program decision and disagreement rule |
|---|---|---|
| Request interpretation, `ask_brief`, `checked_brief`, `read_request` | Identify intent, names, preferences, recipients, references, exceptions and changes of mind. Return the relevant words for each claim. | Compare independent explicit quantities, totals and line counts against the entire request. A mismatch makes the disputed line unresolved. Re-read only that line if capacity permits. Never repair by assuming a missing product, replacing every number or choosing the first occurrence. |
| Tool roles, `role`, `ending_action`, `act` | Interpret unfamiliar descriptions and possible aliases. | Verify the role exists, its schema accepts the intended arguments and the invocation has a unique effect. A shared purchase and refusal tool needs an unambiguous discriminator. A tool name alone cannot authorize an edit. |
| Discovery, `absorb`, `adopt_labels`, `open_refs` | Propose search terms, likely categories, useful alternatives and semantic links. | Bind observations to the right product, variant and revision. Manage pages, deduplicate queries and retain enough steps for review. A low-confidence suggestion may justify a read. It does not justify a write. |
| Product meaning, `need_holds`, `review_requirement`, `review_problem` | Identify synonyms, intended use and what a claim refers to. Name the exact conflicting field and product. | Verify current values, units, signs and ownership. An explicit contradiction can veto a positive vote. A claim about packaging cannot refute material. An older or unbound objection cannot disqualify another line. Missing or conflicting evidence calls for a targeted read if possible. |
| Pack, quantity and selection, `assignments_fit`, `proven_candidates`, `review_objective` | Suggest substitutes and explain qualitative tradeoffs allowed by the user. | Enforce per-line coverage, shared stock, quantity per recipient, known conversion, fee-inclusive cost and the specified objective. Reject an unproved cheaper alternative. Do not silently substitute an unrequested variant. |
| Dialogue, `fit_ask`, `check_heard`, `note_reply` | Interpret free text, partial answers, references and alternative preferences. | Track source, delivery, subject, answered fields, edit and payment scope and remaining contacts. A seller quote, example, thanks or unrelated color answer does not establish a waiver. Route an ambiguous consequential answer to confirmation if a contact is available. |
| Cart and payment, `current_view`, `gate`, `spending_hold`, `approval_context`, `purchase_hold` | Propose the next action and identify possible discrepancies. | Independently require the correct basket, final payable amount, currency, applicable limits, stock and authorization for this revision. A valid price does not resolve a product or consent dispute. Fail closed on an unresolved mandatory condition. Preserve legal read-only recovery. |
| Recovery and termination, `carry_out`, `turns`, `decline_now` | Suggest a meaningful next observation or concise reason. | Verify that a retry could change the decision and that it fits remaining calls, spend, contacts and duties. Recheck a changed bill or line. Avoid a repeat on an unchanged denial. Never report that no suitable product exists merely because payment was reserved. |

## 4. Handling different race formats

For a single straightforward line, verify its exact quantity, property and amount before spending another call. For mixed inventory, isolate evidence by product and owner even when attributes have identical names. For a multi-line order, resolve shared stock, recipient, total and approval after each change. A one-line task may still require several notices. Reserve calls for those duties before extra semantic review. When a role is renamed, favor discovery by meaning with schema validation. When a model is unavailable, the remaining code can complete only the cases with enough evidence to satisfy every mandatory condition.

For future trials classify each claim as supported, contradicted or unresolved by an independent source. Record the first disagreement, subsequent action and cost. Evaluate two-sided errors separately for each world. A proposed switch from one decision maker to another must preserve past wins, improve a separately labelled disagreement and survive a changed bill, missing line, altered reply, absent model and fresh inventory. The current evidence cannot support a universal model-versus-code weighting.
