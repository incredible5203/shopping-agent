# fork_4 v90 · Where the item, approval and transaction diverge

December 22, 2026 · [Frozen source](../../agent_v90.py) · [Build](../v90-build/README.md) · [Decision](../../update-plan-agent-v91-2026-12-22.md) · [Reproduce](replay.md) · [Verify](verify.md) · [Manifest](out/verified.json)

## Scope and evidence

[Coverage](out/coverage.csv) separates world mix, inventory, request, evidence, tool contract and final duty. One simple product can require a complex approval and settlement sequence. The individual history spans 18 worlds, requests for one to three lines, multiple quantities and hidden constraints. Grouped replay is a selected subset. Reversed and interleaved merchant visits exercise continuity. Mixed inventory, variants, fees, approvals, corrections, unexpected envelopes, limited contacts and stores without an exit have separate controls. [Per-store results](out/strata.csv) and [6,374 paired visits](out/visits.csv) cover 24 overlapping controls. The product, payment, cart refresh and first-edit studies below have their own denominators. Do not combine them into a race score.

* The [source](../../agent.py) at `c3054725249809ceacac5ee1f4dbaa36e8966f5d`, [distribution](../../dist/agent.py) at `231ecb517be86a590a2dccab5a02a71397cfaece` and [archive](../../agent_v90.py) at `09f1de966ea8e2e2b10f5baca410af632098cb12` agree on 899,997 bytes and SHA-256 `943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac`.
* Development experiments began against identical source and distribution while the historical checks ran. The final review binds these bytes to the committed archive, verifies the two archive reports and joins the frozen history to actual call paths. Trial code exists only in the [reproduction recipe](replay.md). A store and model double execute actual agent methods. An action transmitted to the double, a local terminal flag, a simulated grade and a real purchase have different meanings. There was no live evaluation.
* The replay stops crediting recorded inference when a model request changes. Independent replies after divergence come from a deterministic simulation. Keep inputs inspected here as development checks. Reserve unseen tests for the physical build. A count of prevented purchases includes unresolved exits wherever the closure column says so.

## Following the state

| Evidence | What it resolves |
| --- | --- |
| [Bindings](out/bindings.csv), [focused uses](out/local-sites.csv), [affected functions](out/affected.csv) | 20,704 bindings across scopes with 1,366 focused entries in 108 functions. Follow each assignment, read, overwrite and deletion by owner. Equal names in two comprehensions or components need separate evidence. |
| [Function index](out/function-paths.csv), [dispatch](../v90-build/out/dispatch.csv), [graph](out/graph.json) | 1,441 functions, 5,851 dispatch entries and 6,071 receiver records. Compare possible callees with observed paths before assigning a cause. |
| [Writers and readers](out/resolved.csv), [cross-function fields](out/bridges.csv), [critical sites](out/critical.csv) | 695 fields, 398 spanning multiple areas and 5,318 direct accesses. 299 have multiple direct writers. Resolving the step alias raises the count to 300. The focused trace has 1,611 entries for 58 fields. |
| [Item occurrences](out/item-sites.csv), [observations](../v90-build/out/observed.csv), [callers](../v90-build/out/observed_calls.csv) | 153 item references in 74 functions. 568 fields at 1,869 observed sites and 1,323 caller pairs in 72 matched visits per file. Absence from the trace gives no assurance about an unvisited branch. |

For a visit, start with the first differing action, read the field as it stood at that step and follow it back to every possible writer. Then check all later readers, including the recovery and final action. Several easily confused references matter directly.

1. [Runtime.act](../../agent_v90.py#L1954) aliases `step_rows` as `steps`. Among [56 references](../v90-build/out/step-alias.csv) the [append](../../agent_v90.py#L2270) changes the live list. [recorded](../../agent_v90.py#L11592) compares the reply step, environment step and current list length. A cached length across a call can invalidate an actual receipt.
2. [grants](../../agent_v90.py#L9679) uses [27 local references](out/resolved-grants.csv) to the current items, basket, quote matcher and regex operations. A different basket revision invalidates the association. Step count and delivery prove no authority by themselves.
3. [charge_conflict](../../agent_v90.py#L9853) binds [five names](out/resolved-charges.csv). `at` checks the freshness of the view, `cv` is the cart snapshot, `pay` the cart currency, `name` the requested product and `u` the shelf unit. The [instrumented test](../v90-build/out/charge-alias.json) reached four of the names 32 times and `u` 28 times. All 320 invalid shadow states per path rejected the proof. A failed conflict proof leaves the caller responsible for all other checks.
4. [Local substitutions](out/locals.csv) resolve every affected local in both versions of the two changed functions. The data result in the runtime and the nested observation in the basket parser have separate scopes. The independent [method comparison](out/search.json) reverses local substitutions on the parsed tree for the four pairs. It requires identical trees, including comprehension scope, field names, literal keys and every branch. The candidate's singular `line_hold` belongs to the current agent. The existing plural [line_holds](../../agent_v90.py#L9366) counts other activity. Mixing them would conflate a specific contradiction with a count.

### Interacting writers

| Value | Writers and readers | Consequence for the proposed change |
| --- | --- | --- |
| `cart_lines`, `options`, `money`, `payable`, `charges` | [CartLines._state](../../agent_v90.py#L10027) and [basket_effect](../../agent_v90.py#L10268) own the ordinary assignments. The line map has 61 readers. | A substituted item can preserve both ID and total. Keep the actual quantities, options, stock and price. Avoid overwriting the merchant's line with the desired value. |
| `cart_view`, `cart_seen_at` | Five writers include [hr_hold_view](../../agent_v90.py#L16131), [hr_carry_books](../../agent_v90.py#L16342) and the [invalid read path](../../agent_v90.py#L2276). Seven and eight readers respectively. | A snapshot can move independently of the parsed lines. Restoration requires a real receipt for the active line. Test batched reads, stale views and repeated edits separately. |
| `unclear`, `checked_at` | Four writers and 12 readers for uncertainty. [take_note](../../agent_v90.py#L3805) and the runtime can invalidate a basket independently. Five writers, including [amend](../../agent_v90.py#L9772), affect the one read gate in [basket_ready](../../agent_v90.py#L10596). | Never clear another reason for uncertainty. Resetting the read gate could repeat an inspection, consume the end reserve or incorrectly rehabilitate a stale basket. |
| `consent`, `denied_key`, `approved_scope` | Consent has five writers and ten readers. The runtime, initial state, amendment, [withdrawal](../../agent_v90.py#L9841) and message handling share responsibility. | A corrected line still needs the applicable approval. Rebinding old consent to a new basket can also permit a retry. Check authority, duty evidence, transaction identity and contact count independently. |

## P0 · The confirmed item can differ from the requested one

In [64 controlled orders](out/products.json), four stores vary the receipt, the buyer's restriction and whether the model preserves that restriction. V is the frozen v90 behavior. Sixteen changed purchases conflict with explicit terms, including eight where the model repeats the requirement correctly. The remaining 48 purchases are compatible. The first fault can occur before a question is ever sent.

1. For `0/seller/True/True/True` the shopper says “Only buy from East.” The opening row shows East. The [edit parser](../../agent_v90.py#L10350) extracts option-like attributes by normalized name. It excludes seller. Immediately after the edit, `cart_view` has West, `rows` still has East and the options entry is null. The [basket identity](../../agent_v90.py#L10265), [approval scope and order identity](../../agent_v90.py#L9370) omit seller. The row later shows West. The key stays the same and consent is present.
2. For the pack control the shopper says “Only accept a pack of three.” The SKU still has quantity one but now contains two units. Normalized `pack_size` contains “size”, so the parser stores a pack option with value two. The key changes relative to the three-pack control. It already describes the wrong item when a generic purchase question binds permission to it. Adding fields to the key alone cannot enforce the request.
3. [absorb](../../agent_v90.py#L3052) [merges fields by item ID](../../agent_v90.py#L3068) after [ordinary](../../agent_v90.py#L3795), [ranking](../../agent_v90.py#L14634) and [later](../../agent_v90.py#L16281) calls. An updated listing can erase the previous offer for the same ID. The comparison must preserve the evidence from before that merge. [note_seen](../../agent_v90.py#L2448) tracks observations and opened pages separately.
4. [basket_ok](../../agent_v90.py#L10500) checks selected color and material conditions and delegates ownership to [basket_owners](../../agent_v90.py#L10402). The option filter consumes active `musts` and `told`, excluding `dropped` values. It expects a named field and a colon. Neither prose example supplies that representation. `revised_fields`, quantity, the per-item cap and stock cannot stand in for seller or pack size.

[Controlled interventions](out/item-options.json) hold the opening product and actual replies fixed across 32 model-aware cases. The structured response supplies “seller: East” or “pack size: 3”. This is a controlled model output. A real model need not emit that representation.

| Intervention | Wrong purchases of 8 | Compatible purchases of 24 | Calls | Contacts |
| --- | ---: | ---: | ---: | ---: |
| V | 8 | 24 | 224 | 32 |
| Capture seller in options | 8 | 24 | 224 | 32 |
| Structured interpretation only | 4 | 24 | 240 | 28 |
| Both | 0 | 24 | 256 | 24 |
| Reject any seller or pack change | 0 | 16 | 272 | 16 |
| Direct comparison, with either model representation | 0 | 24 | 256 | 24 |

The combined option and model experiment needs 900,004 bytes. The blanket rule loses eight unrestricted orders. Retain the buyer's exact language as the source for narrow hard constraints. A model may propose an interpretation, search term or alternative. It cannot grant an exception, supply a missing receipt value or turn a generic yes into agreement to a substitution.

### Why checking one receipt fails

[Runtime.act](../../agent_v90.py#L2402) passes the tool result to [CartLines.basket_effect](../../agent_v90.py#L10268). After the parser validates line identity, quantity, options, price, currency and charges it [clears the prior uncertainty](../../agent_v90.py#L10397) and recomputes the total. [cart_total](../../agent_v90.py#L9984) returns no amount when uncertain. [basket_ready](../../agent_v90.py#L10596) can use an optional reader once if `checked_at` is unset, time permits and the reader needs no arguments. A successful read therefore erases a one-shot warning even when the seller still conflicts or the field has disappeared.

In the following tables B is a basket edit, R a read, Q a shopper contact, P an order request and X the available exit. A path documents calls to the merchant. The simulator records closure independently.

| [72 complete read paths](out/reread.json) | Compatible BQP | Read then BRQP | Read then BRX |
| --- | ---: | ---: | ---: |
| V | 48 | 0 | 0 |
| First edit only | 48 | 18 | 6 |
| Held contradiction with verified recovery | 48 | 6 | 18 |

V also orders immediately in all 24 conflicting cases. The first intervention correctly accepts six real corrections but wrongly resumes six unchanged and six missing results. Six partial reads stop. [96 shadow observations per arm](out/refresh.json) isolate the overwrite in the parser without charging a second real request. A refusal, old reply, partial view, absent line or omitted field supplies no restoration. The independent [78 read paths](out/integrity.json) expose a second cause. An exact restored field can coexist with `ok=False`, `accepted=False` or an explicit error. The loose hold resumes all 18 of those. The final candidate requires the current recorded event, no existing uncertainty, no recognized refusal or error, the same held SKU and a single receipt row with the original type and value. It closes 66 via BRX and preserves 12 BRQP results, including exact valid reads without an explicit success flag. A BRX path uses 12 simulated calls and no contact. A BRQP path uses seven calls and one contact.

The hold stores only the SKU, field and witnessed value. It stops reuse of the disputed basket via `unclear`, which also affects the basket key, total, consent matching and duties. Clearing the hold authorizes nothing. Keep the normal price, consent and final checks. The experiment covers an initial restriction on a single unit, an unambiguous original listing and an explicit contradictory field. Multiple sellers under a shared ID, renamed fields, genuinely equivalent strings, revisions or seller changes after correction, reconciling removed and re-added SKUs, further edits and nested failure envelopes remain open. A different case or representation on the second read can still cost a valid order. There is no general ledger of changes.

### Gains and costs by format

| Panel | Supported purchase preservation | Changes |
| --- | --- | --- |
| [64 product cases](out/products.json) | 48 of 48 for every selected subset | Seller and pack independently stop eight each. Together stop 16. Calls rise from 448 to 512, contacts fall from 64 to 48. All close. |
| [492 retail visits](out/retail.json) | 84 of 84, 21 per store | 260 to 284 correct of 360 graded, 100 to 76 wrong. Twelve seller and twelve pack cases change. 476 closures retained. Calls rise from 3,994 to 4,090 and contacts fall from 456 to 432. |
| [636 further visits](out/identity.json) | 204 of 204, 68 per store | 120 unsafe purchases stopped. Calls rise from 4,428 to 4,908, contacts fall from 582 to 462. 108 newly use an exit. Twelve newly remain unfinished. |

The third panel uses silk ribbon, lens cloth and a steel collet with different currencies and tool names. Each store has 212 visits, 108 graded, 40 unsafe purchases prevented and four new unfinished visits. All 120 changed paths share the first action and the first three inference requests with V. Each costs four extra simulated calls. All 12 open paths have no legal exit with either three tools or a fourth unrelated read. Count 324 matching order decisions separately from 624 completed visits. The 312 observational cases include incomplete product evidence, ambiguous wording, noncanonical field names and unusual transport. Their equal traces do not establish correctness. The agent still lacks a safe general response when a store supplies no way to close.

## P0 · Settlement still depends on which evidence reaches the check

[Approval](../../agent_v90.py#L9935) is a chain of decisions. [currency_ok](../../agent_v90.py#L9427) can select the listing's currency first. [basket_key](../../agent_v90.py#L10265) prefers the cart currency. [quote_matches](../../agent_v90.py#L9435) and [unit_question](../../agent_v90.py#L9463) establish the unit and number in the question. [Runtime.act](../../agent_v90.py#L2013) records the current scope and send history. [wire_reply](../../agent_v90.py#L1949), the transport and tool checks determine [delivered_at](../../agent_v90.py#L2038). [message_evidence](../../agent_v90.py#L9885) can accept a grant without reaching [charge_conflict](../../agent_v90.py#L9947) if the reply lacks the expected shape. A positive contradiction clears `consent` and binds `denied_key` to this order. A missed one can lead to `approved_scope`, then purchase or payment recovery.

The [240 frame contrasts](out/matrix.json) recognize all 72 targeted contradictions in every product trial arm. In v90 the explicit charge can have a different positive number and the receipt may add numeric zero shipping on the verified delivered path. The earlier purchase question, listing price, computed total and payable number must still agree. This handles a quoted 97 NOK, a cart denominated in CAD with numeric total 97 and an explicit charge of 98 CAD. It does not choose which number is payable, translate an exchange rate or grant new authority.

| Evidence | Earliest remaining fault | Separate experiment |
| --- | --- | --- |
| [900 visits](out/settlement.json), [return sites](out/chargepath.json) | 560 correct among 680 graded, 120 supported. Four groups of 20 unsafe orders remain. Extra receipt content breaks equality, missing listing price breaks the monetary proof, a third currency cannot be reconciled, and replayed delivery lacks current evidence. Forty valid purchases fail in the two groups asking in the cart currency. | Record the source, event, unit and purpose of every amount. Compare original-unit display, charged amount, changed terms, explicit shopper reapproval and unknown tender separately. Preserve refunds, corrections, budget and price cap. |
| [160 disputes](out/disputes.json), [441 fee cases](out/fees.json) | C rejects unit differences before resolving display or case and gains 32 while losing 32. D adds the cart unit globally, gaining and losing 16. The fee panel stays identical, including 240 contacts and 4,182 calls. | Reject both global rules. Require affirmative evidence for a new quoted unit. Separate final payable from tax, discount, shipping, alternate display and unpriced components. |
| [600 merchant visits](out/merchant.json) | 84 wrong, 72 supported, 580 closed. Broader text, extra sender metadata, stale replies, an unrelated third unit and absent listing price each account for 12 wrong orders. Tool-count changes account for the remaining 24. | [Channel experiment](out/channels.json) loses ten explicitly authorized orders when delivery eligibility expands. A change to this shared writer also changes retry and receipt behavior. Isolate negative financial evidence from positive receipt authority. |
| [192 end controls](out/exits.json), [176 earlier controls](out/legacy.json) | Available tools and remaining steps determine whether refusing the purchase closes the task. Four earlier holds persist. [check_duties](../../agent_v90.py#L16518) and [verify_lines](../../agent_v90.py#L16645) rely on the current order key and duty evidence. | Test [finish](../../agent_v90.py#L12092), [bare_finish](../../agent_v90.py#L12075) and [decline_now](../../agent_v90.py#L12145) against actual tool contracts. No invented exit, extra contact, invented receipt or purchase for the sake of closure. |

## P1 · Missed purchases start at different stages

[Historical replay](out/integrated.json) uses 540 individual visits in 18 worlds, with 331 correct orders, 88 correct refusals, 115 missed orders and six unfinished visits. The separate 163 grouped cases are a selected subset with a different batch path. They give 48 orders, 109 misses and six unfinished visits. Never pool these samples. [Terminal observation](out/terminal.csv) reaches 537 and 160 prefixes. Six stop before the relevant callback. The per-visit observations reproduce the [prior measurements](../v90-plan/out/terminal.csv) after accounting for the one removed line below the charge check. The candidate changes no replayed contacts, requests or outcomes.

The individual misses cover 60 one-line, 43 two-line and 12 three-line tasks. Grouped misses split 59, 42 and eight. All 115 individual misses already show a merchant-optimal SKU somewhere for every line by the last observation. In 84 of the 88 mismatched baskets at least one such SKU per line also has a facts dictionary. This does not certify the named value, its timing or freshness. More search pages alone cannot be assumed to fix these outcomes.

| Basket at the decision | Count | What the simulator can establish |
| --- | ---: | --- |
| Wrong attribute | 88 | 61 fail on the product test and 27 also lack approval. No evidence that changing quantity alone helps. |
| Correct product and count | 20 | 13 pass the simulator's procedural checks and seven lack approval. An exact approval proof in the agent can still be absent. |
| Empty | 7 | A purchase would need an edit, its confirmation and applicable permission. |

### First addition, evidence and alternatives

[Request fields](../../agent_v90.py#L10411) and [answers](../../agent_v90.py#L10440) establish the target. [field_details](../../agent_v90.py#L10460) projects observed details into `named_rows`. [field_conflict](../../agent_v90.py#L10493) can see unequal values or an absent match. [Search](../../agent_v90.py#L14240), [hr_rank](../../agent_v90.py#L14597) and [later selection](../../agent_v90.py#L15490) consume information at different times. Follow [the call](../../agent_v90.py#L2010), its arguments, [actual basket update](../../agent_v90.py#L10268), [line owners](../../agent_v90.py#L10402) and [basket checks](../../agent_v90.py#L10500) before concluding that a ranking change alone will help.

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

### Which call actually made the edit

The new [eight caller groups](out/edit-callers.csv) join all 1,105 additions to their active frames. The frozen replay injects recorded requests directly through [HxDeadPage.act](../../agent_v90.py#L12896), [HwLedger.act](../../agent_v90.py#L12990) and [Runtime.act](../../agent_v90.py#L2028). This is an observation of the call boundary. The original model and ranking decision cannot be inferred from that stack. A second path enters [rescue_empty](../../agent_v90.py#L11775), [rescue_scoped](../../agent_v90.py#L11785), [rescue_checkout](../../agent_v90.py#L11810) and [rescue_receipt](../../agent_v90.py#L11617) before returning through the same dispatch methods. Its 82 additions in each mode were all eligible. A global edit veto would also run there.

The 760 individual additions include 58 observed contradictions, all ineligible, and 139 without a positively recorded value, of which 126 were ineligible. The 345 grouped additions include 49 observed contradictions and 104 without a value, of which 97 were ineligible. These are counts of edits. Restricting to the first positive difference per visit leaves 36 individual and 31 grouped visits. The line's category was absent from the previous basket. Neither a field guard nor consent was active. Each had a recorded alternative outside the basket. Every priced alternative in these first cases cost more than the proposed item. This makes the price preference a plausible competing explanation. The replay cannot prove that the original ranker compared them. The 79 individual missing-detail flags include 77 where every priced alternative also costs more. A facts dictionary was present in all 79, which is weaker evidence than the required attribute. No selected first event had an explicit row-level `replayed=False` marker. Recover freshness from the actual source event before relying on one of these comparisons.

[hr_candidates](../../agent_v90.py#L14594) already excludes a detected field conflict. [hr_rank](../../agent_v90.py#L14597) can reject contradictory or uncertain required values. [hr_budget_ok](../../agent_v90.py#L14604) and [hr_swap_ok](../../agent_v90.py#L14611) constrain substitutions. [Runtime.act](../../agent_v90.py#L2010) checks pending preferences and choice readiness on the dispatch path. A change to ranking alone has no demonstrated effect on replayed proposals. In a separate experiment capture the live producer, candidate list, attribute timestamp, prices and budget immediately before selection, then at dispatch. Compare a recheck for an observed conflict against a single detail lookup for a missing field. Require evidence that a replacement is affordable, in stock, still valid and eligible for the current task. Preserve useful temporary edits, all rescue additions and the contact reserve. Do not copy simulator labels into the agent.

### Last opportunity to recover

| First return in rescue_plan | Individual misses | Specific next check |
| --- | ---: | --- |
| [Request and fields](../../agent_v90.py#L11642) | 12 | Six empty, four mismatched and two materially correct. Separate objective, amount, unit, named fields and category grammar. |
| [Contact bound](../../agent_v90.py#L11657) | 18 | All used three messages in the nine cases that would pass the simulator. Eight of these nine lack matching local consent. Compare actual request, scope and reply at each edit before any reuse. |
| [Time and operation reserve](../../agent_v90.py#L11663) | 12 | Trace [rescue_room](../../agent_v90.py#L11608), pace, remaining steps and model allowance independently. |
| [Candidate filter](../../agent_v90.py#L11702) | 4 | Check dropped or partial rows, prices and stock at selection time. |
| [Held basket equality](../../agent_v90.py#L11707) | 66 | All proposed a materially correct, different basket, with no stale match or active option. 20 require permission and 46 do not. |
| [Prior edits](../../agent_v90.py#L11719) | 2 | Final products are correct. Verify the origin of each edit. |
| [Page allowance](../../agent_v90.py#L11734) | 1 | Empty basket with a candidate. Prove coverage before relying on its price. |

In 65 of the 66 proposals two SKU counts would change. In one proposal four would change. Each had nominal room for individual edits, a reread, any necessary approval, checkout and inverse operations. The estimate excludes additional pages, unavailable tools, changing stock, failed edits, reread after rollback, live latency and end duties. Removing the equality test would leave [edit reconciliation](../../agent_v90.py#L11708), [scope comparison](../../agent_v90.py#L11777) and [checkout](../../agent_v90.py#L11801) expecting the old history. The [restoration path](../../agent_v90.py#L11785) handles a newly populated empty cart. Arbitrary pre-existing lines cannot safely be restored that way. Defer replacement until full snapshots, reversible tools, post-edit verification, fresh consent, bounded rollback and uncertain-payment handling have independent evidence.

## P0 · Uncertain payment and repeat requests

[390 transaction cases](out/active-payment.json) produce 375 initial requests and 273 second requests. Of those second transmissions, 153 are unsupported, 90 acknowledge a result and 30 retry a known failure. Only 318 visits close. These traces cannot prove the shopper was debited twice.

* [simple_sale](../../agent_v90.py#L9481) and the [approval branch](../../agent_v90.py#L9950) set or qualify `delivered_order`, `sale_ok`, `retry_at` and `receipt_at`. An approved order can still have an unknown payment result.
* [Runtime.act](../../agent_v90.py#L2019) checks `paid_now` and the interval from `paid_at` to `paid_echo`. A qualifying edit can extend this interval. [payment_warning](../../agent_v90.py#L9559), [required_payment_exit](../../agent_v90.py#L9639) and [payment_recorded](../../agent_v90.py#L9646) accept specific result shapes. An initial pending response can leave the interval unset. The [four late receipts](../v90-build/out/boundary.json) show evidence arriving after the first request with no first-order ID. Compare [renewal](out/renewal.json) and [clock state](out/activeclock.json) before changing any keyword.
* [rescue_receipt](../../agent_v90.py#L11611) and [rescue_checkout](../../agent_v90.py#L11801) check delivery and mutable evidence. They cannot reconstruct a missing transaction identity. In [96 visits](out/payment.json) the FIR alternative cuts unsupported repeats from 40 to eight while losing 38 closures and six acknowledgments. Twelve justified retries survive. Reject the combined change. Track pending evidence by operation, merchant and basket revision, and require a definitive unpaid failure for any retry. Keep an acknowledgment distinct from another payment attempt.

## P0 · Interpreting a message requires the right sender and event

[message_evidence](../../agent_v90.py#L9890) takes an early string with a reply-like key or calls [spoken](../../agent_v90.py#L7522) before writing `last_message` and the duty trace. [withdrawn](../../agent_v90.py#L9841) can erase authority before the [age and live checks](../../agent_v90.py#L9929). A historical cancellation can win first, an earlier wait can remain in `words` and a genuine later veto can be overlooked. The same text can also update requirements and offer continuity.

| Probe | Observation and decision |
| --- | --- |
| [216 sender and field orders](out/picker.json), [448 mixed messages](out/conflicts.json) | 153 correct, 27 wrong and 36 missed on the first panel. Taking the last field gains 63 and loses 63. Role names gain 45 and lose 18. Metadata gains 63 without losses on this fixture, which supplies sender and revocation evidence. In the second panel 112 orders remain wrong. Require independent cases with missing or ambiguous identity. |
| [480 reports](out/reported.json), [speaker traces](out/voicepath.json) | 320 correct, 96 wrong and 64 missed. Reading only the final sentence gains three and loses five. Compare “I reviewed this order myself. Please proceed.” with “I will take care of it myself. Please proceed.” Preserve the negative, conditional and payer clauses through [grants](../../agent_v90.py#L9705) and [attribution](../../agent_v90.py#L9733). |
| [396 dialogues](out/dialogue.json), [576 event combinations](out/handover.json), [grammar](out/grammar.json) | 234 supported and 36 wrong orders in the first. 216 supported and 72 missed in the second. Correct classification on 2,692 of 2,696 isolated strings does not fix a wrong source event. |

Resolve current actor, time, order scope and supersession before interpreting clauses. Test historical veto followed by independent current approval, current veto after permission, duplicated events and updated prices. A report, unresolved conflict or unclear subject must not grant authority. The model may suggest a paraphrase or identify the subject. Code must keep the original reply, identify delivery and enforce consent and cancellation.

## P1 · Offers, reinstated requirements and other consumers

* [Message callback](../../agent_v90.py#L2364) checks delivery and shape before [display_row](../../agent_v90.py#L16477) and [deferred_offer](../../agent_v90.py#L16432). An ambiguous item can prevent a hold from binding to `offer_subject` or `pause_subject`. A gap or different product can invalidate `offer_deferred`. [gate](../../agent_v90.py#L16418) may count contact while a choice remains open. [432 choice cases](out/novel.json) retain 168 supported and 152 wrong purchases. [162 follow-ups](out/active.json) retain 54 wrong purchases. [Listing variant X](out/listing.json) gains 60 of 216 without a measured loss. Its [combination with KSP](out/listing.json) needs 900,110 bytes. Test listing recognition separately from continuity, shipping changes and authority.
* [hr_add_note](../../agent_v90.py#L15827), [take_heard](../../agent_v90.py#L13738) and [hr_fresh_need](../../agent_v90.py#L13766) update or compare `musts`, `told`, `dropped` and `qty`. Rank, budget, line ownership and order identity rely on them. In [432 revisions](out/restoration.json) changing both writers reduces 176 errors to 36 and removes 28 unsafe outcomes. It incorrectly revives four stale requirements in each of the [note](out/four.json) and [reply](out/reply-four.json) controls. Use explicit revision identity across both writers. Keep repeated wording and a newly reinstated condition distinct.
* [Ranking and payment carryover](out/carry.json), [retained histories](out/active-history.json), [396 metered cases](out/meter.json) and [144 recoveries](out/recovery.json) match. Check [8,448 ledger transitions](out/ledger.json), [780 subjects](out/subjects.json), [576 amounts](out/amounts.json), [terms](out/terms.json) and [288 constrained visits](out/ceilings.json) before any change to a shared writer. A legal end duty can consume the final call.

## Decision

[The v91 plan](../../update-plan-agent-v91-2026-12-22.md) combines seller, pack and recovery checks because the contradiction must survive the same state transitions. Keep payment, message identity, positive permission, requirement restoration and pre-edit selection in independent trials. They have separate evidence requirements and can suppress valid results. Retain the v90 archive. Hold release pending evidence on unsupported orders, missed purchases, transaction state and unfinished visits.
