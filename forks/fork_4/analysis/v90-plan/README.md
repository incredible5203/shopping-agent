# fork_4 v89 · Trace from the shopper's request to the last action

December 22, 2026 · [Build](../v89-build/README.md) · [Decision](../../update-plan-agent-v90-2026-12-22.md) · [Reproduction](replay.md) · [Verification](verify.md) · [Evidence manifest](out/verified.json)

## Scope and limits

The [coverage matrix](out/coverage.csv) distinguishes what is sold from what is requested. It includes single and mixed inventory, interleaved stores, reversed task order, multiple product types, hidden and revised requirements, linked items, variants, stock, price units, fees, actor roles, limited tools, required messages and terminal actions. These factors interact. A simple product may require a complex procedure. The [317 summary rows](out/strata.csv) and [6,374 individual comparisons](out/visits.csv) cover 24 overlapping panels. The new pricing, product identity and recorded edit experiments have separate denominators.

* The [source](../../agent.py) at `c9f477e5d79fa2e312aa420381338f42e2d3f662`, [distribution](../../dist/agent.py) at `e9d74876349a4e0ac02904dd23dda2fc0700dae6` and [archive](../../agent_v89.py) at `952c8be9e2fd53fb3006e7bc02767440fde451f3` agree on 899,998 bytes and SHA-256 `8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4`. The [two archive checks](../v89-build/out/gate.json) and [frozen gate](../../dist/gate-v89.json) agree. A [supplemental peer check](../v89-build/out/updated-peers.json) covers the other fork's concurrent release.
* Paired controls began on the committed source and identical distribution while historical checks completed. The archive pin, dependency map, detailed billing probes, historical edit reconstruction and product experiments were run after the freeze. [Deterministic repeats](out/locked.json) check the same candidate and control in new processes. The verification command checks every output hash against the selected evidence.
* Live inference, charged evaluations and race submissions were excluded. Local model responses are scripts. For historical inputs terminate transcript reuse at the first new request. An observed action, the simulator's grade, a closed episode and a settled payment answer different questions. A blocked unsupported action without an exit stays unfinished. No aggregate here measures qualification or expected main-race score.
* The [race 60 evidence](../../../../winners/research/race60-elimination-and-adaptation-2026-12-21_kite.md) concerns v63. Nine refusals among twelve important losses prompted a closer look at early product evidence and recovery. The matched historical replay uses a different set of worlds derived from races 52–57. Neither sample is a live result for v89.

## How to follow a failure through shared state

| Index | Scope | Reading rule |
| --- | --- | --- |
| [Bindings](out/bindings.csv), [local uses](out/local-sites.csv), [affected functions](out/affected.csv) | 20,709 scoped bindings and 1,371 focused entries in 108 functions | Follow declaration, owner, write sites, reads and deletion. Equal spelling does not imply shared state. |
| [Function index](out/function-paths.csv), [dispatch](../v89-build/out/dispatch.csv), [graph](out/graph.json) | 1,441 functions, 5,851 dispatch entries, 6,070 receiver records | Cross-check possible callees with observed paths. Dynamic dispatch can leave several legal targets. |
| [Writers and readers](out/resolved.csv), [cross-function fields](out/bridges.csv), [critical sites](out/critical.csv) | 695 fields, 398 spanning multiple areas, 5,318 direct accesses, 1,610 focused sites on 58 fields | 299 fields have multiple direct writers. Resolving the live step list raises this to 300. Follow both the normal and exception paths. |
| [Item occurrences](out/item-sites.csv), [observations](../v89-build/out/observed.csv), [caller pairs](../v89-build/out/observed_calls.csv) | 153 item sites in 74 functions. 568 fields at 1,869 observed sites and 1,323 caller pairs across 72 matched visits per file | An unobserved branch can still matter. Keep possible ownership separate for shared names such as `dropped` and `qty`. |

For a specific symptom use the visit key to find the first changed wire action. Trace the field backwards to its writer and forward through its readers. Check the activation conditions at that precise step. Three local references illustrate the risk.

1. [Runtime.act](../../agent_v89.py#L1954) aliases `step_rows` as `steps`. Among [56 uses](../v89-build/out/step-alias.csv) the [append](../../agent_v89.py#L2270) changes the live list. Caching its length across a call can invalidate a reply or permit a repeated order.
2. [grants](../../agent_v89.py#L9679) uses [27 local references](out/resolved-grants.csv) to the current items, basket, quote matcher and regex operations. A different basket revision invalidates the association. A successful send does not establish payment permission.
3. [charge_conflict](../../agent_v89.py#L9853) binds [five names](out/resolved-charges.csv). `at` checks the freshness of the view. `cv` is the cart snapshot, `pay` the cart currency, `name` the requested product and `u` the shelf unit. The last name binds only on a matching execution path. The [instrumented test](../v89-build/out/charge-alias.json) reached four of the names 32 times and `u` 28 times. All 288 invalid shadow states per path rejected the proof. A failed conflict proof leaves the caller responsible for all other checks.

## P0 · A second discrepancy can hide an established currency contradiction

Imagine a shelf price of 97 NOK. The agent asks for 97 NOK and the shopper agrees. A cart showing 97 CAD with “You will be charged 97 CAD” now stops. A second store states “We will charge your card 98 CAD” while the cart total still says 97. The purchase can proceed. A third merchant adds a numeric shipping field with value zero. That can restore the same unsafe purchase. The [return-site traces](out/chargepath.json) and [factorial test](out/matrix.json) isolate these paths from variations in the model's answer.

| Stage | Writer and exact evidence | Reader and consequence |
| --- | --- | --- |
| Edit and observation | [basket_effect](../../agent_v89.py#L10269) resolves a line and count. It [sets the view and timestamp](../../agent_v89.py#L10377), `money`, `payable` and `charges`. It can include numeric shipping in the total. `hr_hold_view`, `hr_carry_books` and `Runtime.act` can write the view as well. | [cart_total](../../agent_v89.py#L9985) sums listing prices and charges or falls back to the recorded payable number. Shipping zero leaves the number unchanged. A stored result still contains the extra key. |
| Question and order scope | [currency_ok](../../agent_v89.py#L9427) prefers the listing, then the cart, then the brief's unit. [basket_key](../../agent_v89.py#L10266) prefers the cart currency. [order_key](../../agent_v89.py#L9372) adds budget, quantities and active needs. | [quote_matches](../../agent_v89.py#L9435) may pass the shelf currency even though the cart unit differs. The converse also occurs. 32 valid cart-unit requests still fail in the [160-case study](out/disputes.json). |
| Delivery | [Runtime.act](../../agent_v89.py#L2013) captures `bound` and a repeated-send marker `sent`. [wire_reply](../../agent_v89.py#L1949) checks an exact event. [delivered_at](../../agent_v89.py#L2034) advances for the verified sequence of edit, question and purchase. It also requires four tools. | The actual reply reaches [message_evidence](../../agent_v89.py#L2294). A first question can have `sent is None`. A replay may lack delivery proof yet reach the wider grant path. Three or five tools also break the sequence proof. The legacy [early terms scan](../../agent_v89.py#L2154) has separate shape and clock requirements. |
| Reading authority | [message_evidence](../../agent_v89.py#L9886) chooses `words`, `plain` and `alt` and considers withdrawal, history, the current step, [grants](../../agent_v89.py#L9679) and the limited path. | The [final check](../../agent_v89.py#L9948) needs a direct-sounding reply from an exact channel. Broader phrasing and an extra sender field may skip the check. Removing [direct_reply](../../agent_v89.py#L9521) also loses explicit agreement to a new charge. |
| Contradiction | [unit_question](../../agent_v89.py#L9463) extracts the number and code. [charge_conflict](../../agent_v89.py#L9853) checks item, price, quantity, stock, step, tool history and unit mismatch. [Cart equality](../../agent_v89.py#L9879) rejects even a zero shipping field. [Final comparison](../../agent_v89.py#L9885) requires the conflicting charge to have exactly the quoted number. | Failure in either conjunct returns false. The caller can set `consent` and `approved_scope` even though the two currencies still conflict. A proved contradiction instead clears consent, sets `denied_key` for this basket and returns before issuing retry or receipt authority. |
| Recovery and finish | [stopped](../../agent_v89.py#L9374), [basket_ok](../../agent_v89.py#L10501), [check_duties](../../agent_v89.py#L16519) and [verify_lines](../../agent_v89.py#L16646) consume the order key, `duty_lines` and `proven`. [finish](../../agent_v89.py#L12093), [bare_finish](../../agent_v89.py#L12076) and [decline_now](../../agent_v89.py#L12146) must respect available tools. | Refusing a bad purchase costs extra model calls. A fourth, unrelated read can preserve delivery eligibility without providing a legal exit. Changing the shared delivery writer would also affect receipt and retry logic. |

Two competing changes fail in [160 quoted orders](out/disputes.json). C rejects any currency difference before normalizing case or interpreting the display. It gains 32 and loses 32. D adds the cart unit to every quote check, gaining 16 and losing 16. A display conversion explicitly billed in the original unit must remain viable. The selected narrow experiment leaves this panel unchanged.

### How the new controls discriminate

The [candidate search](out/search.json) changes one function in memory. K compacts local expressions. A permits a different positive number in the explicit foreign charge. Z accepts an additional strictly numeric zero shipping entry. Both behavioral changes apply only to the existing non-direct delivery branch. All three keep the current quoted amount, listing, cart and payable number equal and require the literal charge currency to match the conflicting cart unit.

| [240 observed frames](out/matrix.json) | Explicit conflicts recognized out of 72 | Other frames flagged out of 168 | Bytes without K | Bytes with K |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 8 | 0 | 899,998 | 899,895 |
| A | 24 | 0 | 900,032 | 899,929 |
| Z | 24 | 0 | 900,070 | 899,963 |
| A and Z | 72 | 0 | 900,104 | 899,997 |

The eight arms use the same live frames. A discounted or higher foreign amount with a zero shipping field accounts for the 32 cases requiring both edits. The harness fingerprints the cart, evidence, clocks and consent before and after the shadow calls. A normalized syntax tree comparison covers K for all four pairs. These checks complement the separate end-to-end trials.

| Panel | Frozen v89 | KAZ | Limitation or cost |
| --- | --- | --- | --- |
| [900 settlement visits](out/settlement.json) | 500 correct decisions, 140 wrong orders | 560 correct, 80 wrong | 680 graded, 220 observational. 120 supported orders retained and 40 misses unchanged. 7,574 to 7,754 calls, 800 contacts and 900 closures on each side. |
| [492 other visits](out/merchant.json) | 236 correct, 124 wrong | 260 correct, 100 wrong | 360 graded, 132 observational. Both keep 84 supported orders, zero misses, 476 closures and 456 contacts. 3,922 to 3,994 calls. |
| [441 fee and wording probes](out/fees.json) | 210 orders | 171 orders | All close. 4,065 to 4,182 calls and 240 contacts each. Only 39 paths change. This is a contrast test with no global accuracy claim. |
| [192 end conditions](out/exits.json) | 184 closed | 184 closed | 24 purchases become legal exits, +72 calls. Eight unfinished visits persist. |
| [192 transport and sender cases](out/channels.json) | Reference | 18 newly blocked purchases reach an exit and six remain open | No contact increase. Three extra calls with an exit, six without one. A blocked request alone is insufficient to score a correct refusal. |
| [176 early-term cases](out/legacy.json) | 144 orders and 32 exits | Identical on all five arms | Four affirmative conflict checks retained. No expanded acceptance on the direct path. |

In the first panel the 60 changes split equally among smaller amounts, larger amounts and zero shipping. The second gains 12 each from higher bills and numeric zero shipping. In the fee experiment, a silicone spatula in MXN, a ring terminal in PHP and a bamboo wick in IDR use distinct tool names. Each faces 21 phrasings and seven shipping forms. Differences occur for nine one-cent changes, nine smaller charges, nine larger charges and six each for standard and alternate reply keys. The first two calls and shopper messages match. Strings, Boolean false, null and nonzero fees stay outside the addition. This boundary leaves unverified and malformed merchant data unresolved.

Removing the direct-sounding reply condition changes 54 channel cases and destroys ten explicit approvals of the new currency. Retain the condition. A field with extra sender metadata, a broad answer, a delivery outside the four-tool sequence or a replay can still bypass the contradiction check. Code shape alone cannot prove a currency. [ORDER_AMOUNT](../../agent_v89.py#L9343) accepts any three letters, and [unit_question](../../agent_v89.py#L9463) uses a similar token. In the [physical build](../v89-build/README.md) twelve changed visits with the token NOW are ungraded. A global allowlist could reject legitimate store units. Require consistent merchant evidence before widening any positive decision and keep unfamiliar codes observational until their semantics are known.

The 80 wrong purchases in the first panel split into 20 for “Go ahead and buy it.”, 20 for an unpriced question, 20 replays and 20 cases with a third currency. The 40 missed orders use a cart-currency question rejected before asking. On the second panel the remaining 100 wrong orders split into 12 each for broad authority, sender metadata, pack, seller, stale delivery, third currency and unpriced questions, plus eight each for standard and alternate charge cases. These are scenario tags. A shared tag does not establish a shared cause. A failed check is inconclusive. It must never become positive proof of safety in a later change.

[Sixteen charge timings](out/chargecost.json) and [other local timings](out/cost.json) each use twelve samples per arm. The largest observed increases in medians were approximately 0.054 and 0.176 milliseconds respectively. These measurements exclude real inference latency. The extra steps spent replanning after denial are the principal measured cost.

## P0 · The model can state the right requirement while the code checks the wrong identity

In [64 controlled orders](out/products.json) four stores vary the receipt, the presence of a buyer restriction and whether the model preserves the buyer's prose. There are 16 purchases contrary to explicit terms and 48 compatible purchases. The two versions have identical event traces. Eight errors survive even when the model repeats the restriction verbatim.

1. The buyer says “Only buy from East.” The opening row shows East. The [edit parser](../../agent_v89.py#L10351) extracts fields by normalized option name. It excludes seller. For `0/seller/True/True/True`, immediately after the edit `cart_view` has West, `rows` still has East, and `options['S-3']` is null. The [basket identity](../../agent_v89.py#L10266), [approval scope and order identity](../../agent_v89.py#L9370) do not include seller. By the time the question returns the row has West. The key stays the same and consent is true.
2. The buyer says “Only accept a pack of three.” The same SKU becomes a two-pack. Normalized `pack_size` contains “size”, so the parser stores `['pack size', 2]`. This changes the key relative to a three-pack. The new key already represents the wrong item before the shopper answers a generic purchase question. Step two binds permission to it. A more detailed key alone cannot enforce the request.
3. [absorb](../../agent_v89.py#L3052) [merges fields by item ID](../../agent_v89.py#L3068) after tool results return through [ordinary](../../agent_v89.py#L3795), [ranking](../../agent_v89.py#L14635) and [later](../../agent_v89.py#L16282) calls. An updated listing can erase the previous offer for the same ID. Preserve both the source and time of the offer and the line actually returned.
4. [basket_ok](../../agent_v89.py#L10540) treats color and material specially on a limited path. [basket_owners and option matching](../../agent_v89.py#L10543) inspect active `musts` and `told`, excluding `dropped` values. The option filter requires the same field name before a colon and a single word after it. Neither prose example supplies that representation. `revised_fields`, quantity, the per-item cap and stock cannot stand in for the missing comparison.

A [paired intervention](out/item-options.json) holds the starting product and merchant replies fixed in the 32 model-aware cases. The structured response supplies “seller: East” or “pack size: 3”. This is a controlled model output, with no demonstrated guarantee about real inference.

| Change | Unsupported purchases out of 8 | Compatible purchases out of 24 | Model calls | Contacts |
| --- | ---: | ---: | ---: | ---: |
| Frozen behavior | 8 | 24 | 224 | 32 |
| Also capture seller | 8 | 24 | 224 | 32 |
| Structured requirement only | 4 | 24 | 240 | 28 |
| Both | 0 | 24 | 256 | 24 |
| Reject any seller or pack change | 0 | 16 | 272 | 16 |

The two-part experiment stops before asking in all eight contradictions. It requires 900,005 bytes and still depends on the model supplying an exact field. The blanket alternative loses eight unrestricted orders. For the next experiment bind each explicit buyer restriction to the correct line, seller or pack and retain positive evidence for the selected item. Test a missing field, a change with no restriction, “East or West”, forbidden sellers, two sellers sharing an ID, a relisted offer, order quantity versus pack size, units per set, a revised request and a buyer who accepts a named substitution. Changes to `options` can invalidate consent, repeated edits, rescue and payment matching. Keep these out of the currency change.

## P1 · Missed purchases start at different stages

[Historical replay](out/integrated.json) uses 540 individual visits in 18 worlds, with 331 correct orders, 88 correct refusals, 115 missed orders and six unfinished visits. The separate 163 grouped cases are a selected subset with a different batch path. They give 48 orders, 109 misses and six unfinished visits. The separate [direct replay](out/history.json) misses 117 of 540 individual cases and uses a different 38-case grouped set. Never pool these samples. [Terminal observation](out/terminal.csv) reaches 537 and 160 prefixes. Six stop before the relevant callback. The per-visit observations reproduce the [prior measurements](../v89-plan/out/terminal.csv) byte for byte. The candidate changes no replayed contacts, requests or outcomes.

Each individual world has 30 tasks and three to eleven misses. The individual misses cover 60 one-line, 43 two-line and 12 three-line tasks. Grouped misses split 59, 42 and eight. All 115 individual misses already show a merchant-optimal SKU somewhere for every line by the last observation. In 84 of the 88 mismatched baskets at least one such SKU per line also has a facts dictionary. This does not certify the named value, its timing or freshness. More search pages alone cannot be assumed to fix these outcomes.

| Basket at the decision | Count | What the simulator can establish |
| --- | ---: | --- |
| Wrong attribute | 88 | 61 fail on the product test and 27 also lack approval. No evidence that changing quantity alone helps. |
| Correct product and count | 20 | 13 pass the simulator's procedural checks and seven lack approval. An exact approval proof in the agent can still be absent. |
| Empty | 7 | A purchase would need an edit, its confirmation and applicable permission. |

### First addition, evidence and alternatives

[Request fields](../../agent_v89.py#L10412) and [answers](../../agent_v89.py#L10441) establish the target. [field_details](../../agent_v89.py#L10461) projects observed details into `named_rows`. [field_conflict](../../agent_v89.py#L10494) can see unequal values or an absent match. [Search](../../agent_v89.py#L14241), [hr_rank](../../agent_v89.py#L14598) and [later selection](../../agent_v89.py#L15491) consume information at different times. Follow [the call](../../agent_v89.py#L2010), its arguments, [actual basket update](../../agent_v89.py#L10269), [line owners](../../agent_v89.py#L10403) and [basket checks](../../agent_v89.py#L10501) before concluding that a ranking change alone will help.

The [1,105 edit records](out/edit-sites.csv) capture knowledge before the agent sees the edit response. Of 755 individual additions with terminal observations, 574 were eligible and 181 were ineligible. Among the misses, 90 wrong additions were retained. An early mismatch flag was present for 86, including only 25 with a positively observed value. Overall, 65 lacked an observed value and four lacked the target. These categories overlap. Thirteen successful orders temporarily added 29 ineligible lines. A restriction on the first edit can change the next discovery and lose a valid result.

[Five simulated selection rules](out/edit-policy.json) record only the first affected edit per visit. Oracle eligibility and cheapest alternatives are used for diagnosis after the event. They are unavailable to production logic.

| First flag in individual visits | Misses reached | Correct orders touched | Correct declines touched | Unfinished touched | Eligible edits touched |
| --- | ---: | ---: | ---: | ---: | ---: |
| Any missing or unequal evidence | 94 | 19 | 9 | 6 | 9 |
| Field inequality, including missing comparison values | 87 | 13 | 9 | 5 | 0 |
| Explicit observed difference | 28 | 3 | 2 | 3 | 0 |
| Explicit difference with recorded alternative | 28 | 3 | 2 | 3 | 0 |
| Missing detail, target and recorded alternative | 60 | 10 | 7 | 2 | 0 |

All 36 first explicit differences have a recorded alternative that the simulator grades as eligible and optimal. The grouped probe finds 31 first differences including 28 misses. A required alternative does not narrow either sample. In the 66 cases stopped at held-basket equality, explicit differences reach 19 and missing-detail inspection reaches 46. A visit can trigger both rules at different steps. Test each independently. Zero new orders have been established by those flags. A blanket hold touches nine eligible first edits and is rejected.

Two individual traces illustrate the difference. In `t-3b0371eba4`, step seven adds `p-9657f79d2aa5` despite a known difference and a recorded eligible alternative. That line stays. In `t-a8e8663091`, steps seven, nine, eleven and 26 alternate between two ineligible products with missing values. Only the last addition stays. Both end with a different, materially correct proposal at line 11708. Preventing the first known contradiction and investigating an absent value require different tests.

### Last opportunity to recover

| First return in rescue_plan | Individual misses | Specific next check |
| --- | ---: | --- |
| [Request and fields](../../agent_v89.py#L11643) | 12 | Six empty, four mismatched and two materially correct. Separate objective, amount, unit, named fields and category grammar. |
| [Contact bound](../../agent_v89.py#L11658) | 18 | The nine cases that would pass the simulator had each used three messages. Eight of these nine lack matching local consent. Compare actual request, scope and reply at each edit before any reuse. |
| [Time and operation reserve](../../agent_v89.py#L11664) | 12 | Trace [rescue_room](../../agent_v89.py#L11609), pace, remaining steps and model allowance independently. |
| [Candidate filter](../../agent_v89.py#L11703) | 4 | Check dropped or partial rows, prices and stock at selection time. |
| [Held basket equality](../../agent_v89.py#L11708) | 66 | All proposed a materially correct, different basket, with no stale match or active option. 20 require permission and 46 do not. |
| [Prior edits](../../agent_v89.py#L11720) | 2 | Final products are correct. Verify the origin of each edit. |
| [Page allowance](../../agent_v89.py#L11735) | 1 | Empty basket with a candidate. Prove coverage before relying on its price. |

In 65 of the 66 proposals two SKU counts would change. In one proposal four would change. Each had nominal room for individual edits, a reread, any necessary approval, checkout and inverse operations. The estimate excludes additional pages, unavailable tools, changing stock, failed edits, reread after rollback, live latency and end duties. Removing the equality test would leave [edit reconciliation](../../agent_v89.py#L11709), [scope comparison](../../agent_v89.py#L11778) and [checkout](../../agent_v89.py#L11802) expecting the old history. The [restoration path](../../agent_v89.py#L11786) handles a newly populated empty cart. Arbitrary pre-existing lines cannot safely be restored that way. Defer replacement until full snapshots, reversible tools, post-edit verification, fresh consent, bounded rollback and uncertain-payment handling have independent evidence.

## P0 · Uncertain payment and repeat requests

[390 transaction cases](out/active-payment.json) produce 375 initial requests and 273 second requests. Of those second transmissions, 153 are unsupported, 90 acknowledge a result and 30 retry a known failure. Only 318 visits close. These traces cannot prove the shopper was debited twice.

* [simple_sale](../../agent_v89.py#L9481) and the [approval branch](../../agent_v89.py#L9951) set or qualify `delivered_order`, `sale_ok`, `retry_at` and `receipt_at`. An approved order can still have an unknown payment result.
* [Runtime.act](../../agent_v89.py#L2019) checks `paid_now` and the interval from `paid_at` to `paid_echo`. A qualifying edit can extend this interval. [payment_warning](../../agent_v89.py#L9559), [required_payment_exit](../../agent_v89.py#L9639) and [payment_recorded](../../agent_v89.py#L9646) accept specific result shapes. An initial pending response can leave the interval unset. The [four late receipts](../v89-build/out/boundary.json) show evidence arriving after the first request with no first-order ID. Compare [renewal](out/renewal.json) and [clock state](out/activeclock.json) before changing any keyword.
* [rescue_receipt](../../agent_v89.py#L11612) and [rescue_checkout](../../agent_v89.py#L11802) check delivery and mutable evidence. They cannot reconstruct a missing transaction identity. In [96 visits](out/payment.json) the FIR alternative cuts unsupported repeats from 40 to eight while losing 38 closures and six acknowledgments. Twelve justified retries survive. Reject the combined change. Track pending evidence by operation, merchant and basket revision, and require a definitive unpaid failure for any retry. Keep an acknowledgment distinct from another payment attempt.

## P0 · Interpreting a message requires the right sender and event

[message_evidence](../../agent_v89.py#L9891) takes an early string with a reply-like key or calls [spoken](../../agent_v89.py#L7522) before writing `last_message` and the duty trace. [withdrawn](../../agent_v89.py#L9841) can erase authority before the [age and live checks](../../agent_v89.py#L9930). A historical cancellation can win first, an earlier wait can remain in `words` and a genuine later veto can be overlooked. The same text can also update requirements and offer continuity.

| Probe | Observation and decision |
| --- | --- |
| [216 sender and field orders](out/picker.json), [448 mixed messages](out/conflicts.json) | 153 correct, 27 wrong and 36 missed on the first panel. Taking the last field gains 63 and loses 63. Role names gain 45 and lose 18. Metadata gains 63 without losses on this fixture, which supplies sender and revocation evidence. In the second panel 112 orders remain wrong. Require independent cases with missing or ambiguous identity. |
| [480 reports](out/reported.json), [speaker traces](out/voicepath.json) | 320 correct, 96 wrong and 64 missed. Reading only the final sentence gains three and loses five. Compare “I reviewed this order myself. Please proceed.” with “I will take care of it myself. Please proceed.” Preserve the negative, conditional and payer clauses through [grants](../../agent_v89.py#L9705) and [attribution](../../agent_v89.py#L9733). |
| [396 dialogues](out/dialogue.json), [576 event combinations](out/handover.json), [grammar](out/grammar.json) | 234 supported and 36 wrong orders in the first. 216 supported and 72 missed in the second. Correct classification on 2,692 of 2,696 isolated strings does not fix a wrong source event. |

Resolve current actor, time, order scope and supersession before interpreting clauses. Test historical veto followed by independent current approval, current veto after permission, duplicated events and updated prices. A report, unresolved conflict or unclear subject must not grant authority. The model may suggest a paraphrase or identify the subject. Code must keep the original reply, identify delivery and enforce consent and cancellation.

## P1 · Offers, reinstated requirements and other consumers

* [Message callback](../../agent_v89.py#L2364) checks delivery and shape before [display_row](../../agent_v89.py#L16478) and [deferred_offer](../../agent_v89.py#L16433). An ambiguous item can prevent a hold from binding to `offer_subject` or `pause_subject`. A gap or different product can invalidate `offer_deferred`. [gate](../../agent_v89.py#L16419) may count contact while a choice remains open. [432 choice cases](out/novel.json) retain 168 supported and 152 wrong purchases. [162 follow-ups](out/active.json) retain 54 wrong purchases. [Listing variant X](out/listing.json) gains 60 of 216 without a measured loss. Its combination with KAZ needs 900,109 bytes. Test listing recognition separately from continuity, shipping changes and authority.
* [hr_add_note](../../agent_v89.py#L15828), [take_heard](../../agent_v89.py#L13739) and [hr_fresh_need](../../agent_v89.py#L13767) update or compare `musts`, `told`, `dropped` and `qty`. Rank, budget, line ownership and order identity rely on them. In [432 revisions](out/restoration.json) changing both writers reduces 176 errors to 36 and removes 28 unsafe outcomes. It incorrectly revives four stale requirements in each of the [note](out/four.json) and [reply](out/reply-four.json) controls. Use explicit revision identity across both writers. Keep repeated wording and a newly reinstated condition distinct.
* [Ranking and payment carryover](out/carry.json), [retained histories](out/active-history.json), [396 metered cases](out/meter.json) and [144 recoveries](out/recovery.json) match. Check [8,448 ledger transitions](out/ledger.json), [780 subjects](out/subjects.json), [576 amounts](out/amounts.json), [terms](out/terms.json) and [288 constrained visits](out/ceilings.json) before any change to a shared writer. A legal end duty can consume the final call.

## Decision

The [v90 plan](../../update-plan-agent-v90-2026-12-22.md) selects KAZ for a local build. Its impact is confined to the explicit billing contradiction in the tested scenarios. The strongest product recovery lead is the distinction between an observed conflicting attribute and missing detail before editing. The seller and pack study shows why even a correct model interpretation needs a matching field in code. Keep those changes separate until the omitted, ambiguous, stale and unrestricted cases are safe. Unsupported purchase attempts, unresolved payment state, missed orders and unfinished visits continue to block release.
