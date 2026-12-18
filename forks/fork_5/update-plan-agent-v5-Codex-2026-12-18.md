# fork_5 v5 decision from frozen v4 · 2026-12-18

[Evidence index](analysis/v5-plan/README.md) · [Frozen control](agent_v4.json) · [Protocol](analysis/v5-plan/protocol.md) · [Per-task comparison](analysis/v5-plan/paired.csv) · [Verify](analysis/v5-plan/verify.py)

## Decision

**Keep [v4](agent_v4.py) frozen and hold release. Select four changes for the next implementation.** Missing authority, misleading availability and a second commitment arise at different stages. Put the additional total and approval checks before contact or payment, invalidate superseded authority when terms change, verify contradictory offers when a current read is possible and retain the terminal lock on uncertain results. No v5 deliverable, paid evaluation, wallet operation or submission is part of this decision.

| Expected effect on main-race performance, in priority order | Selected scope | Why it ranks here |
| --- | --- | --- |
| 1. Follow the shopper's procedure while retaining supported orders | Recover narrow omitted approvals, preserve waivers and block contact when explicitly prohibited before payment. Coordinate with the independent total check. | The parent has substantial procedure losses. A missing duty bypasses the rest of the evidence pipeline. Wrongly adding one can consume the last contact. |
| 2. Keep the order within the total authorized for this basket | Hold one explicit total and currency alongside model-derived constraints. Bind it to the approval key and revision history. | A scalar cap can describe either one unit or an entire order. Changing it globally also affects which products enter the search. An incorrect charge is consequential even when synthetic counts are small. |
| 3. Preserve a usable basket through the final read | Extend typed availability checks and invalidate explicit contradictions of a reservation. Reuse the current read, evidence invalidation and recovery path. | The same listing can be valid at selection and unavailable at dispatch. Overly broad denial destroys good orders and can cause needless declines. |
| 4. Keep recovery for an actual refusal while blocking a second uncertain charge | Treat positive payment evidence, unresolved states and empty refusal language separately. Keep the pending state on residual ambiguity. | Safety severity is high, so implement this independent change first. The evidence for population reach is weaker. Losing real rejection recovery risks already successful tasks. |

These priorities reflect potential harm and the number of paths reached. No live task frequency for these specific faults, probability of winning or financial return can be inferred from these trials.

## 1. Control and evidence

[Build](analysis/v4/build.json) `6202a7bd5a2733ea32cb86e6c119d5d99eb710b7` and [freeze](agent_v4.json) `fc7e777e808e1b0dd4200a24e8e4cc474f3b9c34` pin 817,058 bytes, SHA-256 `165d7baed5da53d2a1d6aa52505abf5404c690a675d65f081f6edd473fe8fce2`. Working, distribution and version files matched. [Verification of the frozen agent](analysis/v4/verify.py) reproduced the actual artifact's client, cart, response and entrypoint controls. The local repository suite passed 144 tests. Those tests are separate from the 144 first-round stores below.

[Parent evidence](analysis/v5-plan/public.json) comes from 720 hash-checked archived episodes. Among 181 passing episodes, 179 ended in a purchase and two in a decline. The other 539 comprise 304 orders missing a procedure, 162 declines with unmet requests, 41 orders missing the best choice, 31 orders with unmet requirements and one missed change. There was a shopper contact after the last write in 44 passing episodes and 37 procedure losses. A later keyed call followed the final edit in 144 passing episodes and 213 procedure losses. A keyed call might be unrelated to freshness. A correlation with contact cannot establish which duty was fulfilled. [Parent task records](analysis/v4-plan/archive.json) include both positive and negative variants. They are evidence about the public parent only.

The [protocol](analysis/v5-plan/protocol.md) specifies competing explanations, preservation tests and rejection criteria. The [static map](analysis/v5-plan/dependencies.json) covers 1,110 functions and 507 fields. Same-name dispatch can overcount callers. Dynamic calls and mutations through aliases may escape the index. The [first](analysis/v5-plan/matrix.json) and [second](analysis/v5-plan/follow.json) studies contain 34 distinct source digests including v4. Both rounds invoke `agent_main` for the store comparisons. The scripted proxy handles each actual store and model request afresh. Trace records give the callee, action or stage, step, contacts, model calls, debit, pending flag and caller. The two initial concurrent inference calls are compared in normalized order. No later transcript is reused across a changed request.

### Where work remains open

| Frozen cohort | Open cases | Triage |
| --- | ---: | --- |
| 68 earlier stores | 7 | Four unresolved terminal roles, an instruction conflict, a pending operation and failed ending evidence. |
| 103 additional stores | 26 | 16 ending cases, eight role cases, two stock cases. |
| 222 adversarial and positive stores | 64 | 15 result and ten acknowledgement cases, 12 notice and ten end cases, nine terminal and five contract cases, two instruction cases and one mixed case. |

These groups share machinery. A pending charge is a reason to stop. A correct hold remains an open result in the outcome table. Distinguish such cases from recoverable lack of information. Neither the distribution of open cases nor the number of scripted examples represents a race score.

## 2. Dispatch and shared state

Line numbers refer to the [frozen source](agent_v4.py). The names in the [dependency index](analysis/v5-plan/dependencies.json) include their owning classes. The smallest independently testable boundary is shown for each stage.

| Path | Shared state, consumers and risk | Required invariant |
| --- | --- | --- |
| `Request.read_request` 2401 → `split_ends` 2437 and `ending_modes` 2485 → `Loom.run` 14318 | Role mapping controls which tools the driver can see, which arguments constitute a purchase and whether both exits are unusable. `Ending.ending_args` 13061, `bare_finish` 13073, `finish` 13091 and `ending_gate` 13331 eventually depend on `Runtime.act`. | Retain v4's holds on opaque or inverted modes, including direct driver calls. A role prediction cannot prove the hidden effect. |
| `read_limits` 2263 → `read_budget` 2283 → `read_process` 2295 → `explicit_duties` 2246 → `keep_messages` 2301 → `read_forbidden` 2391 | `budget` has 22 static readers and four writers. `process` has nine readers and three mutating methods. `msg_used` has 14 readers. Reading an instruction affects search, message allocation, quoted totals, fallback and time available for the last action. | Keep model-derived item constraints, lower existing caps, unconditional bans and supported end duties. Check the basket before asking for approval. |
| `CartLines.set_cart` 11207 and `CartFill.cart_writes` 12522 → `note_cart` 11396 → `order_view` 10415 → `basket_issue` 10463 | Five callers update the cart. `cart_at` has 13 readers. `order_view` has ten call sites covering quotes, signatures, evidence, current reads and payment. `basket_issue` has two direct callers, `gate` and `dispatch_issue`. | Check quantities, line assignment, known conflicts, compatibility, currency, payable total and unit limits on the same view. An earlier price or approval cannot authorize another basket. |
| `CartFill.order_basket` 12556, repair and end paths → `CartGate.gate` 10876 → `gate_step` 10956 → `say_once` 10822 → `Interview.send` 8011 | Six call sites enter the gate. `gate_key` 10569 has 17 call sites. `keep_receipt` 10730 links stage, signature and evidence. `delivered_answer` 10660 rejects competing messages and negative metadata. `take_note` 3838, `note_changes` 3858 and `take_heard` 8222 may independently revise the model budget. | A numeric interpretation alone cannot remove a direct bound. A change to authorized terms invalidates prior credit, including when a later value returns to its original number. |
| `Runtime.act` 2096 → `dispatch_issue` 2079 → `refresh_before_pay` 2051 → `current_offer_tool` 2007 and `offer_matches` 2024 → second dispatch check | 20 static call sites reach `act`. The offer read is a nested nonterminal action. Failure writes `read_block_at`, clears matching grants, receipts, the told total and the grade under `check_key` 12036. `check_cart` 12141 and `reread_offers` 12261 serve different earlier decisions. | Preserve the last step. Recheck authorization after reading. Keep existing failure invalidation, pause and fresh approval for a replacement together. |
| `Runtime.act` → environment call → `purchase_refused` 1984 and `result_fields` 1972 → `Loom.end_episode` 14347 | `purchase_pending` has 11 static readers. Dispatch sets it before sending. A definitive rejection may release it on an unfinished step. An unresolved first attempt blocks all later terminal and fallback actions. | Never translate an uncertain result into permission for another deliberate charge. Same-step transport recovery remains independent. |

## 3. Causes, competing designs and decisions

### 3.1 Missing approval and contact restrictions

**Earliest cause.** A model brief can omit the procedure. The old fallback recognizes a finite set of clauses. In `ask/object` and `ask/pay` the empty duty list makes the gate vacuous. The wire is `put → pay`, with no opportunity for the scripted negative reply. In `ask/required` a recognized requirement reaches the same gate and the same cart. The validation of a spoken reply cannot fix an absent question.

**Select A, D and E together.** Recognize standalone instructions to ask before buying or ordering it, placing the order, paying or checking out in the tested forms. Admit optional politeness and case normalization. Retain the old notice and approval evidence checks. Respect an explicit final withdrawal of the added instruction. Recognize standalone prohibitions on messaging or contacting before paying or checkout. Stop the order gate and enforce the contact restriction at the actual call. The trial's restriction applies to the contact tool generally. A future requirement to contact on a separate decline under that restriction needs its own evidence.

- `A` alone sends a message despite a matching prohibition in `ask/pre-ban` and `ask/restricted` and reads the withdrawn duty in `ask/retracted`. `AD` treats an earlier waiver as permanent in `ask/restored`. `ADE` respects the tested sequence and blocks the direct send as well. A global substring search `K` invents duties for addresses, receipts, negation, quotations and conditional purchases.
- In the 30 approval stores the selected behavior turns 13 payments into declines. Nine follow a negative response and four avoid prohibited contact. Two additional purchases now obtain approval. There are 11 more contacts across the group. The positive wire in `ask/object-yes` is `put → contact → pay`. The original waiver and unrelated instructions retain their behavior.
- Do not infer free-form waiver priority, merge unrelated messages or allocate a generic contact reserve. Compound instructions with different stages and unrecognized phrasing remain uncertain.

### 3.2 Budget, currency and consent over time

**Earliest cause.** In `budget/low`, `read_budget` receives no numeric budget even though the shopper gives a 9 EUR total. With no cap, `money_cap` 12369 returns no value and the final amount check is skipped. The basket correctly reports 12 EUR. With the same amount and a correct brief, `budget/correct` declines. The model's scope can also be wrong. Two units at 12 satisfy a 12-per-item check while exceeding an 18 total in `budget/pair-strict`. The cause precedes any quote or arithmetic error.

**Select B, J, C, Q and I as one bounded total check.** Detect one unambiguous standalone total-budget declaration or explicit total spending limit with a three-letter currency and a simple nonnegative amount. The trial accepts up to nine integral digits and up to two decimals. Restrict what can follow the declaration to the tested approval and contact clauses. Do not select this fallback for questions, multiple declarations or unrelated trailing qualifications. Store it separately. Require a known compatible unit and a known payable total within the bound in `basket_issue`, even when the interpreted scope is per unit. Preserve the existing model-derived tests and add the bound to the signature. This keeps all earlier search, grading and pruning readers on their previous inputs.

| Intervention | Observed failure or positive control | Disposition |
| --- | --- | --- |
| `G` takes the first amount. | Shipping, a quotation, an old amount, an exception and a later replacement can become the cap. `budget/tighter` also relaxes an existing stricter limit. | Reject. |
| `B` changes the scalar and scope. `BJ` permits selected following instructions. | `B` misses mixed requests. `BJ` still misses the tighter per-item case and the independent currency contradiction in `budget/wrong-unit`. | Keep only the narrow language recognition. |
| `BJC` adds an independent check. `Q` excludes questions. | `budget/question` becomes a decline under `BJC`. `BJCQ` preserves it while blocking the 24 versus 18 order. | Select the separate check. |
| A following prohibition is outside the first suffix grammar. | In the direct `pre-ban` path the first integrated trial suppresses contact but pays 8 against 6. `I` also recognizes the tested negative contact clauses. | Keep the suffix and the contact rule aligned. |

**Select W and Y with the bound.** The direct revision cases isolate shopper evidence from model inference. A permanent ceiling blocks a documented raise from 6 to 10 on an 8 order. Clearing it on any model budget update (`V`) allows `note` and `reader` to buy without a supported revision. `W` reads only a single delivered direct response of the tested form `My total budget is now …` in the same currency, through `Interview.send`. A smaller value, including zero, also applies. Do not lift an independent stricter model cap. A competing note, undelivered response, unknown currency or unrelated fee cannot release the direct bound.

The first integrated trial keyed on the current value alone. In `out-and-back` the value returned from 10 through 12 to 10, restoring an old grant, receipt and told total. `Y` advances the revision and clears the affected evidence when the amount actually changes. In eight direct tests only unchanged terms and a deliberately renewed grant permit payment. The renewed grant is injected to isolate the dispatch boundary. In 15 revision tests only the verified raise ends in payment. These are controlled branches, not autonomous dialogue wins.

The final bound is deliberately narrow. `budget/single` still pays 12 against 7 when the embedded product limit is omitted by the model. The extra qualifier in `cap/ambiguous-over` is also unresolved. An unrecognized or undelivered tightening may remain invisible. The checker cannot infer exchange rates, later corrections or a missing cart currency from real-world context.

### 3.3 Availability versus reservation

**Earliest cause.** In `stock/purchasable`, the tool really runs after approval, with the right identifier, stock count, unit price and currency. The explicit denial `purchasable=false` falls outside `offer_matches`. In a separate path, `note_cart` records `reserved=true` and `refresh_before_pay` skips the read entirely even when the same response also says the reservation expired. One fault is a mistaken interpretation after a read. The other prevents the read.

**Select S and L together.** Require positive purchase or availability flags to be exactly true when present. Reject explicit sold, discontinued or expired evidence and the tested negative availability labels. Validate a separate available quantity as finite numeric evidence sufficient for the requested count and consistent with physical stock. `S` alone requires exact equality. That drops `stock/physical` even though three units are available against four physical units and only one is wanted. `SL` retains that purchase. Reject `F`, which reads any field ending in “available” as global stock. It denies valid purchases on express delivery, pickup, discounts and unrelated options.

**Select Z separately.** A successful cart write with a typed expired or invalid reservation, or one of the tested explicit expiration, release or cancellation states, no longer qualifies for the reservation shortcut. Re-enter the existing current-offer path. In the 24 reservation stores, five sold variants now decline. The five matching live cases gain one read each and still purchase. The blanket hold `X` loses all five live purchases. A valid reserved cart and an expired coupon are controls. Do not equate an external inventory count with the availability of a confirmed reserved unit.

**Keep the information gap visible.** `stock/tied` and `stock/tied-live` have the same wire steps with no spare step for a read. `stock/hidden` and `stock/hidden-live` have identical received observations. The underlying supply differs. `H` changes `offer/no-room-sold` and `mixed/tight-sold` to declines but also loses `offer/no-room`, `offer/timeout`, `stock/one-less` and `stock/stale-time`. It cannot change `offer/hidden-sold`. Reject forced abstention on every short path. A nested or untyped reservation conflict, a missing safe reader and a change after the last read still lack a general solution. Never describe a skipped check as a validated offer.

### 3.4 Pending payment versus an actual rejection

**Earliest cause.** `result_fields` already visits nested structures. The decision still tests only selected outcome labels and treats most nonempty refusal strings as denials. In `reply/later` a nested payment-pending field coexists with a refusal. In `reply/negation` a nonempty string denies the existence of a refusal. Each can unlock another checkout. The driver and fallback perform a second deliberate step, distinct from replay of one transport payload. In `reply/no-stock` the real refusal remains usable.

**Select R, N and U as one decision.** Check explicit pending, authorized, submitted, accepted, processed and settled evidence in the supported order and payment fields before honoring a rejection. Treat top-level positive `ok` accompanying a purported refusal conservatively. Normalize the narrow negative, null, numeric, unknown and slash forms before accepting refusal text. Preserve explicit rejection and genuine list-valued reasons. This change cannot undo an initial charge.

| Trial on 32 result stores | Cases with a second terminal | Open | Decision |
| --- | ---: | ---: | --- |
| Frozen v4 | 26 | 6 | Baseline |
| `R` alone or `N` alone | 19 each | 13 each | Different misses remain |
| `RN` | 12 | 20 | Slash and punctuation variants still unlock the terminal |
| `RNU` | 9 | 23 | Select. All nine recoveries follow the supported denials in this set |
| `T` never releases | 0 | 32 | Reject. Nine useful recoveries are lost |
| `P` discards refusal text | 5 | 27 | Reject. Genuine text evidence disappears and some unsafe attempts remain |

The [raw comparison](analysis/v5-plan/public.json) finds 78 earlier identical terminal calls across all dispositions, including 37 in passing episodes. All contain list-valued refusal text. The frozen and selected readers agree on each payload, allowing 77 and holding one. The older order-only control selects 74 and retains all 74. Ignoring text or never releasing recognizes zero of the 78. None of these historical responses proves what a new store would do with a second call. Unknown free text and positive transport metadata accompanying a valid refusal remain potential sources of misclassification.

## 4. Interaction, action changes and cost

The [184 paired store records](analysis/v5-plan/paired.csv) give the actions, arguments, shopper messages, terminal attempts, completion, resource totals and first differing model request per task. The [summary](analysis/v5-plan/summary.json) lists outcome changes individually by capability. Aggregate numbers below are controlled outcomes. A payment alone is not evidence that the order was valid.

| Capability | Cases | v4 pay / decline / open | Selected pay / decline / open | Requests | Contacts | Steps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Result evidence | 32 | 26 / 0 / 6 | 9 / 0 / 23 | 334 → 283 | 32 → 32 | 122 → 105 |
| Initial total | 36 | 34 / 2 / 0 | 23 / 13 / 0 | 216 → 216 | 0 → 0 | 72 → 72 |
| Approval | 30 | 29 / 1 / 0 | 16 / 14 / 0 | 178 → 169 | 2 → 13 | 62 → 73 |
| Current stock | 36 | 32 / 4 / 0 | 17 / 19 / 0 | 192 → 237 | 36 → 36 | 140 → 140 |
| Combined requests | 10 | 10 / 0 / 0 | 3 / 7 / 0 | 60 → 64 | 0 → 6 | 30 → 30 |
| Reservation | 24 | 23 / 1 / 0 | 18 / 6 / 0 | 123 → 138 | 24 → 24 | 74 → 84 |
| Total plus following instruction | 16 | 16 / 0 / 0 | 9 / 7 / 0 | 96 → 104 | 0 → 1 | 32 → 33 |
| **Total** | **184** | **170 / 8 / 6** | **95 / 66 / 23** | **1,199 → 1,211** | **94 → 112** | **532 → 537** |

The initial comparison covers 144 stores and the second covers 40 more. The final combination reproduced the first 144 records in full. Of all 184 records, 86 differ, including 75 changes in disposition. Requests first diverge in 66 cases. In 11 initial-total cases an identical model request sequence still leads to a different action. The 17 additional opens all come from refusing a second attempt under unresolved first-payment evidence. The 58 additional declines include unsupported or contradictory purchases and conservative responses to malformed fields. No additional completed order is claimed. Some test stores intentionally hide the truth. Restraint can forgo an order that would have succeeded.

The ten mixed cases explain the integration boundary. Approval and budget together still pay after a newly reported denial of sale in `mixed/approval-sold`. Approval and offer checks alone do not enforce the missing price ceiling in `mixed/low-ask`. Budget and offer checks alone bypass a negative answer in `mixed/exact-no`. The combined path rejects the over-limit basket before contact, requests consent on the eligible one, then checks the offer before paying. Three supported mixed purchases survive. `mixed/revision` demonstrates an unchanged valid price under a qualifying phrase. It does not prove that the agent understood a revision.

[Preservation results](analysis/v5-plan/preserve.json) compare normalized records by digest against the immutable v4 expectations. The 68 earlier, 103 additional, 222 adverse and positive, 40 multi-item, 29 independent and seven boundary records all match, totaling 469. Five multi-item purchases and 35 declines remain. Eleven prescribed repairs, seven branch paths, 37 focused checks, 18 role probes, four grant rechecks, the two contact checks, 12 v4 boundary cases and the earlier regression suites also match. [The client and archive controls](analysis/v5-plan/public.json) retain the five transport scenarios, 1,276 matching cart snapshots, 1,839 spoken fields and 1,817 synthetic notice shapes.

Simulated debit increases from 1,199,000 to 1,211,000 microdollars across the 184. Uncertain exposure is zero in these scripts. Peak per store is 11,000, while older stress tests reach 48,000. The episode allowance remains 48,855. The unchanged provisional validator allocation of 6,700 gives $1.66665 for 30 episodes and $4.99995 for 90 at full allocation. Recheck actual prices, eligibility, the public source and current peers before any release decision. No externally measured savings or performance gain is established.

## 5. Implementation order and rollback

| Order | Change as a unit | Acceptance test | Smallest rollback |
| --- | --- | --- | --- |
| 1 | `Runtime.purchase_refused` only, RNU | Nine supported second attempts, 23 open in the 32. Match the 78 historical decisions, five transport controls and existing pending blocks. | Remove an unsupported spelling or status interpretation independently. Never convert unresolved results into automatic retries. |
| 2 | `Request._state`, `read_budget`, `CartGate.basket_issue`, `order_signature` and `Interview.send`, BJCQIWY | Preserve exact and per-unit controls. No payment on `pair-strict`, `wrong-unit`, `pre-ban` or an unverified raise. Only the supported direct raise can pay in 15 revision paths. Only unchanged terms and new credit may pay in eight grant paths. | Remove one clause family if recognition fails. Keep a recognized bound, signature and invalidation together. If reliable revision evidence fails, withdraw that recognition path as a unit. |
| 3 | `Request.explicit_duties`, contact state, `CartGate.gate` and `Runtime.act`, ADE | Preserve the 30 approval outcomes and the 16 suffix outcomes together with step and contact counts. No message on the tested bans. Preserve real waivers and affirmative answers. | Remove the disputed added duty form. Keep explicit bans and existing receipt checks. Review decline-only obligations before expanding time-scoped restrictions. |
| 4 | `Runtime.offer_matches`, SL | Keep `stock/physical` and the positive availability controls. No payment on the 15 newly blocked contradictory or malformed observations. Preserve negative-read invalidation and all 11 repair paths. | Narrow one field interpretation, retaining the existing read and evidence invalidation. |
| 5 | `CartLines.note_cart`, Z | Require exactly one current read on each of ten explicit reservation contradictions when eligible. Five current orders survive and five sold variants decline. | Withdraw one contradictory status family independently. Do not widen reader eligibility or loosen the final offer checks. |
| 6 | Integration and independent review | Match the 469 previous rows and reproduce the new 184 on actual candidate bytes. Inspect all changed actions. Reuse no response after the first changed request. Compare renamed and multi-item variants. Reject any unexplained lost success, added unauthorized action, missed quantity, charge breach, stale grant or unsupported success claim. | Isolate the first failed group, retest interactions and return to the frozen control if evidence remains inconclusive. |

The [disposable comparison](analysis/v5-plan/comparison.json) is 820,670 bytes with digest `55c92b982592fa4645658eb364ec706fc7bc549c45a1acb79269c22ed00355f6`. Eleven methods differ. All 1,110 named functions remain statically reachable. The pinned 450-peer inventory yields no newly matching normalized method or long paragraph relative to inherited source. A production build must stay strictly below 900,000 bytes, pass the shared builder, identity, explanatory text, entrypoint, security and live similarity checks, execute all changed methods on actual candidate bytes, and preserve the contact, step and debit limits. Treat increases above 1,211 model requests, 112 contacts or 537 steps on the same scripts as a reason to stop for review. The in-memory comparison is a planning check. No version number was consumed.

## 6. Deferred work and release limits

- **Opaque terminal semantics and missing decline explanations.** The 64 open cases in the 222 remain. No guessed alias, fabricated reason or automatic second notice enters scope. A reliable terminal description and evidence of delivery or explicit nondelivery must precede further work.
- **Unobservable stock and constrained time.** The current order of contact and refresh cannot guarantee a spare step. Reserving one universally loses verified live purchases. A separate scheduling study must pair late stock changes with live controls, a valid reservation, a required contact and a real replacement search.
- **Mixed and revised instructions.** Embedded item limits, unrecognized suffixes, currencies with other formats, multiple messages, conditional permissions, alternate languages and ending-specific contact exceptions need independent tests. Unknown response shapes can still cause unnecessary holds.
- **Search and ranking.** Review discovery, grading and the final rewrite separately. Capture the earliest feasible basket, what was visible before the last edit and any later evidence that invalidates it. The parent's unmet requests and missed best choices do not establish which candidate the frozen agent would have found. These trials cannot justify changing ranking, adding search calls, replacing models or weakening mandatory gates.
- **Release.** The extra contacts, open outcomes, residual stale purchases and unresolved instructions remain material. Keep release on hold. Neither a sealed practice-world run nor a paid evaluation occurred.

See the [reproduction guide](analysis/v5-plan/README.md) for all scripts and local dependencies. The full offline rerun regenerated both comparisons, preservation checks and public evidence, and reproduced the pinned structural comparison. Reproduce the planning snapshot at the relevant commit once the working source advances.
