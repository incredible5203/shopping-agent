# fork_5 v30 decision after freezing v29 · 19 December 2026

**Select A → B → R → N → U → F → G → Z → S → H.** Let short, verifiable searches finish, use the same reserve when recovering an interrupted read, correct a narrow budget conflict and distinguish page charges from separate services. H is required. The preliminary combination loses 32 authorized purchases outside the main panel. The selected candidate has been exercised in memory. [v29](agent_v29.json) remains the physical release.

## What v29 fixed and where it fails

The [v29 decision](update-plan-agent-v29-Codex-2026-12-19.md) was implemented at `b25014946081ee020b9438999077743ebebbba3f`. The [build checks](analysis/v29/README.md) were committed at `9c8ca33622526d60548447f17997436ec2837747`. The freezer recorded repository HEAD `7baeb4073a03bcb0532b525c424843bf3fefccc3` after a concurrent change on another line. The unchanged fork files were verified against that commit. Freeze `307eca46528e0755f549706c4e971c639265c54d` preserves 899,705 bytes with SHA-256 `40b3548046f1b2076a347be857a22a3ff4f8c3aaf0c13011673a36928f3f142b`. The working file and distribution each match 144 groups. The separate repository suite passed 144 tests. There was no paid evaluation or submission.

In its original 752 cases, v29 raised correct orders from 216 to 360, reduced wrong orders from 168 to 100 and prevented 96 unauthorized charges. Yet 152 orders lacked complete comparisons. Eight misleading contacts remained. Billing requests rose from 2,784 to 4,688. The [new protocol](analysis/v30-plan/protocol.md) tests adjacent action limits, the approval amount, interrupted cursors, budget disagreement, other fee contracts and the cost of stopping a delayed recovery.

| Axis | Coverage and limits |
| --- | --- |
| Qualification and race | [Jasmine v14](../../notes/submissions/fork5-v14-ridge-hot1-2026-12-18/README.md) qualified at 52/60. In [race 58](update-plan-agent-v19-after-race58-Codex-2026-12-19.md) the main result was 0/180 with no published terminal action. Two worlds had no published action across 120 attempts. Electronics had 34 nonempty carts. In [v10 paid simulation](README.md#v10-paid-simulation--2026-12-18) 167 unpaid carts among 261 false refusals would have passed if bought. Published omissions do not identify the cause. Neither historical result measures v29. |
| Single and mixed runs | [21 worlds and 1,260 histories](analysis/v20-plan/worlds20.json) motivate repeated, reversed, alternating and uneven schedules. Each arm compares 16 isolated episodes with [73 reused-module episodes](analysis/v30-plan/data/ABRNUFGZSH/order30.json.xz). The store, item class, assignment and procedure can change within a run. State isolation is tested with fixed clocks. |
| Inventory, request and procedure | [New stores](analysis/v30-plan/stores30.py) pair clamps with handsaws and tea strainers with coffee filters. Billing uses sketchbooks and markers, tripods and lenses. Stockout cases use rugs and headphones with reversed recommendations. Cross one and two lines, homogeneous and mixed shelves, earliest possible ending, additional steps, approval, rejection, cancellation, hidden price and missing or stale results. Earlier panels retain variants, packs, shared units, linked parts, seller, origin, revised answers and uncertain payments. |
| Trial design | The [9,278 paired rows](analysis/v30-plan/coverage.csv) across 74 panels include 896 new cases and 8,382 inherited cases. The [18,368 alternative comparisons](analysis/v30-plan/arms.csv) include isolated and combined operations and deliberately broader controls. They overlap. Additional controls cover 48 separate services, 80 interrupted approvals and the prior 48 approval limits. Cases execute from the public entrypoint. The scripted model uses each arm's own state after divergence. The independent catalogue, contact, debit and order oracle remain in the harness. |

## Results across formats

Each cell compares v29 with the selected trial. A correct purchase requires the actual order and duties to match. A justified hold requires a declared reason for withholding payment and the required buyer contact when applicable. It cannot establish the agent's internal explanation. Unauthorized charges are classified before later order quality. A miss can be an appropriate refusal of an unsafe opportunity.

| [New decision sheet](analysis/v30-plan/decisions.csv) | Cases | Correct | Wrong | Unauthorized | Held | Missed | Model requests | Actions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Short opening | 192 | 8 → 104 | 0 → 0 | 0 → 0 | 0 → 16 | 184 → 72 | 6,992 → 1,948 | 220 → 700 |
| Interrupted opening | 192 | 0 → 56 | 16 → 16 | 0 → 0 | 0 → 32 | 176 → 88 | 3,640 → 1,772 | 408 → 852 |
| Approval | 192 | 8 → 48 | 16 → 16 | 0 → 0 | 0 → 32 | 168 → 96 | 6,516 → 4,140 | 456 → 884 |
| Page charges | 192 | 48 → 64 | 0 → 0 | 112 → 0 | 0 → 0 | 32 → 128 | 2,516 → 2,120 | 1,192 → 856 |
| Budget and substitution | 80 | 12 → 36 | 4 → 0 | 0 → 0 | 40 → 44 | 24 → 0 | 2,800 → 2,200 | 720 → 720 |
| Delayed authorized read | 48 | 48 → 48 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 | 800 → 800 | 480 → 480 |
| All six | 896 | 124 → 356 | 36 → 32 | 112 → 0 | 40 → 124 | 584 → 384 | 23,264 → 12,980 | 3,476 → 4,492 |

The trial keeps 124 correct orders and 40 holds, recovers 232 missed orders, and turns 80 misses and four wrong purchases into justified holds. All 112 charges prevented become uncompleted orders. The one-line and two-line slices each gain 48 correct short orders, 28 interrupted orders, 20 approvals and eight zero-price continuations. Each retains 16 wrong orders and avoids 56 unauthorized charges. After deduplication by the paired evidence histories there are 596 combinations, with 90 → 232 correct, 26 → 24 wrong and 84 → 0 unauthorized. The cases still share designs and cannot predict a race success rate.

**Resource tradeoff.** Cases with at least 40 model requests fall from 176 to 84 and those without search from 240 to 72. Store actions increase by 1,016. Messages rise from 32 to 176. The 144 added contacts are required, backed by a complete comparison and checked against the exact amount. The original 24 misleading contacts remain. Unpaid carts rise from 72 to 132. The latter consist of 80 buyer refusals or cancellations, 44 budget holds and eight misses with an inaccurate quote. An automatic payment of every unpaid cart would violate real constraints. Peak simulated model spend remains 0.041 under a 0.048855 limit. Live timing and prices are unmeasured.

| Earlier tests | Correct | Wrong | Held | Missed | Requests | Incomplete comparison purchases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [752 v29 cases](analysis/v30-plan/previous.csv) | 360 → 400 | 100 → 100 | 20 → 36 | 272 → 216 | 10,536 → 7,460 | 152 → 152 |
| [608 v28 cases](analysis/v30-plan/earlier.csv) | 344 → 352 | 24 → 24 | 16 → 16 | 224 → 216 | 9,380 → 8,360 | 56 → 56 |

In the 752 cases the gains come from 16 short orders, eight interrupted orders, eight zero-price reads and eight conflicting units. The new 16 holds follow buyer decisions. Eight older approval orders recover on the 608 rows. In other groups reserve gains two purchases, and consent gains two purchases and six holds. The [summary](analysis/v30-plan/summary.json) retains differences in schedules and traces separately. Repeated observations of an improvement do not create additional independent successes.

## Mechanisms, implementation decisions and rollback

[Static dependencies](analysis/v30-plan/dependencies.json.xz) cover 1,133 functions and 528 fields. The [function map](analysis/v30-plan/methods.csv) gives incoming calls, callees, reads, writes and mutations for the seven changed methods. [Entrypoint paths](analysis/v30-plan/data/ABRNUFGZSH/paths30.json.xz) distinguish executed calls from possible ones. [50 instrumented episodes](analysis/v30-plan/evidence.json.xz) agree with the uninstrumented actions and results. Links below point to the frozen control. The [exact transformations](analysis/v30-plan/variants30.py) can be replayed independently.

### A and B together · admit a search and preserve the ending

[offered](agent_v29.py#L15288) calls [tools_kept](agent_v29.py#L15265) before the model acts. Even if the model requests a hidden tool, [call_reply](agent_v29.py#L15351) checks that menu again. At the smallest limit the agent can refuse before observing a product. A second restriction sits in [pick_pages](agent_v29.py#L5018). It subtracts [tail](agent_v29.py#L1777), then keeps one extra step beyond the remaining insertions. A alone yields 24 correct short cases. B alone keeps eight. AB yields 104. A hidden tool and a rejected continuation require different changes on the same path.

* Let `n` be the number of requested unit lines. A aligns the opening menu and [carry_out](agent_v29.py#L15803) at `n+3` without procedure or `n+4` with the one permitted approval. Keep the restricted menu for all other tools at the tightest boundary. Require an initial free query, unambiguous role, string cursor, one or two unit lines, a cheapest request, no prior work or binding and enough time.
* B uses `spare − remaining pages ≥ n` only on the already marked path with one supported continuation. The ending and required review have already been subtracted. Preserve validation of count, sort, price, stock, freshness, terminal page and unique IDs. An incomplete comparison keeps the dispatch hold.
* In `edge30/consent/0/0/pair` the six available actions are two searches, two insertions, one price confirmation and one submission. Seventy-two cases remain unfilled, including tighter deadlines, uncertain price, stale or partial rows and changed counts. Revert A and B together if a required review or ending no longer fits, a formerly legal tool disappears or a new payment lacks evidence.

### R and N after B · recover one interrupted opening

The first page can say six matches and show three, yet supply no usable continuation. [paging](agent_v29.py#L3921) cannot produce an argument from that response. At short limits v29 keeps a hold but only retries in a later window without approval. R admits one repeated first query on the guarded short path while retaining v29's exclusion for pending procedures at the two longer margins. N extends the representation check to a missing field or null as well as an empty string. Require a positive integer total greater than the visible count, at most twice that count, the expected shape, no input cursor, a free contract and enough time. Accept only a restored nonempty string with all other response data identical. [more_pages](agent_v29.py#L5009) must still retrieve a valid continuation.

R alone recovers eight interrupted orders. BR recovers 48 with 32 holds. ABRN recovers 56 with 32 holds. In the 192 approval cases R alone retains eight successes, BR reaches 40 and ABRN reaches 48. In `review30/consent/0/0/pair` the agent reads the opening twice and the next page once, inserts two items, requests approval for 7 GBP and submits on the seventh and final action. An explicit refusal leads to a hold instead. Price drift leaves the order unpaid.

The [80 additional approval tests](analysis/v30-plan/stress30.py) distinguish a temporarily missing, null or blank cursor from a permanently blank one. Each recoverable form gains four orders at `n+5`. The persistent null in the main panel stays unresolved. Removing the procedure restriction everywhere (`r`) fixes 16 wrong orders and eight missed holds in the main approval panel. In the older 48 controls it loses four correct purchases and eight justified holds after price or count drift. Reject that extension. Revert N independently on false continuation or altered terminal-page handling. Remove R if a retry consumes a duty, changes an approved basket, charges the shopper or authorizes an unsupported order.

### U separately · reconcile amount, unit and scope before replacing an item

[read_request](agent_v29.py#L2665) feeds [read_budget](agent_v29.py#L2525). A brief with a wrong scope or amount can prevent the repeated currency from being applied. Conversely a matching currency can let an overstated numerical limit pass. After an insertion stockout, [replacements](agent_v29.py#L13627), [take_fit](agent_v29.py#L13654) and [order_view](agent_v29.py#L10999) depend on these fields agreeing. In `caps30/smaller/0/0` the real limit is 4 CAD, the interpretation says 40 CAD and the marked replacement costs 7 CAD. v29 pays. U withholds the purchase.

Preserve the previous matched-total path. Permit reconciliation of a conflicting amount or scope only on one unit of one item, a positive finite final total, the same currency repeated in an explicit marking requirement and a prefix free of the tested competing numbers, spending language, examples and exceptions. Update the numerical budget and the brief's amount, scope and unit together. Keep [revise_total](agent_v29.py#L8510) and later buyer evidence authoritative. No conversion. The 80 rows recover 24 orders and hold four previously incorrect purchases. The 88 earlier money cases keep every purchase. Unrestricted overwriting (`u`) converts 16 holds into wrong orders on competing limits, conditional statements, duplicate caps and earlier instructions. Revert U on any exceeded cap, missing mark, lost default-unit purchase or acceptance after an unresolved correction. More complicated language needs a separate revision-aware parser.

### F and G with H · establish the charge before dispatch

The earliest dangerous action is a continuation call in [act](agent_v29.py#L2170). If the final sentence quotes 1 GBP while an earlier sentence adds 3 GBP per additional read, a correct product can follow an unauthorized debit of 4 GBP. Some other descriptions have no recognized final quote at all. [dispatch_issue](agent_v29.py#L2133) cannot recover money already spent.

* F expands the conflict check to additional handling, service, processing and access charges, including decimal and reversed prices and other-charge notices. It prevents 64 of 112 unauthorized charges. G detects unsupported stand-alone additional or extra page costs, specified service fees and unspecified per-page terms. It prevents the remaining 48. FG preserves the 48 previously correct orders. Rejecting generic price and fee words (`f`) loses 32 of them and still leaves 56 charges.
* H is a required correction to F and S. In [separate scope trials](analysis/v30-plan/stress.json.xz), earlier text assigns a fee only to wrapping, membership, assembly or returns, while the next page has an authorized quote. V29 gets all 48. The first combined trial gets only 16. H excludes explicitly scoped ancillary-service clauses from the conflict match and protects the delayed path from the new stopping rule when an exclusive scope is present. The corrected trial retains all 48 with one authorized debit each. Both full trials have identical results on the 150 main and supplemental groups other than comparison and historical identity. Only the additional test identified this loss.
* These are bounded English patterns. The exception only covers the tested sentence structure and a short set of service nouns. A decimal point inside that clause, translated terms, several dependent clauses or a different service may defeat the interpretation. The general remedy needs the charge event, scope and revision described below. Keep H with F and S. If separate-service purchases regress, remove the new conflict expansion and dependent stopping rule together before reconsidering scope.

### Z and S separately · distinguish zero cost from denied cost and delayed recovery

[note_seen](agent_v29.py#L2285) can mark an outstanding token because a second page is mandatory. A quote of 0 or 0.00 supplies no positive amount. The old dispatch condition then rejects the very read needed to resolve the obligation. Z admits the tested zero-cost contract for the same search tool and requires a successful terminal observation with results before clearing its token. A positive observed page fee remains subject to rejection. This recovers 16 new and eight previous orders. Preserve the difference between no fee, missing rate and a conflicting debit. Revert Z if a nonzero cost passes, a failed read clears the obligation or a prior approved page is lost.

FG by itself uses 4,380 model requests on the 192 billing rows. With Z and S this falls to 2,120. [turn_open](agent_v29.py#L16073) and [turns](agent_v29.py#L16085) can keep requesting an action while [act](agent_v29.py#L2170) refuses an unresolved first edit. S retains the explicit prohibition rule. After at least six loop calls it also recognizes selected extra charges with an outstanding gap and an incomplete-comparison veto. Require no bound items, paid page, pending procedure, touched cart or cart IDs. This is a loop count, not proof of six identical failed attempts. It cannot safely generalize to every stalled conversation.

The first delayed-read fixture accidentally used automatic pagination. An increasing first sample moved the read to the model. The corrected driver delays a valid manual request by 1, 3, 6, 9, 12 or 18 proposals. It checks the origin of the cursor action itself because two-line orders can start with two other searches. The final candidate reproduces all 48 original successes with one debit each. Stopping at the first incomplete-price veto (`s`) loses all 48. Revert S independently on any lost recovery, unanswered duty or newly unavailable legal action. Retain the charge check even if retry policy changes.

## Remaining work by cause

The interventions demonstrate the effects above in controlled episodes. The other failures are observed outcomes. The proposed mechanisms for them require independent confirmation before inclusion.

### 1. Highest priority · coverage, approval and the order revision

All 32 remaining wrong orders on the new panels occur without complete evidence. Sixteen occur at `n+8` or `n+9` outside the opening window. Sixteen have approval pending at `n+6` or `n+7`. In `review30/acceptagain/0/0/pair` both versions quote 18 GBP while the cheapest eligible basket costs 7 GBP. In eight similar refusals no purchase follows. Together these make 24 misleading contacts. In the 752 earlier cases there are still 100 wrong orders and 52 coincidentally correct payments with incomplete evidence. The 32 earlier price twins retain eight revealed pairs and 24 indistinguishable pairs. The older 480 deadline cases retain 48 wrong and 104 missed. Reserve retains 12 wrong and four missed of 60. Pages retain eight wrong and 76 missed of 256. Schema retains 20 wrong and four missed of 64.

1. Give [paging](agent_v29.py#L3921), [tally_order](agent_v29.py#L4463), [judge_store](agent_v29.py#L4495) and [cheaper_read](agent_v29.py#L12249) a shared record of query, filters, order, inventory revision, unique current IDs, observed count and consumed cursors. Keep final, temporarily inaccessible and contradictory results distinct. A changed filter or inventory revision starts a separate comparison.
2. Before [reconsider_edit](agent_v29.py#L15634), estimate whether a new query, reliable bound or one compatible read can distinguish the winner. Reserve the actual mutation count, review and ending. A rising sample alone cannot prove the price of an unseen item. Re-evaluate time after each read. Test the same opening with hidden prices above and below the visible price and a third page, rotating inventory and a reused token.
3. Link [approval_due](agent_v29.py#L11455), [interview](agent_v29.py#L7813), [gate_key](agent_v29.py#L11444) and the payable basket to that revision. Recompute the amount after a changed row or count. Do not spend the single review on a stale quote. Where the store permits another safe read, compare recovery against waiting. Replay the 80 new and 48 prior approval controls before widening R. The wider rule failed the latter even while improving the main approval score.

### 2. Spending and repetitive actions · share the facts, test separate decisions

The 660 earlier contract cases still include 33 wrong, 18 charged, 12 hidden and 24 pending. Surcharges retain 36 wrong of 120. Four of 48 total-cost cases incur charges. Readers retain 39 wrong, six hidden, 36 missed and 12 pending among 498. The 112 required reads still miss 56, though requests fall from 2,688 to 2,436. The narrower billing improvements cannot establish general fee safety.

Represent each quote as an action, amount, unit, payer, condition, scope, source sentence and revision. Keep a duty to inspect, permission to pay, proof of debit and affordability as separate facts. Test per-page versus per-product clauses in the same sentence, refundable deposits, decimal non-page fees, a zero quote contradicted by a positive observation, conditional discounts and a changed customer ceiling. Never infer a successful debit or refund. Separately compare zero, one and several repeats keyed by tool, argument, refusal reason and unchanged evidence. Reset after a genuinely different reply or store observation. Preserve all delayed successes before adopting a shorter cutoff.

### 3. Mixed catalogues, ownership and clarification

[category_key](agent_v29.py#L3463), [item_number](agent_v29.py#L3683) and [judge_rows](agent_v29.py#L5957) can remove an eligible row before the final price comparison. [Discovery](analysis/v30-plan/discovery.csv) retains 574 exact sets across 672 observation histories with 98 omissions. In 576 evolving observations, 472 group exactly and 104 lose coverage. Inventory retains 32 wrong, 32 missed and 64 unresolved of 224. Mixed cases have four wrong and four unverified of 48. The [buyer ledger](analysis/v30-plan/answers.csv) retains 1,123 correct, five wrong and 170 missed of 1,298.

Preserve separate plausible category and property owners until discriminating evidence settles them. Track the observed field, seller, contradictory evidence and confidence. Revisit the assignment after a new shelf or buyer answer. Prioritize a question only if the answer can change the purchase and it leaves any required review available. Test reversed shelves, alias labels, brands shared by unrelated items, changing fields, absent category, multiple recipients and revised requirements. Require retention of every previously known eligible product. Keep profile inference separate from shopper requirements.

### 4. Substitution and shared stock

The broader 136 replacement cases retain 32 correct, 94 justified holds, eight misses and two pending results. Fourteen of 48 fact cases and ten of 64 exact cases still miss. A locally attractive substitute can invalidate a related line when units are shared or a price applies only to a pack. Join [take_fit](agent_v29.py#L13654), [basket_cost](agent_v29.py#L13691) and [link_plan](agent_v29.py#L14009) through a whole-order allocation with per-SKU quantity, pack minimum, effective rate, remaining stock, dependencies and applicable conditions. Recheck the cart after each acknowledged mutation. Test the last shared unit, a partial insert, a lost discount, an unavailable companion and replacement after approval. Keep whole-basket reallocation outside U until these tests preserve prior holds and actual purchased quantities.

### 5. Reviewer and transaction status

The 120 reviewer controls retain 52 correct, 18 wrong and 50 misses. An [earlier subtotal override](update-plan-agent-v26-Codex-2026-12-19.md) created six wrong orders. The [historical votes](analysis/v25-plan/recorded.csv) come from a different agent. Of 46 deduplicated labeled first votes, the model was right 39 times, only code was right five times and both were wrong twice. No global winner follows from these selected cases.

| Stage | Model contribution | Decisive evidence |
| --- | --- | --- |
| Customer intent | Identify exceptions, property ownership, quantity meaning and corrections. | Original wording and the latest answer bind the affected item. U applies only to its narrow numerical conflict. Retain ambiguity elsewhere. |
| Search and price | Propose a compatible search or interpretation and explain unfamiliar terms. | Code validates schema, continuation, evidence and remaining actions. The buyer authorizes charges. A model cannot certify unseen prices. |
| Replacement | Compare semantic fit and flag compound conditions. | Actual SKU, stock, price basis, allocation and cart determine feasibility. A proposed substitute requires a confirmed mutation. |
| Review | State the exact objection and its basis. | Compare [check_cart](agent_v29.py#L13439), [judged_check](agent_v29.py#L13493), [code_checks](agent_v29.py#L13504) and [judged_hold](agent_v29.py#L15166) on the same revision. Remove only an objection disproved by current facts. Preserve [field_issue](agent_v29.py#L11245) and [basket_issue](agent_v29.py#L11263). |
| Payment | Interpret descriptive feedback and possible reasons for failure. | [refresh_before_pay](agent_v29.py#L2092) checks the prior state. [place_order](agent_v29.py#L13862), [purchase_refused](agent_v29.py#L1995) and the authoritative receipt determine what happened after dispatch. An unknown payment remains pending. |

Test the reviewer independently by fixing the basket and changing only the objection, then the disputed property. Test settlement by varying acknowledgement before and after acceptance, explicit rejection, duplicate receipt, price drift and conflicting status. Four of 48 receipt cases still pay incorrectly. The 504 lock cases retain 24 wrong, nine missed and six pending. Refresh retains four wrong and three pending of 334, and combined endings retain 11 pending of 180. Use a status read only when supported, read-only, tied to the exact transaction and affordable before the deadline. Reject a second dispatch or an invented confirmation.

## Build order and gates

1. Preserve every frozen version and pin v29, the working file and distribution to the decision commit. Apply [layout only](analysis/v30-plan/core30.py) first. The preliminary combination reached 900,344 bytes. Removing additional separator spaces outside strings and reducing continuation indentation saved 1,589 bytes in total. The resulting 898,116-byte baseline preserves the parsed tree and 2,006 compiled units. No formatting change counts toward functionality.
2. Apply the operations in the order below and match the [stage hashes](analysis/v30-plan/summary.json). The selected candidate is 899,747 bytes with SHA-256 `9afd7158d8992c20fb9eb52e540f8e506af8c7ee184cf6fe5d5e359c5ae683f3`. There are 252 further bytes under the exclusive limit.

| Stage | Bytes | Required behavior |
| --- | ---: | --- |
| A | 898,278 | Admit the earliest supported opening in both menu and execution |
| AB | 898,278 | Count the reserved ending once after the controlled continuation |
| ABR | 898,293 | Retry the eligible interrupted opening at the shorter limit |
| ABRN | 898,366 | Recognize transient null and missing cursor fields |
| ABRNU | 898,707 | Reconcile the narrow single-unit budget conflict |
| ABRNUF | 898,784 | Check multiple charges before an approved final quote |
| ABRNUFG | 898,854 | Reject unsupported page fees without a recognized quote |
| ABRNUFGZ | 899,301 | Permit an explicit zero and clear only the confirmed read |
| ABRNUFGZS | 899,581 | Limit the specific stalled loop. This intermediate loses separate services |
| ABRNUFGZSH | 899,747 | Preserve the verified scope of unrelated service fees |

3. Repeat static and shared gates, current peer checks, proxy allowlist and hard spend verification. Preserve inherited low reasoning effort on the applicable calls. The [in-memory comparison](analysis/v30-plan/data/ABRNUFGZSH/compare.json.xz) shows no new matches against 500 pinned peers. All seven changed methods have actual paths. Recheck the live inputs before the next freeze.
4. Replay the physical source and distribution separately against the 144 inherited groups plus six new panels, the reuse schedule and changed paths for 152 groups each. Also reproduce 25 instrumented episodes, 48 ancillary-service cases, 80 interrupted approvals and 48 prior approval limits per file. Preserve the seven strict historical matches and the documented `earlier`, `edges` and `panel` deviations under their original predicates. Use [the reproduction guide](analysis/v30-plan/README.md) and [decision verifier](analysis/v30-plan/verify30.py).
5. Reject a lost correct order or justified hold, new unsupported purchase, incorrect contact, missing duty, unauthorized debit, lost eligible product, uncertain write retried, false confirmation or overrun. Require the exact outcome transitions, the checked totals for every added contact and the separate-service and delay protections. Keep the existing 24 and eight misleading contacts visible on their respective panels until repaired. Isolate the smallest operation at fault, rerun its interacting changes and then the full comparison. No untested scope expansion, paid run or submission is part of this decision.
