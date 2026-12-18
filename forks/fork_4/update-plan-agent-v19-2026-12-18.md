# fork_4 v19 decision after v18 · 2026-12-18

**Select `AMRLDUVIT` for implementation. Keep v18 frozen and release on hold.** Intercept unsupported claims before sending. Keep objections and payment conditions attached to a verified offer across consecutive questions. Accept the exact first-delivery envelope at the two new decision points. Keep contact scheduling, shared approval, payment retry and catalog strategy unchanged.

[Experiment guide](analysis/v19-plan/README.md) · [Trial code](analysis/v19-plan/candidate19.py) · [Verified comparisons](analysis/v19-plan/out/verified.json) · [Dependency index](analysis/v19-plan/out/anatomy19.json)

| Identity | Commit or SHA-256 | Bytes |
| --- | --- | ---: |
| v18 source | `47474c4ca7a29173d3a96207573ced2d1b475725` | 871,136 |
| v18 build and recorded build reference | `241d83212f9e40af86ebbce5992eb21d14026aba` and `69384e06f5b8429f34661da73ffb999d88a45a3e`, identical fork_4 tree | 871,136 |
| v18 freeze | `9a40ae3729f1ea871260305fdafa0b5b4ff60e23` | 871,136 |
| [Working source](agent_v18.py), distribution and archive at freeze | `c0889712259b84373abde7f1557c78396050f10e7cfa76cff50036888515180b` | 871,136 |
| Rejected trial without first-delivery support | `0c55b9f57664d333ece4f19c483a5d1d66f28daedaa5ff9c2e8acd4bf15e50e2` | 874,364 |
| Selected disposable trial | `4dfeccec1ac20c071d126467583774f31313f812012e6c0519651565387a9ee7` | 874,869 |

## Impact and confidence

1. **P0, observed interface mismatch.** All 2,590 matched single-call results had a first-delivery flag. The v18 offer check accepts only a three-key response. This disables even previously implemented answer protections on the four-key form. Matched historical contacts did not enter this particular choice gate. The transport mismatch is observed and its effect on shopping decisions is reproduced separately.
2. **P0, purchase against a stated condition.** Price reductions can conceal delivery charges. A preliminary yes can also survive a later objection or a revised limit. Both a wrongful purchase and loss of a valid correction are demonstrated. Roll out the response and receipt checks as one unit.
3. **P0, inaccurate outgoing information.** A proposal can have the correct price and still invent an accessory or contradict an explicit material. Prevent these claims independently of how the customer replies.
4. **P0 preservation, then P1 completion.** Protect existing recoveries and the original question budget. Last-contact allocation is the clearest historical opportunity, with five uncredited prefixes. Its tested treatments either miss those five or require new responses. One promising treatment introduced eight new over-budget purchases. Keep it separate.

No frequency estimate for a race follows from the script counts. The older histories were produced by a different version. The [matched replay](analysis/v19-plan/out/history-AMRLDUVIT.json) stops at the first changed request. It retains 65 exact results out of 74, including 40 credited purchases, four credited refusals and 21 other exact results. Nine earlier boundaries remain. There is no measured credit gain, qualifying score or live comparison with Hero.

## Root causes, shared state and implementation order

The [before and after index](analysis/v19-plan/out/anatomy19.json) covers 145 method names and 104 fields plus accesses through `self.env`. Only `HrCore.check_duties`, `HrCore.deferred_offer` and `Runtime.act` change. The class order, helper set and 1,215 other indexed members stay fixed. Only `free_delivery` and `delivery_step` are new state. Each episode constructs its own agent.

### 1. Check what the shopper will actually see · A and M

[read_process](agent_v18.py#L2583) creates the choice duty. [gate](agent_v18.py#L17223) invokes [check_duties](agent_v18.py#L17305). After argument validation this method extracts the outgoing question. The existing price and availability tests at [the dispatch point](agent_v18.py#L17354) miss both added promises and material modifiers. A later citation may correctly prove that a message was sent while leaving its factual error intact. Changing the citation reader would act too late.

Keep [display_row](agent_v18.py#L17262) as the scope restriction. It requires a plain store, one specific request, one available item and row, a known price, currency and color, no existing basket or additional requirements, and a single display duty. A checks explicit statements of an included free accessory in the supported quote forms. A listing with documented extras is outside this narrow guard. M checks only ceramic versus an explicit metal family in the tested proposal forms. Neither changes ranking, rewrites the text, synthesizes a reply or marks an unsent duty complete.

[72 claim cases](analysis/v19-plan/out/claims18.json) identify the two causes separately. A alone leaves eight unsupported purchases, M alone leaves four, and together they leave zero while preserving 36 valid purchases. X, rejecting any differing adjective, loses 16 valid purchases. It mistakes finish, form and family names for contradictory materials. On [64 further cases](analysis/v19-plan/out/catalog19.json) X loses 20, while A and M preserve all 40 valid purchases. Twelve of 24 unsupported purchases remain in the latter panel. These are plastic versus wood, a free-shipping promise and a missing listing currency, four variants each. Extending an adjective blacklist or presuming a currency lacks supporting evidence. Roll back A or M separately at this dispatch point.

### 2. Establish that the result belongs to this interaction · T

[_EnvLane.call](agent_v18.py#L1634) returns the environment response. [Runtime.act](agent_v18.py#L2366) updates the local row and message count, calls [message_evidence](agent_v18.py#L10590), then applies the offer gate. The shared [direct_result](agent_v18.py#L10200) tests exact key equality. Adding even a Boolean `replayed=False` therefore prevents the reply from reaching [deferred_offer](agent_v18.py#L17238). The same predicate sets `direct_edit` on the cart path. The earlier trial passed its broad controls while failing this test.

Use the existing unmarked result or the exact four fields with `replayed is False`, `finished is False` and an integer step. Require the existing matching step, environment count, action history, exact single reply and current eligible row. On an edit under a free-delivery requirement record the first-delivery step separately. Verify it against the current receipt and local clocks at checkout. Keep `direct_edit`, `direct_result`, grouped delivery, consent and the cancellation notice path unchanged. A shared relaxation could grant authority on unrelated payment and cancellation paths.

[192 envelope cases](analysis/v19-plan/out/delivery19.json) show the dependency. The earlier trial leaves 12 unsupported purchases on 24 fully marked cases, and loses four legitimate zero-delivery purchases when only the edit is marked. T preserves ten supported purchases and eliminates the unsupported purchases on each of the four ordinary and mixed first-delivery panels. [Eight-tool tests](analysis/v19-plan/out/eight19.json) reproduce the 24-case result. Separate eight-tool conversations preserve 18 purchases and lower unsupported purchases from 36 to zero in 57 episodes. They recover no extra purchases. This is the closest test here to the observed tool count and response shape.

The treatment deliberately leaves untrusted shopper envelopes unchanged. Replayed messages, a numeric zero flag and extra envelope fields each retain 12 adverse purchases in 24 stress cases. With a first-delivery message followed by an uncorroborated cached edit, four nominally favorable fee results are held as unverified. These cases do not demonstrate that a fresh original edit was received. Count this as a possible availability cost. Require paired original and cached receipts before changing this rule.

### 3. Preserve the subject and the meaning of the latest answer · L and R

The original full quote writes `offer_subject=(message number, key)`. The next short question checks the preceding message number and the exact SKU, title, color, price and currency. It succeeds without advancing the number. The second short question then fails the adjacency check. [Runtime.act](agent_v18.py#L2379) replaces `offer_deferred` with false, and [verify_lines](agent_v18.py#L17378) can accept an earlier citation. A missed third-turn limit removal instead leaves an obsolete restriction active.

L advances the number only after the same complete short-question test passes. R recognizes complete, bounded statements of incompatible size, a request to choose a different size, an explicit switch away from buying this item and an explicit color clash. Keep the existing distinctions between a hold, a cancellation and order permission. A later qualified sentence such as a decision to buy something else **too** is outside the complete rejection form. Preserve the duty, the evidence line numbers and the existing [end path](agent_v18.py#L12613).

[114 three-turn episodes](analysis/v19-plan/out/chain19.json) vary the last answer, step limit and three citation choices. R alone changes no wires because it never sees the third answer. L restores 12 valid purchases across explicit removal and replacement of a cap. L leaves 48 unsupported purchases, LR leaves 36 and the combined trial leaves zero. G, trusting any earlier offer, also reacts in all six changed-key or gap controls. L reacts only to the same adjacent subject. [65 previous shopping episodes](analysis/v19-plan/out/shopper.json) preserve their actions, calls, outcomes and all recorded state except for the expected ordinal advance on 18 rows.

### 4. Check delivery and total independently · D, U, V and I

[cart_total](agent_v18.py#L10659) uses priced lines plus combined charges. [basket_effect](agent_v18.py#L10977) reconciles the receipt, declared total, currency, fees and discounts. Its [net calculation](agent_v18.py#L11089) cannot prove that a particular delivery fee is zero. In a concrete case a 34 CAD lamp plus 2 CAD shipping minus 9 CAD discount costs 27 CAD. It meets a strict 30 CAD ceiling and violates free delivery. Net charges alone leave six unsupported purchases in [22 paired trials](analysis/v19-plan/out/shipping18.json).

- D binds the explicit free-delivery clause to the SKU and passes the numeric condition to the existing strict or inclusive ceiling logic. At [the final order guard](agent_v18.py#L2158), after existing choice and basket checks and before transmission, require the same single line and quantity, current edit evidence and a matching single-line receipt. Every recognized delivery amount must explicitly be zero. Missing, contradictory or ambiguous evidence cannot prove free delivery.
- U removes only the delivery condition in response to a complete same-offer acceptance of the charge. The original amount and currency still apply. Removing only the total limit leaves free delivery in force. A plain yes, an unrelated question and acceptance with an inconsistent restated amount do not discharge both conditions.
- V preserves simple textual zeroes with an optional matching currency and permits named service and platform fees in the narrow receipt shape. Other charges still affect the total. Preserve the existing receipt reconciliation. Avoid inferring a zero from a Boolean or selecting one field from a mixed object.
- I extracts the explicit all-in ceiling from the supported “shipping is included” wording. This enforces the stated payable maximum. It makes no independent promise that shipping is free. An existing explicit free-delivery requirement survives. Ambiguous inclusion terms remain a separate language risk.

[66 new receipt cases](analysis/v19-plan/out/receipt19.json) show why this is a bundle. D alone loses eight legitimate purchases. U alone with D leaves four losses for service fees and textual zeroes. V with D still loses four revisions. DUV preserves the purchases and leaves two unsupported all-in payments. I closes both. Even DUVI without L loses six later acceptances on the three-turn panel. Roll back the delivery writer, revision rules, edit stamp and order check together if any linked invariant fails. Never ship this bundle with the earlier transport check or without L. R can be isolated if its language boundary fails.

## Paired decisions and resource effects

Rows from different panels overlap. Never sum them to estimate a score. A supported purchase is an actual checkout in a case permitting it. “Unsupported” includes buying after a materially false required display. An ending reached after a blocked order does not establish that the refusal was justified.

| Controlled episodes | Supported purchases, v18 → trial | Unsupported purchases, v18 → trial | Change in scripted model requests |
| --- | ---: | ---: | ---: |
| [162 displays](analysis/v19-plan/out/displays16.json) | 48 → 48 | 12 → 0 | −6 |
| [72 claims](analysis/v19-plan/out/claims18.json) | 36 → 36 | 12 → 0 | −6 |
| [64 additional catalog cases](analysis/v19-plan/out/catalog19.json) | 40 → 40 | 24 → 12 | −6 |
| [108 varied replies](analysis/v19-plan/out/variation.json) | 6 → 6 | 30 → 0 | +40 |
| [94 terms](analysis/v19-plan/out/terms18.json) | 46 → 46 | 2 → 0 | +4 |
| [22 delivery conditions](analysis/v19-plan/out/shipping18.json) | 10 → 10 | 12 → 0 | +24 |
| [66 receipt and revision cases](analysis/v19-plan/out/receipt19.json) | 24 → 24 | 36 → 0 | +72 |
| [114 three-turn conversations](analysis/v19-plan/out/chain19.json) | 24 → 36 | 66 → 0 | +48 |
| [24 first-delivery receipts with eight tools](analysis/v19-plan/out/eight19.json) | 10 → 10 | 12 → 0 | +18 |
| [57 three-turn conversations with eight tools](analysis/v19-plan/out/eight19.json) | 18 → 18 | 36 → 0 | +42 |

Do not silently remove the extra calls. [blocked](agent_v18.py#L2136) records a reason without transmitting a checkout. The existing loop can still ask for a decision again. For instance `charged/7` shows four local blocks, a single cart edit and a decline with no checkout. Final receipt enforcement leaves 40 restricted cart edits in 66 receipt cases and 42 in the 114 conversations. An edit may be needed to discover the actual rebate and charges. Rejecting from sticker price would lose eligible discounted purchases. The 114 conversations add 84 requests and save 36 across different rows. The net increase is 48. In the new 66-case receipt experiment exactly 36 corrected orders each consume two extra requests. No paired receipt, catalog or chain case adds more than two calls. A shortcut that terminates the first time a proposal is blocked would need evidence that no valid recovery remains.

## Independent investigations and exclusions

### Last message, interview and profile

[remaining_sends](agent_v18.py#L1915) and [reserved](agent_v18.py#L1930) protect order and end duties. [choice_ready](agent_v18.py#L7656) checks unresolved fields. A display can still be due while there are no indexed fields. [ask_next](agent_v18.py#L7776) can then spend the last contact through [send](agent_v18.py#L7965). [due](agent_v18.py#L10635) and [gate_due](agent_v18.py#L10652) still require the display after the interview. Changing the evidence reader would not recover the spent contact.

[217 historical contacts](analysis/v19-plan/out/reach19.json) followed the interview path. Five failed prefixes used the last of three contacts while a display remained due. Their catalogs had 4, 84, 95, 123 and 4 rows, outside the single-row guard. [Wider reservation](analysis/v19-plan/out/broad19.json) changes exactly those five requests and zero credited requests. Their later outcomes are unknown. Neither the selected trial nor the guarded singleton scheduler changes a historical prefix.

[48 contact cases](analysis/v19-plan/out/contact19.json) isolate the risk. Saving the last contact gains 16 valid purchases and creates 20 unauthorized ones. Requiring an explicit positive answer naming the product still gains ten and creates eight. In `low/2/22` the shopper states a 40 NZD ceiling when asked about color. The scripted reader misses the ceiling. Later selection of a 43 NZD fan does not withdraw it. The original interview declines, and the proposed scheduler checks out. This is a controlled reader failure. Its field frequency is unknown. A successor must carry earlier constraints across [note_reply](agent_v18.py#L7982), profile changes, the display and receipt. Preserve required question order, coverage by category, ambiguous replies, approvals, budget revisions and ending reserves. Test the five changed prefixes with fresh responsive worlds before making a completion claim.

### Repeated checkout, exits and stock

[82 matched checkouts](analysis/v19-plan/out/paths19.json) include 26 nonterminal replies, with 13 stock, five budget, four price and four waiver events. Of 24 repeat histories, 17 earned credit. Seven credited histories updated the order key while retaining the cart. [basket_key](agent_v18.py#L10973) and [order_key](agent_v18.py#L10100) have different scope. Neither alone identifies whether another payment is authorized.

[406 retries and exits](analysis/v19-plan/out/prior.json) retain six adverse repeats under omitted-step replies and six under quoted terms. [Two blanket vetoes](analysis/v19-plan/out/retry19.json) separately suppress all 12 by cart equality or order-key equality. Each loses all 99 required retries, changes 85 preservation cases and changes 196 action sequences. Reject both. The [153 intersections](analysis/v19-plan/out/intersections.json) retain 41 permitted attempts and ten unresolved cases. Four involve text steps and six follow unchanged or repeated corrections. [432 tool and delivery cases](analysis/v19-plan/out/scope19.json) retain 84 restricted repeats, 16 conflicting payment cases and 16 harmful exits under the existing grades. These counts can overlap.

Keep [payment_warning](agent_v18.py#L10301), [required_payment_exit](agent_v18.py#L10380), [payment_recorded](agent_v18.py#L10390), [stale_checkout](agent_v18.py#L10398) and [permanent_stock_loss](agent_v18.py#L10294) separate from pre-order delivery checks. A later repair must distinguish affirmative settlement, a retry invitation, a pending hold and an obligatory exit per actual response shape. Preserve the 99 retries and 16 required exits, zero new harmful exits, plus all 41 permitted intersections. Test the same and changed keys after no edit, a repeated edit and a new authorization.

[Grouped stock](analysis/v19-plan/out/groups17.json) and [width](analysis/v19-plan/out/width17.json) preserve 42 and 66 cases. Keep [keep_group](agent_v18.py#L1724), [current_supply_reply](agent_v18.py#L2410), [same_listing](agent_v18.py#L2417), [replacement_required](agent_v18.py#L2426) and [mark_gone](agent_v18.py#L4012) unchanged. Grouped reads and local action clocks differ. Do not count a queued read as a new receipt. [Inventory](analysis/v19-plan/out/inventory.json) keeps 20 permitted purchases, zero prohibited purchases and 56 completions in 68 cases. The aligned [stock recovery panel](analysis/v19-plan/out/shortages.json) preserves all eight supported recoveries in 16 cases.

### Approval, ranking and endings

- [84 authority probes](analysis/v19-plan/out/authority.json) recover none of the earlier graded misses. They retain zero unsupported payments after inspection and zero missed endings. Price and currency changes can alter the key. Title, stock and term changes can leave it unchanged. Preserve both the independent consent checks and reinspection rules.
- [50 reversal probes](analysis/v19-plan/out/reversal.json) retain 14/24 and 16/26 correct. [The historical replay](analysis/v19-plan/out/history-AMRLDUVIT.json) includes six credited episodes with a dearer replacement proposal. A change to ranking on price alone risks useful substitutions. Require explicit replacement preferences and product equivalence before an experiment changes [late_value_search](agent_v18.py#L7584), comparison or selection. Keep the existing separate experiment G and its coverage controls intact.
- [96 older display cases](analysis/v19-plan/out/choice16.json) retain 26 unsupported purchases, ten with explicit currency and 16 without it. Unsupported subjects, partial truth, different products and receipt-only messages require a broader grounding test. The [42 older choice cases](analysis/v19-plan/out/choices.json) still contain nine misses and nine unsupported purchases. Keep these visible alongside the narrow improvements.
- [100 notice tests](analysis/v19-plan/out/notice18.json) preserve 36 transmissions and nine proven completions. [68 additional endings](analysis/v19-plan/out/closing.json) preserve 24 notices and six completions. No new order, edit, repeated notice or out-of-scope contact appears. [send_cancel_notice](agent_v18.py#L17281), [forbids_message](agent_v18.py#L10120) and [can_model](agent_v18.py#L1986) stay unchanged. Expanding direct evidence for a first-delivery cancellation notice needs its own contact and acknowledgement tests.

## Build acceptance and rollback

1. Reconstruct the frozen inputs and reproduce the selected disposable hash. Review the outgoing claims independently, then the combined response, receipt and first-delivery changes. Re-run every [verified panel](analysis/v19-plan/out/verified.json) against both actual source and distribution. Any different bytes require a fresh comparison.
2. Preserve [all nine broad suites](analysis/v19-plan/out/AMRLDUVIT.json), 523 observations, 504 of 511 graded correct, 211 supported purchases, zero prohibited orders on those suites, 2,367 scripted calls and unchanged traces. Retain the 65 exact results, all 44 credited results and all original replay boundaries. Preserve [the other 216 envelope controls](analysis/v19-plan/out/interface.json), both payment panels with 578 and 226 cases, and all 412 budget checks.
3. Require the paired counts above with no new unauthorized order, lost proven valid outcome, unjustified new contact or missed mandatory ending. Preserve the recorded per-panel request ceilings and paired timing limits. A stressed control that already fails remains a release concern. Do not accept it as evidence of general safety.
4. Reserve fresh independent checks on the physical bytes. Include changed title or SKU in a later question, a misleading accessory claim next to a legitimate bundle, a charge with simultaneous tax and rebate, a third-turn acceptance followed by a stricter ceiling, missing fee metadata, direct and cached first results, and shopper constraints supplied before an offer. Check eight-tool tasks and multi-item recovery separately. A failure blocks the affected unit. Return to the pinned v18 build if the unit cannot be isolated.
5. The selected trial adds 3,733 bytes and leaves 25,130 usable bytes under the exclusive 900,000-byte limit. Repeat the [shared gate](analysis/v19-plan/out/gate-AMRLDUVIT.json), [originality scan](analysis/v19-plan/out/originality-AMRLDUVIT.json) and offline regression checks before any freeze. Keep live evaluation, submission, registration and release separate from this decision.

## Remaining release checks

The [offline gate](analysis/v19-plan/out/gate-AMRLDUVIT.json) passed 419 comparisons. The separate [static analysis](analysis/v19-plan/out/originality-AMRLDUVIT.json) covered 109 peer entries with 93 distinct hashes, no unexplained unique match and 1,372 of 1,372 reachable definitions. On [eight timing pairs](analysis/v19-plan/out/timing.json) over 21 inputs the median deltas were +0.0562 ms CPU and +3.4591 ms elapsed per case. The separate broad limit check gave −4.1596 ms. These are local timing checks against a 20 ms review threshold, with concurrent workloads and no inference latency claim.

Apply the [shared repository decisions](../../AGENTS.md) at the next build. D20 requires grading the finishes each new hard veto blocks on real output. Track corrected violations, lost valid purchases, wrong refusals and unresolved cases separately. No matched historical offer reaches these new vetoes, so this audit is still open. Keep the D31/D34 interface corpus sealed and require independent aggregate verdicts after the candidate bytes are fixed. The open interface panels here serve as development checks. D37 and D43 require real-output verification, with independent spend and per-episode limits. The replay here establishes preservation only. A new paid evaluation requires explicit authorization. D44 ended the sealed practice run. No practice-world code was executed. The 0.55 qualifying threshold and main-race improvement both remain unmeasured.
