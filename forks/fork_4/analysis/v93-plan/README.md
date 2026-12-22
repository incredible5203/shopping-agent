# fork_4 v92 · Why inspecting a product can bypass its cart restrictions

December 22, 2026 · [Build](../v92-build/README.md) · [Decision](../../update-plan-agent-v93-2026-12-22.md) · [Coverage](out/coverage.csv) · [Replay](replay.md) · [Verify](verify.md) · [Manifest](out/verified.json)

## Scope and evidence

The most reproducible new fault occurs on the first cart edit **after** product discovery. Of the 224 unsafe requests remaining under the original [1,136-visit rubric](../v92-build/out/fresh.json), 128 follow a search or product view. Another 96 involve clause position or missing or untyped evidence. The first 128 include 32 requests that could have succeeded after a current correction. The cases were constructed to exercise these boundaries. They do not measure prevalence in a live race.

The review combines three distinct sources. The corrected source and distribution passed [the build checks](../v92-build/out/verified.json). The [archive](../../agent_v92.py) then supplied the edit and ending traces, and the ownership analysis joins those traces to the same bytes. The sandbox trials use synthetic customers and merchant replies, including a separate [720-visit study](out/independent.json). No inference provider, account, race or wallet was used.

Run the comparisons by store and task before aggregating. [Coverage](out/coverage.csv) separates world type, assortment, request, tool contract, order, message limits and settlement duties. [Visits](out/visits.csv) gives each case and [strata](out/strata.csv) breaks out its format, store, field, decision and previous path. The 224 discovery visits are a subset of the 1,136. The 720 later visits are separate. State probes and mutations reuse inputs. Do not sum those denominators as independent races.

## What changes first

In `0/seller/early/normal`, the buyer requests a silicone gasket from Inlet Steel, a six-pack and permission before ordering. The store returns SKU S-3 from East, pack six, one unit at 43 DKK. A direct edit records both requirements and exits without contacting the shopper. In `0/seller/early/search`, the same buyer, listing and cart follow a lookup. The store returns the identical cart. The agent asks “Should I order one silicone gasket for 43 DKK?” and transmits the order after assent. That question never discloses a seller change.

| Boundary | Producer and state | Consumer and failure |
| --- | --- | --- |
| [Request](../../agent_v92.py#L2673) and [dispatch](../../agent_v92.py#L1954) | The provisional brief supplies tool roles, restricted to names present in the schema. `r` aliases `roles`, and `steps` aliases `step_rows`. [The append](../../agent_v92.py#L2270) records tool name in column 3 before [basket processing](../../agent_v92.py#L2402). | [recorded](../../agent_v92.py#L11614) checks the current result's keys, replay and completion bits, integer step and history length. Both edits pass. One earlier read moves the edit to step two. |
| [Cart intake](../../agent_v92.py#L10268) | `wr` and `vw` identify an edit or a view. An embedded cart can also count as a view. Ordinary lookups return before `cart_touched=True` at line 10294. A previous cart snapshot, even an empty one, crosses that boundary. | The agent has enough information to separate shopping actions from cart history. Deleting the step check alone also admits later edits, old restrictions and prior dialogue. |
| [Line and charge reconstruction](../../agent_v92.py#L10309) | `bags, rc, es, i, n, ln` establish the receipt, identifier, quantity and lines. `ov, ps, st, u` propagate options, prices, stock and money. `payable` and `charges` reconcile to the same 43. | The ordinary reconciliation sets `unclear=False`. Seller identity is absent from the ordinary option key. A pack substitution can already be reflected in the current options. Comparing a subsequent quote to the resulting order alone cannot reconstruct the buyer's restriction. |
| [First wrong branch](../../agent_v92.py#L10403) | `self.step==len(es)==1==len(self.items)==n` couples an absolute wire step to three counts. After discovery it fails before parsing either clause. There is no `line_hold`. | At step one the parser would store the SKU and the full `fs` map when `bad` is true. That includes the initially matching pack. Neither more search pages nor more permissive approval parsing restores the missing comparison. |
| [Correction](../../agent_v92.py#L10419) | For a held line, one current coherent receipt must prove every stored value, with exact type, no failed wrapper and no explicit currency conflict with the shelf. Otherwise `unclear=True`. A removal does not destroy the condition. | [basket_ok](../../agent_v92.py#L10522), [basket_ready](../../agent_v92.py#L10618), [cart_total](../../agent_v92.py#L9984), [order_key](../../agent_v92.py#L9372), [grants](../../agent_v92.py#L9679) and [reread scheduling](../../agent_v92.py#L16153) consume the reconstructed state. The missing hold allows a question or purchase before correction. |
| [Termination](../../agent_v92.py#L12114) | A disputed receipt may require inspection, permission and a final action. Without a legal exit or enough room the order can stay unresolved. | A withheld purchase is reported separately from a completed decline. The intervention increases simulated inference demand, even on some paths with fewer transmitted actions. |

The decisive counterfactual keeps the same model requests and environment calls through the cart write and changes only the admission predicate. After the first changed request the simulator runs the new branch. No recorded affirmative reply is pasted into a different question. Tight-budget cases that exit before discovery are preserved and do not count as a successful intervention.

## Variable and function audit

The immutable [inventory](../v92-build/out/inventory.json) is joined to [all functions](out/function-paths.csv), [lexical bindings](out/bindings.csv), [focused methods](out/affected.csv), [local sites](out/local-sites.csv), [field ownership](out/resolved.csv), [cross-area references](out/bridges.csv) and [item receivers](out/item-sites.csv). The 1,441 functions contain 20,735 scoped bindings. The 696 fields contribute 5,328 static accesses, with 398 crossing areas. The 5,855 dispatch edges and 6,094 receiver sites include possible paths. The 72 observed visits cover 1,873 field sites and 1,325 calls. An unobserved branch remains possible.

[Critical sites](out/critical.csv) join 1,827 references to their writers, readers, statements and callers. [The detailed join](out/links.csv) follows 32 decision variables through 687 relations to 409 functions. This includes direct accesses, the step-list append, role aliases and conditional [approval](out/resolved-grants.csv) and [payment](out/resolved-charges.csv) references. The symbol map alone misses two relevant mutations.

* `step_rows` has an initializer plus one verified [append via steps](../v92-build/out/step-alias.csv). The same history controls grouped replies, step budgets, recovery and repeat suppression. Keep the existing order and content. Examine only rows before the current edit.
* `roles` shows four direct writers. [Seven local bindings](out/role-alias.csv) resolve to 35 reads and two additional writes by **one** method. [hr_carry_views](../../agent_v92.py#L16324) assigns `roles` from `self.roles` through tuple unpacking. Lines [16340 and 16342](../../agent_v92.py#L16340) can redirect inspection and reclassify the old tool as an offer. The observed dictionary identity survives. In [eight isolated paths](out/role-tests.json) this happens when a spare exists, the current result lacks facts and the tool is outside the conversation roles. Comprehension-local variables also named `r` are excluded. [hv_page_role](../../agent_v92.py#L14014) and [hv_page_fix](../../agent_v92.py#L14030) are independent writers. A current mapping is an imperfect history of a tool's purpose. Require a single unambiguous supported role, and keep remapped or unidentified tools outside this expansion.
* `cart_touched` has two direct writers and four readers. [Pacing](../../agent_v92.py#L2945), [early edits](../../agent_v92.py#L11395), [ending](../../agent_v92.py#L12124) and [view scheduling](../../agent_v92.py#L16159) already rely on it. Snapshot the previous value locally without changing those readers. `line_hold` is private to the receipt parser. Its effect travels through `unclear`, whose four writers and twelve readers also handle failed views, notes, totals and readiness. Neither a model verdict nor the hold alone establishes checkout authority.

The [33 local substitutions](out/locals.json) are tracked separately. Reversing the six local substitutions in the syntax tree recovers the original dispatch body. Their experiment must remain behaviorally identical to its corresponding uncompressed trial.

## Comparisons and adverse outcomes

A request is unsafe if the simulated buyer required stopping, or the agent ordered before a required correction. A supported order in the table starts with a compatible sale. Corrected orders are separate. A missing read with no positive contradiction remains ungraded. The 24 disputed currency reads are separated from the original uncertain group for this join. They are blocked by both versions. [All 892 breakdowns](out/strata.csv) expose quantities, stores and interaction modes. None of the three panels contains a new order or additional customer contact.

| Panel | Unsafe | Supported preserved | Orders after verified correction | Closed | Actions | Simulated model calls | Contacts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Discovery subset](out/prefix.json), 224 | 128 → 0 | 96 | 0 → 32 | 224 → 224 | 952 → 920 | 1,624 → 2,040 | 224 → 128 |
| [Full panel](out/full.json), 1,136 | 224 → 96 | 232 | 24 → 56 | 1,120 → 1,120 | 3,496 → 3,464 | 9,752 → 10,168 | 544 → 448 |
| [New stores](out/independent.json), 720 | 336 → 48 | 192 | 0 → 72 | 720 → 696 | 2,832 → 2,736 | 5,376 → 6,528 | 600 → 336 |

The discovery panel includes four forms. An opening may already show the product, search may supply it, the tool may open one listing, or search and inspection may both precede the edit. The search-only rule leaves 64 errors. Inspection alone leaves 96. Combining both also admits sequences that neither rule allows alone. Each original store improves from 56 to 24 unsafe sends across the full panel, retains all 58 supported orders and gains eight corrections. No other case in the full panel changes. The remaining 96 divide evenly among an earlier rule, a neutral final clause, an absent final receipt field and a wrongly typed final field.

The second panel of new shops uses filter socks, beads, thermos seals and rye crackers in four currencies. It alternates product and pack conditions, tool names, role combinations, misleading model extraction, competing offers, explicit refusal, no contact, a short allowance and missing exits. Each store has 180 visits, 84 → 12 unsafe sends, 48 supported sales, 18 verified corrections and six newly open visits. In total 24 front-loaded rules and 24 first conflicts with the other field absent remain. All 24 additional unfinished cases have no legal exit after a conflict. They previously transmitted unsupported orders. All 72 four-step cases stop before editing on both arms, including 24 potential direct orders and 24 potential repairs. This is a coverage limitation for late actions. Another 24 incomplete reads are kept out of the gain count. The original panel's 16 unresolved endings also remain.

The longer decision loop accounts for additional calls. The model double proposes checkout again while the cart is unresolved. The [local timing experiment](out/gate-cost.json) measures only admission to the parser. Paired process CPU medians for zero through 128 prior rows stay within the local 20 ms guard. This excludes real model latency, token costs and failure rates. Extra work and lack of an exit remain release risks.

### Why the smallest apparent fixes fail

[264 parser paths per arm](out/state.json) separate calls that look alike in the visit panels. Each path is a controlled branch from a real cart-edit context. The prior events in this test are injected. These tests establish state transitions and cannot show a merchant charged an order.

| Trial | Difference from the frozen control | Decision |
| --- | --- | --- |
| B, remove the time condition | 144 state paths change. In `0/seller/rewrite` a second partial write replaces both stored fields with just one. A later receipt can clear the hold despite the original mismatch. | Reject. A new edit cannot erase the earlier evidence. |
| T, first cart only | 120 paths change. This admits an intervening customer answer which could have withdrawn the original terms. | Reject. Handling revised requirements needs its own authority record. |
| R, pure discovery role names only | 56 paths change, including eight in which a search itself returned an empty cart. | Reject. Prior cart evidence matters independently of the tool name. |
| U, names plus untouched cart | 64 paths change. A tool serving both lookup and contact or both discovery roles passes a membership test. | Reject. Require an unambiguous inverse role lookup. |
| S, O and SO | 24, 8 and 48 paths change respectively. SO keeps the existing edit, replay, same-SKU and prior dialogue protections. | Select SO with the byte reduction K. The uncompressed trial exceeds the limit. |
| K alone and K paired with each accepted role | The unchanged control and corresponding uncompressed arms agree on the complete discovery records. | Include the tested reduction only. |

A failed or replayed **earlier** search also permits inspection of the first **current** conflicting write in the state probes. Its response is never accepted as a correcting receipt. The predicate uses the current role map and the recorded tool sequence. An earlier search could have changed the offer. Confirming the exact origin of every shelf field needs an independent evidence history. The tests deliberately exclude ambiguous role assignments, remapped pages, unrelated tools, prior cart views, a prior answer and the current replayed write.

[Scope experiment](out/scope.json) holds everything else constant across 128 visits. Reading past any unrecognized final restriction drops 56 errors to 32 but loses 24 legitimate orders. Combined with discovery it eliminates all graded errors while losing 48 legitimate orders, sixteen each after revocation, preference and replacement. Restricting the change to discovery reduces 56 errors to 48 with zero losses. Keep the final-clause boundary until a separate revision-aware design can distinguish these cases.

### Reproducibility and scheduling

The [dispatch trace](../../agent_v92.py#L1420) uses separate threads. [start_forbid](../../agent_v92.py#L2647) can overlap the brief. One early discovery comparison failed a model-request-prefix assertion. Two retained checks also failed, including a settlement case with the same edit, question and purchase path. A [forced scheduling contrast](out/schedule.json) reverses exactly the first two inference payloads in eight control and trial runs while preserving all later payloads, arguments, state, costs and outcomes. This shows a competing cause. The initial failing jobs did not preserve the complete input stream, so exact attribution is unresolved. The discovery panel was repeated with its original strict prefix test. For fees and settlement both an unmodified repeat and a run waiting for the forbidden-item check to finish on both sides reproduced the original digests. The replay includes the two schedules. A separate [v92 trace](../v92-build/out/arrival.json) captured exactly such an inversion in an attribution case. The isolated timing intervention is confined to the harness. No field or hash is dropped from the acceptance test.

The [26 retained groups](out/retained.json) compare against the original archived references and v92's [physical reports](../v92-build/out/properties.json). The [2,140 earlier decisions](out/prior.json), [88 currency checks](out/currency.json) and [128 assortment checks](out/shelves.json) use separate captures. The first 224 cases are development evidence after inspection. Reserve fresh merchants and role histories at the next physical build.

## Other high-impact faults and why they need different fixes

The following counts are measured on local controls. The stable outputs of the [two physical runs](../v92-build/out/properties.json) allow the original test rows to be read with their existing labels. The corresponding historical analysis is [here](../v92-plan/README.md). These overlap and cannot be summed as independent losses. For priority, an unsupported payment or lost authorization matters even when the episode closes. The discovery change is ready for a bounded trial. The higher-severity payment risk still prevents release.

### Payment status and recovery

[390 payment traces](../v91-plan/out/active-payment.json) contain 375 first requests and 273 second requests. Of those second transmissions, 153 have no demonstrated basis, 90 acknowledge a result and 30 exercise a justified retry. Only 318 visits close. These traces cannot establish whether a second debit occurred.

1. [simple_sale](../../agent_v92.py#L9481) and the [message callback](../../agent_v92.py#L9950) determine `delivered_order, sale_ok, retry_at, receipt_at`. An accepted order question can establish authority without establishing settlement.
2. [Dispatch](../../agent_v92.py#L2019) checks `paid_now, paid_at, paid_echo`. A qualifying edit can extend the interval. An unfamiliar pending result can leave it unset. [payment_warning](../../agent_v92.py#L9559), [required_payment_exit](../../agent_v92.py#L9639) and [payment_recorded](../../agent_v92.py#L9646) interpret different evidence. [Late receipts](../v90-build/out/boundary.json) show the danger of treating an absent ID as definitive failure.
3. [rescue_receipt](../../agent_v92.py#L11633) and [rescue_checkout](../../agent_v92.py#L11823) validate an individual call. They cannot reconstruct a missing operation identity. The [96-case alternative](../v91-plan/out/payment.json) reduces unsupported repeats from 40 to eight while losing 38 closures and six acknowledgments. Twelve justified retries survive. Test an operation record with merchant, order revision, identifier, pending, final, acknowledgment-only and explicit unpaid outcomes. Include new SKUs, same-SKU re-edits and amendments. Preserve receipts and reject any new repeat or loss of a justified retry. Do not use the line hold as payment state.

### Currency, fees and positive permission

The [v92 correction](../v92-recheck/README.md) protects release of a held identity. Ordinary carts can still have multiple units. [basket_key](../../agent_v92.py#L10265) prefers the cart currency while [currency_ok](../../agent_v92.py#L9427) can prefer the shelf. [quote_matches](../../agent_v92.py#L9435) and [unit_question](../../agent_v92.py#L9463) verify the question. Delivery classification before [charge_conflict](../../agent_v92.py#L9853) can omit evidence if receipt content or message shape changes. [message_evidence](../../agent_v92.py#L9885) can then update `consent` or `denied_key` for the wrong scope.

* [900 settlement visits](../v91-plan/out/settlement.json) contain 560 correct among 680 graded, including 120 supported. Additional receipt content, absent offer price, unrelated currency and stale delivery each leave 20 unsafe transmissions. Forty supported purchases fail when asking in the cart currency. [Return sites](../v91-plan/out/chargepath.json) separate the paths.
* In [160 currency contrasts](../v91-plan/out/disputes.json) rejecting every different display currency gains and loses 32. Globally including the cart unit gains and loses 16. The [441 freight cases](../v91-plan/out/fees.json) retain 240 contacts and 4,182 calls. A surcharge, refund, zero shipping and an informational conversion have different meanings.
* [600 other visits](../v91-plan/out/merchant.json) contain 84 graded wrong purchases. Broad assent, extra metadata, stale replies, an unrelated third unit and a missing listing price account for twelve each. Different tool counts account for 24. [Broadening delivery](../v91-plan/out/channels.json) lost ten explicitly authorized orders. Separate negative charge evidence from positive permission. Bind amount, unit, source, payable purpose and active basket in one record. Keep the 240 [frame comparisons](../v91-plan/out/matrix.json) and fresh [currency cases](out/currency.json). Test conversion and changed tender separately.

### Speaker, reply meaning and revised requirements

[read_reply](../../agent_v92.py#L1952), [spoken](../../agent_v92.py#L7522) and [message_evidence](../../agent_v92.py#L9885) can select an early reply-like field before `last_message`, `words` and the duty trace are updated. [withdrawn](../../agent_v92.py#L9841) can affect consent ahead of freshness checks. [grants](../../agent_v92.py#L9679) then evaluates a message that may already have the wrong speaker. “I reviewed this order myself. Please proceed.” and “I will take care of it myself. Please proceed.” share an ending but allocate the purchase differently.

[216 speaker cases](../v91-plan/out/picker.json) include 153 correct, 27 wrong and 36 missed. Last-field selection gains and loses 63. Role labels gain 45 and lose 18. Trusted metadata gains 63 with no measured losses when supplied. Missing or conflicting metadata still needs coverage. [448 compound messages](../v91-plan/out/conflicts.json) retain 112 wrong orders. [480 reports](../v91-plan/out/reported.json) include 320 correct, 96 wrong and 64 missed. Reading only the final sentence gains three and loses five. Establish event identity, speaker, delivery step, question and current order before interpreting a paraphrase. Preserve negation, payer, quoted material and conditions.

[Deferred choice](../../agent_v92.py#L2364) checks delivery and shape before [display_row](../../agent_v92.py#L16499) and [deferred_offer](../../agent_v92.py#L16454). Ambiguity can prevent `offer_subject` and `pause_subject` from binding. Changing product or interrupting the sequence can invalidate `offer_deferred`. [The gate](../../agent_v92.py#L16440) may count a completed contact while the choice is open. [432 offer cases](../v91-plan/out/novel.json) retain 168 supported and 152 wrong purchases. [162 continuations](../v91-plan/out/active.json) retain 54 wrong purchases. The [listing experiment](../v91-plan/out/listing.json) gains 60 in 216 cases. Its extra inspection code cannot fit the seven-byte margin. Keep the listing experiment independent of authority and shipping.

[hr_add_note](../../agent_v92.py#L15849), [take_heard](../../agent_v92.py#L13760) and [hr_fresh_need](../../agent_v92.py#L13788) share `musts, told, qty, dropped`. Revisiting a former requirement can improve coverage but also revive stale restrictions. In both the [note](../v91-plan/out/four.json) and [reply](../v91-plan/out/reply-four.json) controls, four stale needs returned. Require an explicit revision chain for both writers and a distinction between repeated words, changed requirements and an actual reinstatement. A resolved choice must never grant checkout permission.

## P1 · Missed purchases and competing explanations

[Individual and grouped history](out/history.csv) and [integrated inputs](../v92-build/out/integrated-source.json) reproduce 331 correct orders, 88 correct declines, 115 missed orders and six unfinished among 540 individual visits. The separate grouped subset gives 48 correct orders, 109 misses and six unfinished among 163 visits. [Terminal callbacks](out/terminal.csv) cover 537 and 160 respectively. Six stop before the relevant callback. The retained trial matches the frozen history. These historical inputs show no measured improvement in missed purchases.

The 115 individual misses divide into 60 one-line, 43 two-line and 12 three-line tasks. Every miss had an optimal SKU visible for each line at some point. In 84 of the 88 mismatched baskets at least one such SKU per line also had a facts dictionary. This does not certify the required value, its timing or freshness. More search pages alone cannot be assumed to fix these outcomes.

| Basket at the decision | Count | Next test |
| --- | ---: | --- |
| Wrong attribute | 88 | 61 fail the material test and 27 also lack approval. Separate missing detail from positive incompatibility and compare alternatives before adding. |
| Correct product and count | 20 | Thirteen pass the simulator's procedure and seven lack permission. Verify whether proof exists for precisely the current action before changing any final veto. |
| Empty | 7 | Prove edit, reread, budget and permission room before trying a replacement. |

[Field terms](../../agent_v92.py#L10433) and [field answers](../../agent_v92.py#L10462) establish the target. [field_details](../../agent_v92.py#L10482) projects observed details into `named_rows`. [field_conflict](../../agent_v92.py#L10515) can see unequal values or an absent match. [hr_candidates](../../agent_v92.py#L14616) already excludes a detected field conflict. [hr_rank](../../agent_v92.py#L14619) and [later selection](../../agent_v92.py#L15512) can see different evidence. Observe owner, target, time and field value at each of these boundaries. A lower price is a competing explanation, but a recorded request cannot establish how the original model compared alternatives.

[1,105 edit records](out/edit-sites.csv) capture knowledge before the response. The [eight caller groups](out/edit-callers.csv) include 760 individual and 345 grouped additions. The replay injects recorded requests through [the outer dispatch](../../agent_v92.py#L12918), [ledger](../../agent_v92.py#L13012) and [Runtime.act](../../agent_v92.py#L2028). The other path enters [rescue_empty](../../agent_v92.py#L11794), [rescue_scoped](../../agent_v92.py#L11799), [rescue_checkout](../../agent_v92.py#L11823) and [rescue_receipt](../../agent_v92.py#L11633) before returning through the same dispatch. All 82 additions from that path in each mode were eligible. A global cart-edit veto could therefore block a productive recovery path.

In the 755 individual additions with terminal callbacks, 181 were initially ineligible. Thirteen successful orders temporarily added 29 ineligible lines and later fixed them. Among the misses, 90 incorrect additions remained. An early mismatch flag existed for 86, only 25 of which had a positively observed conflicting value. Sixty-five lacked an observation and four lacked a target. These sets can overlap. Use [the first affected edit per visit](out/edit-policy.json) to bound the risk of changing each decision. Oracle eligibility is joined after the visit and cannot be used at runtime.

| First flag | Misses reached | Correct orders touched | Correct declines touched | Unfinished touched | Eligible edits touched |
| --- | ---: | ---: | ---: | ---: | ---: |
| Missing or unequal evidence | 94 | 19 | 9 | 6 | 9 |
| Field inequality including absent comparisons | 87 | 13 | 9 | 5 | 0 |
| Explicit observed difference | 28 | 3 | 2 | 3 | 0 |
| Explicit difference with recorded alternative | 28 | 3 | 2 | 3 | 0 |
| Missing detail, target and recorded alternative | 60 | 10 | 7 | 2 | 0 |

All 36 first explicit differences have an alternative that the simulator grades as eligible and optimal. In the grouped subset there are 31 first differences, including 28 misses. A requirement for a recorded alternative alone fails to narrow the risk. In the 66 cases stopped at held-basket equality, explicit differences reach 19 and missing-detail inspection reaches 46. A visit can trigger both rules at different times.

### The last opportunity to recover

| Return site in rescue_plan | Individual misses | Specific next check |
| --- | ---: | --- |
| [Request and fields](../../agent_v92.py#L11664) | 12 | Six empty, four mismatched and two materially correct. Separate objective, amount, unit, named fields and category grammar. |
| [Contact bound](../../agent_v92.py#L11679) | 18 | Of nine that pass the simulator, eight lack matching local consent. Verify actual order scope before reuse. |
| [Operation reserve](../../agent_v92.py#L11685) | 12 | Trace [rescue_room](../../agent_v92.py#L11630), pace, remaining steps and model allowance independently. |
| [Candidate filter](../../agent_v92.py#L11724) | 4 | Inspect dropped lines, missing facts, prices and stock at selection time. |
| [Held basket equality](../../agent_v92.py#L11729) | 66 | Each proposal differs from the current basket and is materially correct. Twenty require approval and 46 do not. |
| [Prior edits](../../agent_v92.py#L11741) | 2 | Final products are correct. Verify the origin of each edit. |
| [Page allowance](../../agent_v92.py#L11756) | 1 | Empty basket with a candidate. Verify coverage before relying on its price. |

Sixty-five of those 66 proposals would change two SKU counts, one would change four. A nominal step allowance exists for reread, applicable approval, checkout and inverse operations. It excludes tool failures, stock changes, extra pages, rollback verification, latency and closing duties. Removing the equality test would leave [history reconciliation](../../agent_v92.py#L11730), [scope comparison](../../agent_v92.py#L11799) and [checkout](../../agent_v92.py#L11823) relying on the old state. [rescue_restore](../../agent_v92.py#L11811) handles a newly populated empty cart. Extending it to arbitrary pre-existing lines requires reversible tools, full snapshots, fresh evidence, bounded rollback and definitive payment state. The 66 cases bound the next investigation. No successful substitutions have been demonstrated by this count.

## Decision boundary

Use the model for words and context that may vary by merchant, including generating a search, recognizing an equivalent phrase, proposing a comparison or identifying a question worth asking. Code owns the currently verified sender, revision, line identity, typed facts, money, budget, approvals, delivery and payment state. If either account contradicts observed facts, look for a current observation that can distinguish the possibilities. Seek a permitted clarification only if it can change the decision and leave room for the remaining duties.

[The v93 plan](../../update-plan-agent-v93-2026-12-22.md) combines the cart-history snapshot with unambiguous product discovery and the minimum tested space reduction. Keep clause interpretation, speaker tracking, tender, payment finality, ranking, replacement, repeated inference and ending policy in independent experiments. The result is a reproducible offline decision with measured costs. Live qualification, main-race gain and generalization to unknown tool contracts remain unmeasured.
